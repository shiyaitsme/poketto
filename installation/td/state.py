# Aurora installation: the state that drives the shader, run once per frame by the Execute DAT `frame`.
# This is a port of the main loop in tools/aurora-art.html. Inputs:
#   pointer  - the mouse over the `aurora` container (testing on a laptop): position = hand, press = closed hand
#   magnet   - the Arduino magnetometer on the Serial DAT `serial1`: a magnet close to the sensor disturbs
#              the field, which stores energy (growth phase); taking it away releases a substorm
#   remote   - the WebSocket DAT `ws1`: substorms set off by anyone watching the web page arrive here,
#              and the installation's own substorms are sent out to them (worker.js, Resonance)
import json
import math

# Tuning for the magnet, in microtesla. Earth's field is about 25 to 65 uT; a small magnet a few cm away adds hundreds.
MAG_ON = 40.0        # disturbance above this counts as "the magnet is here"
MAG_OFF = 20.0       # and below this as "the magnet has gone" (the gap stops it flickering)
MAG_BASE_TAU = 20.0  # seconds; how slowly the quiet baseline follows the sensor (only while there is no magnet)
MAG_HAND = (0.5, 0.30)   # where on screen the magnet "holds" the curtains when no pointer is used (fractions)

CAM_PITCH, CAM_FOV = .34, 1.3
PEAK = 130.0

S = dict(time=0.0, tm=0.0, life=.6, spd=0.0, chase=0.0, last=None,
         mag=[0.0, 300.0], have_mag=False, magv=0.0, grip=0.0, sway=0.0, corex=0.0,
         hold=0.0, was_holding=False, hold_t=0.0, sub_a=0.0, sub=0.0,
         base=None, dist=0.0, magnet=False, serial_age=99.0, field=0.0,
         ws=False, ping_t=0.0, remote_t=0.0, line=0.0, sent=0, got=0)


def ws_state(connected):
    S['ws'] = connected


def remote(message):
    """A substorm from someone far away: the same substorm, a little softer, and the line saying so."""
    if message == 'pong':
        return
    try:
        m = json.loads(message)
        s = float(m.get('s'))
    except (ValueError, TypeError, AttributeError):
        return
    if m.get('t') != 'sub' or not (0 <= s <= 1):
        return
    S['sub_a'] = max(S['sub_a'], .85 * s)
    S['remote_t'] = 7.0
    S['got'] += 1


def _send(obj):
    ws = op('ws1')
    if ws is not None and S['ws']:
        ws.sendText(obj if isinstance(obj, str) else json.dumps(obj))


def _ray(px, py, W, H):
    tanh = math.tan(CAM_FOV / 2)
    x = (2 * px - W) / H * tanh
    y = (H - 2 * py) / H * tanh
    n = math.sqrt(x * x + y * y + 1)
    cp, sp = math.cos(CAM_PITCH), math.sin(CAM_PITCH)
    rx, ry, rz = x / n, y / n, 1 / n
    return rx, ry * cp + rz * sp, rz * cp - ry * sp


def _plane(px, py, W, H):
    rx, ry, rz = _ray(px, py, W, H)
    if ry < .06:
        return None
    s = 150 / ry
    return [rx * s, rz * s]


def _toward(cur, target, rate, dt):
    return cur + (target - cur) * min(dt * rate, 1.0)


def _read_magnet(dt):
    """Last line from the Arduino, "x y z" in microtesla. Returns True while a magnet is disturbing the field."""
    ser = op('serial1')
    S['serial_age'] += dt
    if ser is None or not ser.par.active.eval() or ser.numRows == 0:
        return False
    line = str(ser[ser.numRows - 1, 0].val).strip()
    try:
        x, y, z = [float(v) for v in line.split()[:3]]
    except ValueError:
        return S['magnet']
    S['serial_age'] = 0.0
    b = (x, y, z)
    if S['base'] is None:
        S['base'] = list(b)
    d = math.sqrt(sum((b[i] - S['base'][i]) ** 2 for i in range(3)))   # how far the field vector moved
    S['dist'] = d
    S['field'] = math.sqrt(x * x + y * y + z * z)
    if S['magnet']:
        S['magnet'] = d > MAG_OFF
    else:
        S['magnet'] = d > MAG_ON
        k = min(dt / MAG_BASE_TAU, 1.0)               # slowly follow the quiet field (sensor drift, room changes)
        S['base'] = [S['base'][i] + (b[i] - S['base'][i]) * k for i in range(3)]
    return S['magnet']


