const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

test('clearing requires confirmation and reports success or failure', async () => {
  const elements = new Map();
  function element() {
    return {
      textContent: '', disabled: false, children: [],
      addEventListener(type, handler) { this[type] = handler; },
      replaceChildren() { this.children = []; },
      append(...children) { this.children.push(...children); },
      reset() { this.wasReset = true; },
    };
  }
  const document = {
    querySelector(selector) {
      if (!elements.has(selector)) elements.set(selector, element());
      return elements.get(selector);
    },
    createElement: element,
  };
  const pending = [];
  const fetch = (url, options) => new Promise((resolve, reject) => pending.push({ resolve, reject, url, options }));
  let confirmed = false;
  const source = fs.readFileSync(path.join(__dirname, '..', 'public', 'app.js'), 'utf8');
  vm.runInNewContext(source, { document, window: {}, fetch, confirm: () => confirmed, setInterval() {}, Date, Intl });

  const button = elements.get('#clear-button');
  const message = elements.get('#board-message');
  await button.click();
  assert.equal(pending.length, 1);
  confirmed = true;
  const clear = button.click();
  assert.equal(button.disabled, true);
  assert.match(message.textContent, /Clearing/);
  assert.equal(pending[1].options.method, 'DELETE');
  pending[1].resolve({
    ok: true,
    json: async () => ({ day: '2026-12-08', timeZone: 'UTC', responses: [] }),
  });
  await clear;
  assert.equal(elements.get('#in-count').textContent, 0);
  assert.equal(message.textContent, 'Today’s board is cleared.');
  assert.equal(elements.get('#checkin-form').wasReset, true);
  assert.equal(button.disabled, false);

  pending[0].resolve({
    ok: true,
    json: async () => ({ day: '2026-12-08', timeZone: 'UTC', responses: [{ name: 'Hima', decision: 'in' }] }),
  });
  await new Promise(setImmediate);
  assert.equal(elements.get('#in-count').textContent, 0);

  const failedClear = button.click();
  pending[2].reject(new Error('Network unavailable'));
  await failedClear;
  assert.equal(message.textContent, 'Network unavailable');
  assert.equal(button.disabled, false);
});
