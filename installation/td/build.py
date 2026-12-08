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

c = root.create(containerCOMP, 'aurora')
c.nodeX, c.nodeY = 0, 0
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

out = c.create(nullTOP, 'out')
out.nodeX, out.nodeY = 450, 200
out.inputConnectors[0].connect(g)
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

dbg = c.create(textDAT, 'debug')
dbg.nodeX, dbg.nodeY = 250, -200

win = root.create(windowCOMP, 'window1')
win.nodeX, win.nodeY = 300, 0
win.par.winop = c.path
win.par.winw, win.par.winh = W, H

print('aurora: built /project1/aurora and /project1/window1')
