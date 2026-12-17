// Serve a directory, run headless Chrome on a page, let the PAGE upload frames + logs back.
// usage: node render.mjs --root DIR --page "x.html?a=1" --out /workspace/shots/a.png [--w 900 --h 600 --timeout 45000 --frames 1]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const A = {};
for (let i = 2; i < process.argv.length; i += 2) A[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
const root = A.root || '/workspace/lab';
const page = A.page || 'index.html';
const outBase = A.out || '/workspace/shots/shot.png';
const W = +(A.w || 900), H = +(A.h || 600);
const timeout = +(A.timeout || 45000);
const wantFrames = +(A.frames || 1);

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.mjs': 'application/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.vrm': 'application/octet-stream', '.glb': 'model/gltf-binary', '.json': 'application/json', '.wasm': 'application/wasm' };
let received = 0, finished = false;
const logs = [];

const server = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  if (req.method === 'POST') {
    let body = '';
    req.on('data', c => body += c);
    req.on('end', () => {
      if (u.pathname === '/log') { logs.push(body.slice(0, 300000)); res.writeHead(200); res.end('ok'); return; }
      if (u.pathname === '/done') { console.log('DONE'); res.writeHead(200); res.end('ok'); shutdown(0); return; }
      if (u.pathname === '/shot') {
        const name = u.searchParams.get('name') || 'shot';
        const b64 = body.replace(/^data:image\/png;base64,/, '');
        const dir = path.dirname(outBase);
        fs.mkdirSync(dir, { recursive: true });
        const file = wantFrames > 1 ? path.join(dir, name + '.png') : outBase;
        fs.writeFileSync(file, Buffer.from(b64, 'base64'));
        received++;
        console.log('SHOT ' + file + ' ' + fs.statSync(file).size + 'b');
        res.writeHead(200); res.end('ok');
        if (received >= wantFrames) { finished = true; setTimeout(shutdown, 150); }
        return;
      }
      res.writeHead(404); res.end();
    });
    return;
  }
  const p = path.join(root, decodeURIComponent(u.pathname === '/' ? '/index.html' : u.pathname));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end('nf'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(p).pipe(res);
});

await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const profile = `/tmp/render-${port}`;
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader',
  '--hide-scrollbars', '--mute-audio', '--force-device-scale-factor=1', '--autoplay-policy=no-user-gesture-required',
  `--user-data-dir=${profile}`, `--window-size=${W},${H}`, `http://127.0.0.1:${port}/${page}`], { stdio: 'ignore' });

function shutdown(code = 0) {
  if (server._done) return; server._done = true;
  try { chrome.kill('SIGKILL'); } catch {}
  server.close();
  if (logs.length) console.log('--- page log ---\n' + logs.join('\n'));
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch {}
  process.exit(code);
}
setTimeout(() => { console.log('TIMEOUT after ' + timeout + 'ms, frames=' + received); shutdown(1); }, timeout);