def step():
    dt = min(absTime.stepSeconds, .1)
    g = op('glsl1')
    W, H = g.width, g.height
    comp = parent()

    # pointer: the mouse over the container is the hand, a press is a closed hand
    p = comp.panel
    inside = p.inside.val > 0
    hand = [p.rollu.val * W, (1 - p.rollv.val) * H] if inside else None
    ptr_hold = inside and p.lselect.val > 0

    magnet = _read_magnet(dt)
    if hand is None and magnet:
        hand = [MAG_HAND[0] * W, MAG_HAND[1] * H]

    kick = 0.0
    if hand is not None and S['last'] is not None:
        kick = math.hypot(hand[0] - S['last'][0], hand[1] - S['last'][1]) / H
    S['last'] = hand

    # grip: a hand on the sky holds the curtains, gathering over ~1 s and letting go over ~3 s
    q = _plane(hand[0], hand[1], W, H) if hand is not None else None
    if q is not None:
        q[1] = max(150.0, min(900.0, q[1]))
        if not S['have_mag']:
            S['mag'] = list(q)
        px = S['mag'][0]
        S['mag'] = [_toward(S['mag'][0], q[0], 5, dt), _toward(S['mag'][1], q[1], 5, dt)]
        if dt > 0:
            S['magv'] = _toward(S['magv'], (S['mag'][0] - px) / dt, 3, dt)
        S['have_mag'] = True
    else:
        S['have_mag'] = False
        S['magv'] = _toward(S['magv'], 0.0, 2, dt)
    on_sky = q is not None
    S['grip'] = _toward(S['grip'], 1.0 if on_sky else 0.0, 1.2 if on_sky else .4, dt)
    S['sway'] = _toward(S['sway'], max(-1.0, min(1.0, S['magv'] / 500)), 2, dt)

    # hold (growth phase) and release (substorm), as in the web piece
    holding = ptr_hold or magnet
    if holding:
        S['hold_t'] += dt
    S['hold'] = _toward(S['hold'], 1.0 if holding else 0.0, .8 if holding else 1.5, dt)
    if not holding and S['was_holding'] and S['hold_t'] > .15:
        strength = .35 + .65 * min(1.0, S['hold_t'] / 2.5)
        S['sub_a'] = max(S['sub_a'], strength)
        _send({'t': 'sub', 's': round(strength, 2)})
        S['sent'] += 1
    if not holding:
        S['hold_t'] = 0.0
    S['was_holding'] = holding
    S['sub_a'] *= math.exp(-dt / 1.1)
    S['sub'] = _toward(S['sub'], S['sub_a'], 3 if S['sub_a'] > S['sub'] else .35, dt)
    hold, sub = S['hold'], S['sub']

    # chase: waving wildly tears the light apart
    if dt > 0:
        S['spd'] = _toward(S['spd'], kick / dt, 4, dt)
        ch = 1.0 if S['spd'] > .8 else 0.0
        S['chase'] = _toward(S['chase'], ch, .5 if ch > S['chase'] else .4, dt)

    S['life'] = max(.07, min(1.0, S['life'] + dt * (.06 * S['grip'] * (1 - S['chase']) + .3 * sub - .08 * S['chase']
                                                    + .04 * (.6 - S['life']) * (1 - S['grip']) * (1 - S['chase']))))

    wander = 70 * math.sin(S['time'] * .05)
    tx = max(-330.0, min(330.0, wander + (S['mag'][0] - wander) * S['grip']))
    S['corex'] = _toward(S['corex'], tx, .8, dt)
    act = max(.1, .15 + S['life'] + .5 * sub - .35 * hold)
    S['time'] += dt
    S['tm'] += dt * (.55 + .7 * act)

    core = S['life'] ** 1.3 * (1 + .25 * S['grip']) * (1 + .35 * sub)
    vals = [
        (S['time'], S['tm'], PEAK - 22 * sub, act),
        (core, S['corex'], hold, S['grip']),
        (S['sway'] * (1 - .5 * hold), sub, 0.0, 0.0),
        (S['mag'][0], S['mag'][1], .05, S['life']),
    ]
    for i, v in enumerate(vals):
        for c, x in zip('xyzw', v):
            setattr(g.par, 'vec%dvalue%s' % (i, c), x)

    # keep the connection open, and fade the line in and out over about 2 s
    S['ping_t'] += dt
    if S['ping_t'] > 30:
        S['ping_t'] = 0.0
        _send('ping')
    S['remote_t'] = max(0.0, S['remote_t'] - dt)
    S['line'] = _toward(S['line'], 1.0 if S['remote_t'] > 0 else 0.0, 1.0, dt)
    # long-exposure trails: the knobs live in trail_controls so they can be tuned by hand in TouchDesigner
    tc, td_, tr = op('trail_controls'), op('trail_decay'), op('trail_drift')
    if tc is not None and td_ is not None:
        base, boost = tc['base'].eval(), tc['boost'].eval()
        td_.par.opacity = max(0.0, min(.98, base + boost * sub))
        if tr is not None:
            tr.par.ty = tc['drift'].eval()
    fade = op('line_fade')
    if fade is not None:
        fade.par.opacity = S['line']

    dbg = op('debug')
    if dbg is not None:
        dbg.text = ('life %.2f  grip %.2f  hold %.2f  sub %.2f  chase %.2f\n'
                    'magnet %s  disturbance %.1f uT  field %.1f uT  serial %s\n'
                    'resonance %s  sent %d  received %d'
                    % (S['life'], S['grip'], hold, sub, S['chase'], 'on' if magnet else 'off',
                       S['dist'], S['field'], 'ok' if S['serial_age'] < 1 else 'no data',
                       'connected' if S['ws'] else 'offline', S['sent'], S['got']))
