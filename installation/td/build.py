# Builds the aurora installation network inside a TouchDesigner project.
#
# In TouchDesigner: Dialogs > Textport and DATs, then paste this one line and press Enter:
#   exec(open('/Users/shiyali/Downloads/poketto/installation/td/build.py').read())
#
# It creates /project1/aurora (the picture, the state and the Arduino input) and /project1/window1
# (a window for the projector). Running it again replaces both. The shader and the state code stay
# linked to the files in this folder, so edits in the repo show up in TouchDesigner straight away.
import os

TD_DIR = globals().get('AURORA_TD_DIR') or '/Users/shiyali/Downloads/poketto/installation/td'
W, H = 1280, 720

root = op('/project1')
for name in ('aurora', 'window1'):
    old = root.op(name)
    if old is not None:
        old.destroy()

# place below whatever is already in the project (a new project has TouchDesigner's demo network)
others = [o for o in root.children if o.name not in ('aurora', 'window1')]
Y = min([o.nodeY for o in others], default=0) - 350
c = root.create(containerCOMP, 'aurora')
c.nodeX, c.nodeY = 0, Y
c.nodeWidth, c.nodeHeight = 256, 160
c.par.w, c.par.h = W, H


def textfile(name, fname, x, y):
    d = c.create(textDAT, name)
    d.nodeX, d.nodeY = x, y
    d.par.file = os.path.join(TD_DIR, fname)
    d.par.syncfile = True
    if not d.text:
        d.text = open(os.path.join(TD_DIR, fname), encoding='utf-8').read()
    return d


shader = textfile('shader', 'aurora.glsl', 0, 200)
state = textfile('state', 'state.py', 0, 0)

g = c.create(glslTOP, 'glsl1')
g.nodeX, g.nodeY = 250, 200
g.par.pixeldat = shader.name
g.par.outputresolution = 'custom'
g.par.resolutionw, g.par.resolutionh = W, H
g.seq.vec.numBlocks = 4
for i, n in enumerate(('uA', 'uB', 'uC', 'uD')):
    getattr(g.par, 'vec%dname' % i).val = n

MISSING = []
def setp(o, **kw):
    for k, v in kw.items():
        if hasattr(o.par, k):
            setattr(o.par, k, v)
        else:
            MISSING.append(o.name + '.' + k)

# the line that appears when a substorm arrives from someone far away (the same words as the web page)
line = c.create(textTOP, 'line')
line.nodeX, line.nodeY = 400, 380
setp(line, outputresolution='custom', resolutionw=W, resolutionh=H,
     text='地球另一端，有人松开了手。\nSomewhere on the other side of the Earth, someone let go.',
     font='Songti SC', fontsizex=26, alignx='center', aligny='bottom', positiony=H * .11,
     fontcolorr=.914, fontcolorg=.902, fontcolorb=.949, bgalpha=0)
fade = c.create(levelTOP, 'line_fade')
fade.nodeX, fade.nodeY = 550, 380
fade.inputConnectors[0].connect(line)
setp(fade, opacity=0)
# Long-exposure trails (2026-12, her TD study): each frame keeps a fading copy of the last one, like a long
# exposure of a real aurora. Knobs are in the Constant CHOP `trail_controls`; state.py applies them each frame:
#   base   how much of the last frame stays (0 = no trail, 0.95 = very long)
#   boost  how much longer the trails get during a substorm
#   drift  how far the old light rises each frame (fraction of the height; 0 = stays in place)
tc = c.create(constantCHOP, 'trail_controls')
tc.nodeX, tc.nodeY = 250, 560
for i, (n, v) in enumerate((('base', .73), ('boost', .30), ('drift', .001))):
    setattr(tc.par, 'const%dname' % i, n)
    setattr(tc.par, 'const%dvalue' % i, v)
fb = c.create(feedbackTOP, 'trail_feedback')
fb.nodeX, fb.nodeY = 250, 50
fb.inputConnectors[0].connect(g)
tdecay = c.create(levelTOP, 'trail_decay')
tdecay.nodeX, tdecay.nodeY = 400, 50
tdecay.inputConnectors[0].connect(fb)
tdrift = c.create(transformTOP, 'trail_drift')
tdrift.nodeX, tdrift.nodeY = 550, 50
tdrift.inputConnectors[0].connect(tdecay)
# trail_blur: softens the old light a little every frame, so long trails spread into mist (2026-12-23)
tblur = c.create(blurTOP, 'trail_blur')
tblur.nodeX, tblur.nodeY = 700, 50
tblur.inputConnectors[0].connect(tdrift)
setp(tblur, size=1)
tmix = c.create(compositeTOP, 'trail_mix')
tmix.nodeX, tmix.nodeY = 400, 200
tmix.inputConnectors[0].connect(g)
tmix.inputConnectors[1].connect(tblur)
setp(tmix, operand='maximum')
tout = c.create(nullTOP, 'trail_out')
tout.nodeX, tout.nodeY = 550, 200
tout.inputConnectors[0].connect(tmix)
setp(fb, top=tout.name)
for o in (fb, tdecay, tdrift, tblur, tmix, tout):
    setp(o, format='rgba16float')     # 8-bit would leave faint ghosts that never fully fade

