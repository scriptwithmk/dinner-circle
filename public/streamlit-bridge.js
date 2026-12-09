if (window.location.pathname.includes('/component/')) {
  const pending = new Map();
  let initialResolve;
  let initialReject;
  const initialBoard = new Promise((resolve, reject) => {
    initialResolve = resolve;
    initialReject = reject;
  });
  let receivedInitial = false;
  let requestQueue = Promise.resolve();
  const initialTimer = setTimeout(() => {
    if (!receivedInitial) initialReject(new Error('The server did not respond. Please try again.'));
  }, 15000);

  function send(type, payload = {}) {
    window.parent.postMessage({ isStreamlitMessage: true, type, ...payload }, '*');
  }

  function setHeight() {
    send('streamlit:setFrameHeight', { height: document.body.scrollHeight });
  }

  window.addEventListener('message', (event) => {
    if (event.source !== window.parent || event.data.type !== 'streamlit:render') return;
    const { board, ack_id: ackId, error } = event.data.args;
    if (!receivedInitial) {
      receivedInitial = true;
      clearTimeout(initialTimer);
      initialResolve({ ok: true, json: async () => board });
    }
    if (pending.has(ackId)) {
      const { resolve, timer } = pending.get(ackId);
      clearTimeout(timer);
      pending.delete(ackId);
      resolve({ ok: !error, json: async () => error ? { error } : board });
    }
    setHeight();
  });

  window.dinnerBridge = {
    async request(options) {
      if (!receivedInitial && options.method === 'GET') return initialBoard;
      const request = requestQueue.then(() => {
        const id = crypto.randomUUID();
        const value = { id, method: options.method };
        if (options.body) value.body = JSON.parse(options.body);
        return new Promise((resolve, reject) => {
          const timer = setTimeout(() => {
            pending.delete(id);
            reject(new Error('The server did not respond. Please try again.'));
          }, 15000);
          pending.set(id, { resolve, timer });
          send('streamlit:setComponentValue', { value, dataType: 'json' });
        });
      });
      // Keep later requests usable after a failure; the caller still receives the rejection.
      requestQueue = request.catch(() => {});
      return request;
    },
  };

  document.querySelector('.privacy-note').textContent =
    'Your PIN protects your response. Anyone with the link can see the board. Check-ins disappear when the app restarts.';
  document.querySelector('#clear-button').hidden = true;
  document.querySelector('.brand').addEventListener('click', (event) => event.preventDefault());
  new ResizeObserver(setHeight).observe(document.body);
  send('streamlit:componentReady', { apiVersion: 1 });
  setHeight();
}
