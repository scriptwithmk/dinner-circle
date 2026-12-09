const form = document.querySelector('#checkin-form');
const submitButton = document.querySelector('#submit-button');
const clearButton = document.querySelector('#clear-button');
const formMessage = document.querySelector('#form-message');
const boardMessage = document.querySelector('#board-message');
const responseList = document.querySelector('#response-list');
const emptyState = document.querySelector('#empty-state');
let boardRequest = 0;

function renderBoard(data) {
  const date = new Date(`${data.day}T12:00:00Z`);
  document.querySelector('#date-label').textContent =
    `${new Intl.DateTimeFormat('en', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' }).format(date)} · ${data.timeZone}`;
  const joining = data.responses.filter((response) => response.decision === 'in').length;
  document.querySelector('#in-count').textContent = joining;
  document.querySelector('#out-count').textContent = data.responses.length - joining;
  document.querySelector('#total-count').textContent = data.responses.length;
  responseList.replaceChildren();

  for (const response of data.responses) {
    const item = document.createElement('li');
    const person = document.createElement('div');
    const avatar = document.createElement('span');
    const name = document.createElement('span');
    const badge = document.createElement('span');
    person.className = 'person';
    avatar.className = 'avatar';
    avatar.textContent = Array.from(response.name)[0].toUpperCase();
    name.className = 'person-name';
    name.textContent = response.name;
    badge.className = `response-badge ${response.decision}`;
    badge.textContent = response.decision === 'in' ? '✓  Joining' : '–  Sitting out';
    person.append(avatar, name);
    item.append(person, badge);
    responseList.append(item);
  }
  emptyState.hidden = data.responses.length > 0;
}

async function loadBoard() {
  const request = ++boardRequest;
  try {
    const response = await requestBoard({ method: 'GET' });
    if (!response.ok) throw new Error('Unable to load the dinner board. Please try again.');
    const data = await response.json();
    if (request === boardRequest) {
      renderBoard(data);
      boardMessage.textContent = '';
    }
  } catch (error) {
    if (request === boardRequest) {
      boardMessage.textContent = error.message || 'Unable to load the dinner board. Please try again.';
    }
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(form);
  submitButton.disabled = true;
  formMessage.textContent = 'Saving your check-in…';
  try {
    const response = await requestBoard({
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: formData.get('name'), decision: formData.get('decision') }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Unable to save your check-in.');
    boardRequest++;
    renderBoard(data);
    boardMessage.textContent = '';
    formMessage.textContent = 'You’re all set! Your check-in is on the board.';
  } catch (error) {
    formMessage.textContent = error.message || 'Unable to save your check-in. Please try again.';
  } finally {
    submitButton.disabled = false;
  }
});

clearButton.addEventListener('click', async () => {
  if (!confirm('Clear all of today’s dinner check-ins?')) return;
  clearButton.disabled = true;
  boardMessage.textContent = 'Clearing the board…';
  try {
    const response = await requestBoard({ method: 'DELETE' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Unable to clear the board.');
    boardRequest++;
    renderBoard(data);
    form.reset();
    formMessage.textContent = '';
    boardMessage.textContent = 'Today’s board is cleared.';
  } catch (error) {
    boardMessage.textContent = error.message || 'Unable to clear the board. Please try again.';
  } finally {
    clearButton.disabled = false;
  }
});
loadBoard();
setInterval(loadBoard, 30000);

function requestBoard(options) {
  return window.dinnerBridge
    ? window.dinnerBridge.request(options)
    : fetch('/api/responses', options);
}
