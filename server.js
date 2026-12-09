const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

const port = Number(process.env.PORT || 3000);
const timeZone = process.env.DINNER_TIME_ZONE || 'UTC';
const databasePath = process.env.DATABASE_PATH || path.join(__dirname, 'data', 'dinner.sqlite');
const friends = new Map([
  ['hima', 'Hima'],
  ['mouni', 'Mouni'],
  ['m k', 'M K'],
]);
const dateFormatter = new Intl.DateTimeFormat('en-CA', {
  timeZone,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

fs.mkdirSync(path.dirname(path.resolve(databasePath)), { recursive: true });
const database = new DatabaseSync(databasePath);
database.exec(`
  CREATE TABLE IF NOT EXISTS responses (
    day TEXT NOT NULL,
    name_key TEXT NOT NULL,
    name TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('in', 'out')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (day, name_key)
  )
`);
const getResponses = database.prepare(
  "SELECT name, decision, updated_at AS updatedAt FROM responses WHERE day = ? AND name_key IN ('hima', 'mouni', 'm k') ORDER BY updated_at DESC, name_key"
);
const saveResponse = database.prepare(`
  INSERT INTO responses (day, name_key, name, decision, updated_at)
  VALUES (?, ?, ?, ?, ?)
  ON CONFLICT(day, name_key) DO UPDATE SET
    name = excluded.name, decision = excluded.decision, updated_at = excluded.updated_at
`);
const clearResponses = database.prepare(
  "DELETE FROM responses WHERE day = ? AND name_key IN ('hima', 'mouni', 'm k')"
);

const assets = {
  '/': ['index.html', 'text/html; charset=utf-8'],
  '/styles.css': ['styles.css', 'text/css; charset=utf-8'],
  '/app.js': ['app.js', 'text/javascript; charset=utf-8'],
  '/streamlit-bridge.js': ['streamlit-bridge.js', 'text/javascript; charset=utf-8'],
};

function sendJson(res, status, value) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(value));
}

function today(now = new Date()) {
  const parts = Object.fromEntries(dateFormatter.formatToParts(now).map(({ type, value }) => [type, value]));
  return `${parts.year}-${parts.month}-${parts.day}`;
}

function currentResponses() {
  const day = today();
  return { day, timeZone, responses: getResponses.all(day) };
}

const server = http.createServer((req, res) => {
  const pathname = new URL(req.url, 'http://localhost').pathname;

  if (req.method === 'GET' && assets[pathname]) {
    const [file, type] = assets[pathname];
    fs.readFile(path.join(__dirname, 'public', file), (error, content) => {
      if (error) {
        console.error('Unable to read asset:', error);
        res.writeHead(500);
        res.end('Unable to load page.');
        return;
      }
      res.writeHead(200, { 'Content-Type': type, 'X-Content-Type-Options': 'nosniff' });
      res.end(content);
    });
    return;
  }

  if (req.method === 'GET' && pathname === '/api/responses') {
    try {
      sendJson(res, 200, currentResponses());
    } catch (error) {
      console.error('Unable to load responses:', error);
      sendJson(res, 500, { error: 'Could not load check-ins. Please try again.' });
    }
    return;
  }

  if (req.method === 'POST' && pathname === '/api/responses') {
    let body = '';
    let tooLarge = false;
    req.setEncoding('utf8');
    req.on('data', (chunk) => {
      if (tooLarge) return;
      body += chunk;
      if (Buffer.byteLength(body) > 4096) {
        tooLarge = true;
        body = '';
      }
    });
    req.on('end', () => {
      if (tooLarge) {
        sendJson(res, 413, { error: 'Request is too large.' });
        return;
      }
      let input;
      try {
        input = JSON.parse(body);
      } catch {
        sendJson(res, 400, { error: 'Invalid request.' });
        return;
      }
      const nameKey = typeof input?.name === 'string' ? input.name.trim().replace(/\s+/g, ' ').toLowerCase() : '';
      const name = friends.get(nameKey);
      if (!name || !['in', 'out'].includes(input?.decision)) {
        sendJson(res, 400, { error: 'Choose a friend and a dinner response.' });
        return;
      }
      try {
        const now = new Date();
        const day = today(now);
        saveResponse.run(day, nameKey, name, input.decision, now.toISOString());
        sendJson(res, 200, { day, timeZone, responses: getResponses.all(day) });
      } catch (error) {
        console.error('Unable to save response:', error);
        sendJson(res, 500, { error: 'Could not save your check-in. Please try again.' });
      }
    });
    return;
  }

  if (req.method === 'DELETE' && pathname === '/api/responses') {
    try {
      const day = today();
      clearResponses.run(day);
      sendJson(res, 200, { day, timeZone, responses: getResponses.all(day) });
    } catch (error) {
      console.error('Unable to clear responses:', error);
      sendJson(res, 500, { error: 'Could not clear the board. Please try again.' });
    }
    return;
  }

  sendJson(res, 404, { error: 'Not found.' });
});

server.listen(port, () => {
  console.log(`Dinner Circle is running on port ${server.address().port} (${timeZone})`);
});
