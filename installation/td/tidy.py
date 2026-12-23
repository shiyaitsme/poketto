# Lays out /project1/aurora in labelled rows, so the network reads left to right, top to bottom.
# build.py runs this at the end. To tidy again after moving things around, in the Textport:
#   exec(open('/Users/shiyali/Downloads/poketto/installation/td/tidy.py').read())
c = op('/project1/aurora')

# helper DATs TouchDesigner docks onto new operators by itself; this network does not use them
for n in ('glsl1_pixel', 'glsl1_compute', 'ws1_callbacks', 'annotate1'):
    o = c.op(n)
    if o is not None:
        o.destroy()
for o in c.findChildren(type=annotateCOMP, depth=1):
    o.destroy()

DX = 200
ROWS = [
    ('远方亚暴时出现的那句话 · The line shown when a substorm arrives from far away', 640,
     [None, None, None, 'line', 'line_fade']),
    ('画面：画极光 → 加残影 → 叠文字 → 输出 · Picture: aurora → trails → line → out', 420,
     ['shader', 'glsl1', 'trail_mix', 'trail_out', 'over1', 'out']),
    ('长曝光残影，旋钮在 trail_controls · Long-exposure trails, knobs in trail_controls', 200,
     ['trail_controls', 'trail_feedback', 'trail_decay', 'trail_drift', 'trail_blur']),
    ('每帧逻辑（state.py）和调试 · Per-frame logic and debug', -20,
     ['state', 'frame', 'debug', 'glsl1_info']),
    ('输入：Arduino 磁铁、共振（网页） · Inputs: Arduino magnet, resonance (web)', -240,
     ['serial1', 'serial1_callbacks', 'ws1', 'ws_callbacks']),
]
for title, y, names in ROWS:
    for i, n in enumerate(names):
        o = c.op(n) if n else None
        if o is not None:
            o.nodeX, o.nodeY = i * DX, y
    box = c.create(annotateCOMP, 'note' + str(ROWS.index((title, y, names)) + 1))
    box.nodeX, box.nodeY = -50, y - 30
    box.nodeWidth, box.nodeHeight = 6 * DX + 20, 175
    box.par.Titletext = title
    box.par.Bodytext = ''
    box.par.Titleheight = 22
    box.par.Backcoloralpha = .18
print('aurora: tidied')