comp = c.create(overTOP, 'over1')
comp.nodeX, comp.nodeY = 700, 200
comp.inputConnectors[0].connect(fade)
comp.inputConnectors[1].connect(tout)

out = c.create(nullTOP, 'out')
out.nodeX, out.nodeY = 850, 200
out.inputConnectors[0].connect(comp)
out.viewer = True
c.par.top = out.name

ex = c.create(executeDAT, 'frame')
ex.nodeX, ex.nodeY = 250, 0
ex.text = "def onFrameStart(frame):\n\top('state').module.step()\n\treturn\n"
ex.par.framestart = True
ex.par.active = True

# Arduino: one line per reading, "x y z" in microtesla. Set the port and turn Active on once the board is plugged in.
ser = c.create(serialDAT, 'serial1')
ser.nodeX, ser.nodeY = 0, -200
ser.par.format = 'perline'
ser.par.baudrate = 115200
ser.par.clamp = True
ser.par.maxlines = 5
ser.par.active = False

# Resonance: the same shared room as the web page. A substorm set off here reaches everyone watching online,
# and theirs reach the installation. Turn ws1's Active off to run the installation on its own.
cb = c.create(textDAT, 'ws_callbacks')
cb.nodeX, cb.nodeY = 0, -400
cb.text = '''def onConnect(dat):
\top('state').module.ws_state(True)
\treturn
def onDisconnect(dat):
\top('state').module.ws_state(False)
\treturn
def onReceiveText(dat, rowIndex, message):
\top('state').module.remote(message)
\treturn
'''
ws = c.create(websocketDAT, 'ws1')
ws.nodeX, ws.nodeY = 250, -400
# Address without a ws:// prefix (TouchDesigner will not connect with one); port 443 means secure.
# AURORA_BRIDGE = True goes through installation/bridge/resonance-bridge.mjs on this computer instead,
# for networks where workers.dev only works through a proxy.
if globals().get('AURORA_BRIDGE'):
    RES_URL, RES_PORT = '127.0.0.1/api/resonance?from=td', 8790
    # start the bridge unless one is already listening (it keeps running after TouchDesigner closes; it is tiny)
    import socket, subprocess
    probe = socket.socket()
    probe.settimeout(.3)
    running = probe.connect_ex(('127.0.0.1', 8790)) == 0
    probe.close()
    if not running:
        node = next((n for n in ('/usr/local/bin/node', '/opt/homebrew/bin/node') if os.path.exists(n)), 'node')
        bridge = os.path.join(os.path.dirname(TD_DIR), 'bridge', 'resonance-bridge.mjs')
        subprocess.Popen([node, bridge], stdout=open('/tmp/resonance-bridge.log', 'a'), stderr=subprocess.STDOUT,
                         start_new_session=True)
        print('aurora: started the resonance bridge (log: /tmp/resonance-bridge.log)')
else:
    RES_URL, RES_PORT = 'poketto.shiya9863.workers.dev/api/resonance?from=td', 443
RES_URL = globals().get('AURORA_RES_URL') or RES_URL
RES_PORT = globals().get('AURORA_RES_PORT') or RES_PORT
setp(ws, netaddress=RES_URL, port=RES_PORT,
     callbacks=cb.name, active=True)

dbg = c.create(textDAT, 'debug')
dbg.nodeX, dbg.nodeY = 250, -200

win = root.create(windowCOMP, 'window1')
win.nodeX, win.nodeY = 300, Y
win.par.winop = c.path
win.par.winw, win.par.winh = W, H

c.viewer = True
exec(open(os.path.join(TD_DIR, 'tidy.py'), encoding='utf-8').read(), globals())
print('aurora: built /project1/aurora and /project1/window1, resonance via ' + RES_URL + ':' + str(RES_PORT))
if MISSING:
    print('aurora: these parameters were not found (TouchDesigner version difference): ' + ', '.join(MISSING))
