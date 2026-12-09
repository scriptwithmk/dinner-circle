const { test } = require('node:test');
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { mkdtemp, rm } = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { once } = require('node:events');
const { DatabaseSync } = require('node:sqlite');

async function startServer(databasePath) {
  const child = spawn(process.execPath, ['server.js'], {
    cwd: path.join(__dirname, '..'),
    env: { ...process.env, PORT: '0', DINNER_TIME_ZONE: 'Pacific/Kiritimati', DATABASE_PATH: databasePath },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let output = '';
  let errors = '';
  child.stderr.on('data', (chunk) => { errors += chunk; });
  await new Promise((resolve, reject) => {
    child.stdout.on('data', (chunk) => {
      output += chunk;
      if (output.includes('Dinner Circle is running')) resolve();
    });
    child.once('error', reject);
    child.once('exit', (code) => reject(new Error(`Server exited (${code}): ${errors}`)));
  });
  return { child, url: `http://127.0.0.1:${output.match(/port (\d+)/)[1]}` };
}

async function stopServer(child) {
  child.kill();
  await once(child, 'exit');
}

test('shared check-ins validate, update by name, and persist across restarts', async (t) => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'dinner-circle-'));
  let server = await startServer(path.join(dir, 'dinner.sqlite'));
  t.after(async () => {
    if (server.child.exitCode === null && server.child.signalCode === null) await stopServer(server.child);
    await rm(dir, { recursive: true, force: true });
  });

  const get = async () => (await fetch(`${server.url}/api/responses`)).json();
  const post = (body) => fetch(`${server.url}/api/responses`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });

  const initial = await get();
  const expectedDay = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Pacific/Kiritimati', year: 'numeric', month: '2-digit', day: '2-digit',
  }).format(new Date());
  assert.equal(initial.day, expectedDay);
  assert.equal(initial.timeZone, 'Pacific/Kiritimati');
  assert.deepEqual(initial.responses, []);
  assert.equal((await post({ name: ' ', decision: 'in' })).status, 400);
  assert.equal((await post({ name: 'Hima', decision: 'maybe' })).status, 400);
  assert.equal((await post({ name: 'Alex', decision: 'in' })).status, 400);
  assert.equal((await post({ name: 'a'.repeat(41), decision: 'in' })).status, 400);
  assert.equal((await post({ name: ' Hima ', decision: 'in' })).status, 200);
  assert.equal((await post({ name: 'hima', decision: 'out' })).status, 200);
  assert.equal((await post({ name: 'Mouni', decision: 'in' })).status, 200);
  assert.equal((await post({ name: 'M K', decision: 'in' })).status, 200);
  const responses = (await get()).responses;
  assert.equal(responses.length, 3);
  assert.equal(responses.find((entry) => entry.name === 'Hima').decision, 'out');

  await stopServer(server.child);
  server = await startServer(path.join(dir, 'dinner.sqlite'));
  assert.deepEqual((await get()).responses, responses);
  assert.equal((await fetch(server.url)).status, 200);

  const database = new DatabaseSync(path.join(dir, 'dinner.sqlite'));
  database.prepare('INSERT INTO responses VALUES (?, ?, ?, ?, ?)').run('1900-01-01', 'hima', 'Hima', 'in', '1900-01-01T00:00:00.000Z');
  assert.equal((await fetch(`${server.url}/api/responses`, { method: 'DELETE' })).status, 200);
  assert.deepEqual((await get()).responses, []);
  assert.equal(database.prepare('SELECT COUNT(*) AS count FROM responses WHERE day = ?').get('1900-01-01').count, 1);
  database.close();
  await stopServer(server.child);
  server = await startServer(path.join(dir, 'dinner.sqlite'));
  assert.deepEqual((await get()).responses, []);
});
