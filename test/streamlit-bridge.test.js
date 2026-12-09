const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

test('Streamlit bridge serializes requests and resolves each with its acknowledgement', async () => {
  const messages = [];
  let onMessage;
  const parent = { postMessage: (message) => messages.push(message) };
  const window = {
    location: { pathname: '/component/app/index.html' },
    parent,
    addEventListener: (_, listener) => { onMessage = listener; },
  };
  const document = {
    body: { scrollHeight: 700 },
    querySelector: () => ({ textContent: '', addEventListener() {} }),
  };
  let nextId = 0;
  const timers = new Map();
  let nextTimer = 0;
  const context = {
    window, document,
    crypto: { randomUUID: () => String(++nextId) },
    ResizeObserver: class { observe() {} },
    setTimeout: (callback) => { timers.set(++nextTimer, callback); return nextTimer; },
    clearTimeout: (id) => timers.delete(id),
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'public', 'streamlit-bridge.js'), 'utf8'), context);
  const initial = window.dinnerBridge.request({ method: 'GET' });
  const board = { day: '2026-12-08', timeZone: 'UTC', responses: [] };
  const render = (args) => onMessage({ source: parent, data: { type: 'streamlit:render', args } });
  render({ board });
  assert.deepEqual(await (await initial).json(), board);

  const first = window.dinnerBridge.request({ method: 'POST', body: JSON.stringify({ name: 'Hima', decision: 'in' }) });
  const second = window.dinnerBridge.request({ method: 'GET' });
  await Promise.resolve();
  let events = messages.filter((message) => message.type === 'streamlit:setComponentValue');
  assert.equal(events.length, 1);
  assert.equal(events[0].value.method, 'POST');
  render({ board, ack_id: events[0].value.id });
  assert.equal((await first).ok, true);
  await Promise.resolve();
  events = messages.filter((message) => message.type === 'streamlit:setComponentValue');
  assert.equal(events.length, 2);
  assert.equal(events[1].value.method, 'GET');
  render({ board, ack_id: events[1].value.id, error: 'Could not load board.' });
  const result = await second;
  assert.equal(result.ok, false);
  assert.equal((await result.json()).error, 'Could not load board.');
  assert.equal(timers.size, 0);
});
