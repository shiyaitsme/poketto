# Lets Kiro (the AI in Kiro IDE) see and edit this TouchDesigner project, through touchdesigner-mcp v2.3.0.
#
# In TouchDesigner: Dialogs > Textport and DATs, paste this line, press Enter, then save the project (Cmd+S):
#   exec(open('/Users/shiyali/Downloads/poketto/installation/td/connect_kiro.py').read())
#
# It adds /project1/mcp_webserver_base, a small web server on port 9981 that Kiro's MCP server talks to.
# The component's API runs any Python it is sent. A local guard was added to the downloaded copy
# (modules/mcp/controllers/api_controller.py) so it answers only this Mac and never a web page.
# To disconnect, delete /project1/mcp_webserver_base (or turn off its Web Server DAT `mpc_webserver`).
import os

TOX = os.path.expanduser('~/TouchDesigner/touchdesigner-mcp-td/mcp_webserver_base.tox')
if not os.path.exists(TOX):
    raise FileNotFoundError(TOX + ' is missing. Download touchdesigner-mcp-td.zip v2.3.0 and unzip it there.')

root = op('/project1')
old = root.op('mcp_webserver_base')
if old is not None:
    old.destroy()
c = root.loadTox(TOX)
c.par.externaltox = TOX     # the component finds its Python modules next to the .tox through this path
c.nodeX, c.nodeY = -300, 0
print('Kiro: connected on port 9981. Save the project to keep it.')
