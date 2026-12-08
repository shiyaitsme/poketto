// Poketto Worker: serves the static site and stores the timeline's "my events" in KV.
// It also relays substorms for the aurora art piece (see Resonance below).
// GET  /api/resonance        -> WebSocket      art piece: substorms shared between everyone watching
// GET  /api/timeline         -> { data }       public, read-only
// PUT  /api/timeline         -> saves data     edit key required
// POST /api/timeline/unlock  -> { ok: true }   checks the edit key, writes nothing
//
// Cloudflare Access used to sit in front of the whole site, which also blocked
// browsing, and Access cannot lock only /api. Access is being removed so anyone
// can read the site. Writes stay closed here: PUT and unlock must send the Worker
// secret EDIT_PASS (set with `wrangler secret put`, never stored in the repo) as
//   Authorization: Bearer <encodeURIComponent(passphrase)>
// or the same token in X-Edit-Key.
// Missing secret, missing key, or a wrong key → 401 { error: "unauthorized" }.
// An unset EDIT_PASS does not open writes.
import { DurableObject } from 'cloudflare:workers';

const MAX_BYTES = 100 * 1024;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });

function valid(d) {
  return d && Array.isArray(d.tracks) && Array.isArray(d.events) && d.tracks.length <= 30 && d.events.length <= 1000;
}

// Token is encodeURIComponent(passphrase), so any passphrase is a legal header value.
function presentedKey(request) {
  const auth = request.headers.get('authorization');
  let token = null;
  if (auth) {
    const m = /^Bearer\s+(.+)$/i.exec(auth.trim());
    if (!m) return null;
    token = m[1].trim();
  } else {
    const x = request.headers.get('x-edit-key');
    if (!x) return null;
    token = x.trim();
  }
  if (!token || token.length > 4096) return null;
  try { return decodeURIComponent(token); } catch (_) { return null; }
}

function bytesEqual(a, b) {
  const aa = a instanceof Uint8Array ? a : new Uint8Array(a);
  const bb = b instanceof Uint8Array ? b : new Uint8Array(b);
  if (aa.length !== bb.length) return false;
  try {
    if (crypto.subtle && typeof crypto.subtle.timingSafeEqual === 'function') {
      return crypto.subtle.timingSafeEqual(aa, bb);
    }
  } catch (_) { /* runtime without a usable timingSafeEqual */ }
  let diff = 0;
  for (let i = 0; i < aa.length; i++) diff |= aa[i] ^ bb[i];
  return diff === 0;
}

// Hash both sides first so the compare does not bail out on length.
// Empty or missing EDIT_PASS never matches, including an empty key.
async function keyOk(request, env) {
  const expected = env && typeof env.EDIT_PASS === 'string' ? env.EDIT_PASS : '';
  const given = presentedKey(request);
  const enc = new TextEncoder();
  const [ha, hb] = await Promise.all([
    crypto.subtle.digest('SHA-256', enc.encode(given == null ? '' : given)),
    crypto.subtle.digest('SHA-256', enc.encode(expected))
  ]);
  return expected.length > 0 && given != null && given.length > 0 && bytesEqual(ha, hb);
}

function unauthorized() { return json({ error: 'unauthorized' }, 401); }

async function timeline(request, env) {
  if (request.method === 'GET') {
    const data = await env.TIMELINE_KV.get('mine', 'json');
    return json({ data: data || { tracks: [], events: [] } });
  }
  if (request.method !== 'PUT') return json({ error: 'method' }, 405);
  if (!(await keyOk(request, env))) return unauthorized();

  const text = await request.text();
  if (text.length > MAX_BYTES) return json({ error: 'too-big' }, 413);
  let data;
  try { data = JSON.parse(text); } catch (_) { return json({ error: 'bad-json' }, 400); }
  if (!valid(data)) return json({ error: 'bad-data' }, 400);
  await env.TIMELINE_KV.put('mine', JSON.stringify({ tracks: data.tracks, events: data.events }));
  return json({ ok: true });
}

async function unlock(request, env) {
  if (request.method !== 'POST') return json({ error: 'method' }, 405);
  if (!(await keyOk(request, env))) return unauthorized();
  return json({ ok: true });
}

// Resonance: one shared room for tools/aurora-art.html and the TouchDesigner installation.
// When someone lets go and sets off a substorm, everyone else connected sees one too, wherever they are.
// Messages in:  {"t":"sub","s":0..1}  (and the text "ping", answered "pong" without waking the object)
// Messages out: {"t":"sub","s":0..1,"from":"web"|"td"}  to everyone except the sender
// Nothing is stored. Limits: 500 connections, one substorm per connection every 3 s, one relayed per 0.8 s overall.
const RES_MAX_PEERS = 500, RES_PEER_GAP = 3000, RES_ROOM_GAP = 800;
export class Resonance extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.lastRelay = 0;
    this.ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'));
  }
  async fetch(request) {
    if (this.ctx.getWebSockets().length >= RES_MAX_PEERS) return new Response('full', { status: 503 });
    const from = new URL(request.url).searchParams.get('from') === 'td' ? 'td' : 'web';
    const [client, server] = Object.values(new WebSocketPair());
    this.ctx.acceptWebSocket(server);              // hibernation API: idle sockets cost nothing
    server.serializeAttachment({ from, last: 0 });
    return new Response(null, { status: 101, webSocket: client });
  }
  webSocketMessage(ws, msg) {
    if (typeof msg !== 'string' || msg.length > 200) return;
    let m;
    try { m = JSON.parse(msg); } catch (_) { return; }
    if (!m || m.t !== 'sub') return;
    const s = Number(m.s);
    if (!(s >= 0 && s <= 1)) return;
    const a = ws.deserializeAttachment() || { from: 'web', last: 0 }, now = Date.now();
    if (now - (a.last || 0) < RES_PEER_GAP || now - this.lastRelay < RES_ROOM_GAP) return;
    a.last = now; ws.serializeAttachment(a); this.lastRelay = now;
    const out = JSON.stringify({ t: 'sub', s: Math.round(s * 100) / 100, from: a.from });
    for (const peer of this.ctx.getWebSockets()) {
      if (peer !== ws) { try { peer.send(out); } catch (_) { /* already closing */ } }
    }
  }
  webSocketClose(ws, code) { try { ws.close(code, 'bye'); } catch (_) { /* already closed */ } }
  webSocketError() {}
}
function resonance(request, env) {
  if ((request.headers.get('upgrade') || '').toLowerCase() !== 'websocket') return json({ error: 'websocket' }, 426);
  // Browsers send Origin: only this site's own pages may join. TouchDesigner sends none.
  const origin = request.headers.get('origin');
  if (origin && origin !== new URL(request.url).origin) return json({ error: 'origin' }, 403);
  const room = env.RESONANCE.get(env.RESONANCE.idFromName('sky'));
  return room.fetch(request);
}
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/api/resonance') return resonance(request, env);
    if (url.pathname === '/api/timeline') return timeline(request, env);
    if (url.pathname === '/api/timeline/unlock') return unlock(request, env);
    return env.ASSETS.fetch(request);
  },
};
