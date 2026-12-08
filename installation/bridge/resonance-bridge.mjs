// Resonance bridge: lets TouchDesigner reach the online resonance room through a local HTTP proxy.
//
// Why: on some networks the connection to *.workers.dev is reset unless it goes through a proxy.
// Browsers use the system proxy; TouchDesigner's WebSocket DAT does not. This bridge sits in between:
//   TouchDesigner  ->  ws://127.0.0.1:8790/api/resonance?from=td   (plain, this computer only)
//   bridge         ->  proxy CONNECT  ->  wss://poketto.shiya9863.workers.dev/api/resonance?from=td
//
// Run (Node 18 or newer, no packages needed):
//   node installation/bridge/resonance-bridge.mjs
// Options:  --proxy=http://127.0.0.1:7897   --port=8790   --host=poketto.shiya9863.workers.dev
// Then in TouchDesigner build with the bridge:
//   AURORA_BRIDGE = True; exec(open('/Users/shiyali/Downloads/poketto/installation/td/build.py').read())
import http from 'node:http';
import net from 'node:net';
import tls from 'node:tls';

const arg = (name, dflt) => {
  const hit = process.argv.find(a => a.startsWith('--' + name + '='));
  return hit ? hit.slice(name.length + 3) : dflt;
};
const PROXY = new URL(arg('proxy', process.env.HTTPS_PROXY || process.env.https_proxy || 'http://127.0.0.1:7897'));
const PORT = Number(arg('port', 8790));
const HOST = arg('host', 'poketto.shiya9863.workers.dev');
const ALLOWED_PATH = '/api/resonance';

const log = (...a) => console.log(new Date().toLocaleTimeString(), ...a);

// Open a TLS socket to HOST:443 through the HTTP proxy (CONNECT).
function tunnel() {
  return new Promise((resolve, reject) => {
    const s = net.connect(Number(PROXY.port || 80), PROXY.hostname);
    s.setTimeout(15000, () => s.destroy(new Error('proxy timeout')));
    s.once('error', reject);
    s.once('connect', () => s.write(`CONNECT ${HOST}:443 HTTP/1.1\r\nHost: ${HOST}:443\r\n\r\n`));
    let buf = Buffer.alloc(0);
    const onData = d => {
      buf = Buffer.concat([buf, d]);
      const end = buf.indexOf('\r\n\r\n');
      if (end < 0) return;
      s.off('data', onData);
      const status = buf.slice(0, buf.indexOf('\r\n')).toString();
      if (!/^HTTP\/1\.[01] 200/.test(status)) { s.destroy(); return reject(new Error('proxy said: ' + status)); }
      s.setTimeout(0);
      const t = tls.connect({ socket: s, servername: HOST }, () => resolve(t));
      t.once('error', reject);
    };
    s.on('data', onData);
  });
}

const server = http.createServer((req, res) => { res.writeHead(426); res.end('websocket only\n'); });

server.on('upgrade', async (req, client, head) => {
  const url = new URL(req.url, 'http://local');
  if (url.pathname !== ALLOWED_PATH) { client.end('HTTP/1.1 404 Not Found\r\n\r\n'); return; }
  let up;
  try { up = await tunnel(); } catch (e) {
    log('could not reach', HOST, '-', e.message);
    client.end('HTTP/1.1 502 Bad Gateway\r\n\r\n');
    return;
  }
  // Forward the upgrade request with the real host. Drop Origin: TouchDesigner is not a web page.
  const lines = [`GET ${url.pathname}${url.search} HTTP/1.1`, `Host: ${HOST}`];
  for (let i = 0; i < req.rawHeaders.length; i += 2) {
    const k = req.rawHeaders[i], v = req.rawHeaders[i + 1], kl = k.toLowerCase();
    if (kl === 'host' || kl === 'origin') continue;
    lines.push(`${k}: ${v}`);
  }
  up.write(lines.join('\r\n') + '\r\n\r\n');
  if (head && head.length) up.write(head);
  up.pipe(client); client.pipe(up);
  log('TouchDesigner connected, relaying to', HOST);
  const done = () => { up.destroy(); client.destroy(); };
  up.on('error', done); client.on('error', done);
  up.on('close', () => { client.destroy(); log('connection closed'); });
  client.on('close', () => up.destroy());
});

server.listen(PORT, '127.0.0.1', () => {
  log(`resonance bridge on ws://127.0.0.1:${PORT}${ALLOWED_PATH}  ->  wss://${HOST}${ALLOWED_PATH}  via ${PROXY.host}`);
  log('leave this window open while TouchDesigner is running; Ctrl+C to stop');
});
