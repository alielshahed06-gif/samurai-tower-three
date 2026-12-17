// Minimal CDP driver: navigate, wait for a JS condition, optionally eval, screenshot.
// usage: node cdp.mjs --url U --out F.png [--w 900 --h 600 --timeout 30000 --ready "window.__READY" --eval "code" --delay 300]
import { spawn } from 'node:child_process';
import fs from 'node:fs';

const A = {};
for (let i = 2; i < process.argv.length; i += 2) A[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
const url = A.url, out = A.out || '/tmp/shot.png';
const W = +(A.w || 900), H = +(A.h || 600);
const timeout = +(A.timeout || 30000);
let port = A.port ? +A.port : 9300 + Math.floor(Math.random() * 400);
const profile = `/tmp/cdp-${port}`;

const ATTACH = A.attach ? +A.attach : 0;
const chrome = ATTACH ? { kill(){}, stderr:{on(){}}, exitCode:0 } : spawn('google-chrome', [
  '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader',
  '--disable-gpu-sandbox', '--hide-scrollbars', '--mute-audio', '--force-device-scale-factor=1',
  `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  `--window-size=${W},${H}`, 'about:blank'
], { stdio: ['ignore', 'ignore', 'pipe'] });
let stderr = '';
chrome.stderr.on('data', d => { stderr += d.toString(); });

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function getJSON(path) {
  for (let i = 0; i < 80; i++) {
    try { const r = await fetch(`http://127.0.0.1:${port}${path}`); if (r.ok) return await r.json(); else if(i<2) console.log('HTTP '+r.status+' port '+port+' server='+r.headers.get('server')+' body='+(await r.text()).slice(0,120)); } catch(e) { if(i===0||i===40) console.log('attempt'+i+' port '+port+' err '+e.message); }
    await sleep(150);
  }
  throw new Error('chrome devtools not reachable; stderr: ' + stderr.slice(-800) + ' exit=' + chrome.exitCode);
}

const logs = [];
let ws, msgId = 0;
const pending = new Map();
function send(method, params = {}) {
  const id = ++msgId;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((res, rej) => pending.set(id, { res, rej }));
}

try {
  if (ATTACH) port = ATTACH;
  await getJSON('/json/version');
  const tabs = await getJSON('/json/list');
  const tab = (tabs || []).find(t => t.type === 'page');
  if (!tab) throw new Error('no page target');
  ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = e => rej(new Error('ws fail')); });
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); return; }
    if (m.method === 'Runtime.consoleAPICalled') logs.push('[' + m.params.type + '] ' + m.params.args.map(a => a.value ?? a.description ?? a.type).join(' '));
    if (m.method === 'Runtime.exceptionThrown') logs.push('[EXC] ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    if (m.method === 'Log.entryAdded') logs.push('[' + m.params.entry.level + '] ' + m.params.entry.text);
  };
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: !!A.touch });
  if (A.touch) {
    await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
    await send('Emulation.setEmitTouchEventsForMouse', { enabled: true, configuration: 'mobile' });
  }
  await send('Page.navigate', { url });

  if (A.ready) {
    const t0 = Date.now();
    while (Date.now() - t0 < timeout) {
      await sleep(250);
      try {
        const r = await send('Runtime.evaluate', { expression: `!!(${A.ready})`, returnByValue: true });
        if (r.result && r.result.value) break;
      } catch {}
    }
  } else await sleep(+(A.wait || 2500));

  if (A.eval) {
    try {
      const r = await send('Runtime.evaluate', { expression: A.eval, returnByValue: true, awaitPromise: true });
      if (r.result && r.result.value !== undefined) console.log('EVAL:', JSON.stringify(r.result.value));
    } catch (e) { console.log('EVAL ERR', e.message); }
  }
  if (A.delay) await sleep(+A.delay);

  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
  console.log('WROTE ' + out + ' ' + fs.statSync(out).size + 'b');
} catch (e) {
  console.log('FATAL ' + e.message);
} finally {
  if (logs.length) console.log('--- console ---\n' + logs.slice(-40).join('\n'));
  try { ws && ws.close(); } catch {}
  chrome.kill('SIGKILL');
  await sleep(120);
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch {}
}
