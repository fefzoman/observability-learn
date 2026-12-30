import assert from 'node:assert/strict';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {spawn} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {setTimeout as sleep} from 'node:timers/promises';

const profile = await mkdtemp(join(tmpdir(), 'obs-chrome-'));
const chrome = spawn(process.env.CHROME_BIN || 'chromium',
  ['--headless', '--disable-background-networking', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'],
  {stdio: 'ignore'});
const exited = new Promise(resolve => {
  chrome.once('exit', resolve);
  chrome.once('error', resolve);
});
const path = new URL('../index.html', import.meta.url).href;
const pending = new Map();
let ws, sequence = 0;
function send(method, params = {}) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(Error(method + ' timed out')); }, 5000);
    pending.set(id, m => { clearTimeout(timer); m.error ? reject(Error(JSON.stringify(m.error))) : resolve(m.result); });
    ws.send(JSON.stringify({id, method, params}));
  });
}

async function until(fn, message) {
  for (let i = 0; i < 60; i++) {
    if (await fn()) return;
    await sleep(50);
  }
  assert.fail(message);
}

try {
  let port;
  await until(async () => {
    try { port = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    return port;
  }, 'Chromium did not start; set CHROME_BIN');
  const [page] = await (await fetch('http://127.0.0.1:' + port + '/json/list')).json();
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.method === 'Page.javascriptDialogOpening') void send('Page.handleJavaScriptDialog', {accept: true});
    if (pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  };
  await send('Page.enable');
  const value = async expression => {
    const r = await send('Runtime.evaluate', {expression, returnByValue: true});
    assert.ok(!r.exceptionDetails, JSON.stringify(r.exceptionDetails));
    return r.result.value;
  };
  const wait = expression => until(() => value(expression), expression);
  const click = selector => value('document.querySelector(' + JSON.stringify(selector) + ').click()');
  const press = async (key, code, vk, text) => {
    await send('Input.dispatchKeyEvent', {type: 'keyDown', key, code, windowsVirtualKeyCode: vk, text});
    await send('Input.dispatchKeyEvent', {type: 'keyUp', key, code, windowsVirtualKeyCode: vk});
  };
  for (const width of [1440, 390]) {
    await send('Emulation.setDeviceMetricsOverride', {width, height: 900, deviceScaleFactor: 1, mobile: false});
    await send('Page.navigate', {url: path + '#home'});
    await wait('document.readyState==="complete" && !document.querySelector("#order-control").hidden');
    await value('(() => {const el=document.querySelector("#order"); el.value="intensive"; el.dispatchEvent(new Event("change"));})()');
    await wait('document.querySelector("aside [data-route=full]").hidden && !document.querySelector("aside [data-route=intensive]").hidden');
    if (width === 390) {
      await wait('document.activeElement.id==="home-title"');
      await value('document.querySelector("#menu").open=false; document.querySelector("#menu summary").focus()');
      await press(' ', 'Space', 32, ' ');
      await wait('document.querySelector("#menu").open');
    }
    await click('aside [data-route=intensive] a[href="#OBS06"]');
    await wait('document.activeElement.id==="OBS06-title"');
    await click('#OBS06 [data-route=intensive] [rel=next]');
    await wait('document.activeElement.id==="OBS15-title"');
    await click('#OBS15 [data-route=intensive] [rel=next]');
    await wait('document.activeElement.id==="OBS07-title"');
    await send('Page.navigate', {url: path + '#OBS10-lab'});
    await wait('document.activeElement.id==="OBS10-lab" && !document.querySelector("#OBS10 [data-route=intensive]").hidden');
    await click('[data-set-theme=dark]');
    assert.equal(await value('document.documentElement.dataset.theme'), 'dark');
    await click('[data-set-theme=light]');
    assert.equal(await value('document.documentElement.dataset.theme'), 'light');
    assert.equal(await value('document.documentElement.scrollWidth<=innerWidth'), true);
    console.log('Local file, Next, focus, optional bookmark and theme at ' + width + 'px');
  }

  const backup = join(profile, 'v1-input.json');
  const lessons = Object.fromEntries([1, 2, 3, 4, 5, 6].map(i =>
    ['OBS0' + i, {notes: 'Saved evidence', lab: 'simulated', complete: true}]));
  await writeFile(backup, JSON.stringify({version: 1, order: 'intensive', lessons}));
  await send('Page.navigate', {url: path + '#progress'});
  await wait('!document.querySelector("#progress").hidden');
  const {root} = await send('DOM.getDocument');
  const {nodeId} = await send('DOM.querySelector', {nodeId: root.nodeId, selector: '#import'});
  await send('DOM.setFileInputFiles', {nodeId, files: [backup]});
  await wait('JSON.parse(localStorage.getItem("observability-learn:v1")).lessons.OBS06?.complete');
  await send('Page.reload');
  await wait('document.readyState==="complete" && document.querySelector("#resume").hash==="#OBS15-lab"');
  assert.equal(await value('document.querySelector("#OBS06-progress textarea").value'), 'Saved evidence');
  await send('Browser.setDownloadBehavior', {behavior: 'allow', downloadPath: profile});
  await click('#export');
  await until(async () => {
    try { return JSON.parse(await readFile(join(profile, 'observability-progress.json'), 'utf8')).lessons.OBS06.notes === 'Saved evidence'; }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }, 'Backup export did not preserve the imported notes');
  await send('Page.navigate', {url: path + '#home'});
  await wait('!document.querySelector("#home").hidden');
  await click('#resume');
  await wait('location.hash==="#OBS15-lab" && document.activeElement.id==="OBS15-lab"');
  await value('document.querySelector(".skip").focus()');
  await press('Enter', 'Enter', 13, '\r');
  await wait('location.hash==="#main" && document.activeElement.id==="main"');
  console.log('Version 1 import/export, notes, reload, intensive resume and keyboard skip passed');
} finally {
  ws?.close();
  chrome.kill();
  await exited;
  await rm(profile, {recursive: true, force: true, maxRetries: 5});
}
