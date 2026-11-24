const API_BASE = 'http://localhost:8000/api';

function getHeaders() {
  const token = localStorage.getItem('token');
  const headers = { 'Content-Type': 'application/json' };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

async function request(endpoint, options = {}) {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    headers: getHeaders(),
    ...options,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }

  return res.json();
}

// ─── Auth ───────────────────────────────────────────────

export async function login(username, password) {
  return request('/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
}

export async function register(name, username, email, password) {
  return request('/register', {
    method: 'POST',
    body: JSON.stringify({ name, username, email, password }),
  });
}

export async function checkAuth() {
  return request('/auth', { method: 'GET' });
}

// ─── Chat ───────────────────────────────────────────────

export async function newChat() {
  return request('/chat/new_chat', { method: 'POST' });
}

export async function getConversation(convId) {
  return request(`/chat/conversation/${convId}`, { method: 'GET' });
}

/**
 * Streams chat response via SSE.
 * @param {string} message - User message
 * @param {string} threadId - Conversation thread ID
 * @param {function} onStatus - Called with {node, message} for workflow steps
 * @param {function} onToken - Called with token string chunks
 * @param {function} onDone - Called when stream completes
 * @param {function} onError - Called with error message
 * @returns {AbortController} - Call .abort() to cancel the stream
 */
export function streamChat(message, threadId, { onStatus, onToken, onDone, onError, onInterrupt }) {
  const controller = new AbortController();

  fetch(`${API_BASE}/chat/stream`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ message, thread_id: threadId }),
    signal: controller.signal,
  })
    .then(async (res) => {
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Stream failed' }));
        onError?.(err.detail || `HTTP ${res.status}`);
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === 'status') onStatus?.(data);
            else if (data.type === 'token') onToken?.(data.content);
            else if (data.type === 'done') onDone?.();
            else if (data.type === 'error') onError?.(data.message);
            else if (data.type === 'interrupt') onInterrupt?.(data.data);
          } catch {
            // skip malformed lines
          }
        }
      }
    })
    .catch((err) => {
      if (err.name !== 'AbortError') {
        onError?.(err.message || 'Connection failed');
      }
    });

  return controller;
}

/**
 * Resumes a paused graph after HITL interrupt via SSE.
 * @param {string} threadId - Conversation thread ID
 * @param {object} decision - ActionDecision: { type, action_index, changes? }
 * @param {object} callbacks - { onStatus, onToken, onDone, onError, onInterrupt }
 * @returns {AbortController}
 */
export function resumeChat(threadId, decisions, { onStatus, onToken, onDone, onError, onInterrupt }) {
  const controller = new AbortController();

  fetch(`${API_BASE}/chat/resume`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ thread_id: threadId, decisions }),
    signal: controller.signal,
  })
    .then(async (res) => {
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Resume failed' }));
        onError?.(err.detail || `HTTP ${res.status}`);
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === 'status') onStatus?.(data);
            else if (data.type === 'token') onToken?.(data.content);
            else if (data.type === 'done') onDone?.();
            else if (data.type === 'error') onError?.(data.message);
            else if (data.type === 'interrupt') onInterrupt?.(data.data);
          } catch {
            // skip malformed lines
          }
        }
      }
    })
    .catch((err) => {
      if (err.name !== 'AbortError') {
        onError?.(err.message || 'Connection failed');
      }
    });

  return controller;
}

// ─── Data ───────────────────────────────────────────────

export async function getCustomerProfile(customerId) {
  return request(`/customers/${customerId}/profile`, { method: 'GET' });
}

export async function getCustomerTickets(customerId) {
  return request(`/customers/${customerId}/tickets`, { method: 'GET' });
}

export async function getCustomerSummary(customerId) {
  return request(`/customers/${customerId}/summary`, { method: 'GET' });
}

export async function fuzzySearch(query) {
  return request(`/fuzzy_match/${encodeURIComponent(query)}`, { method: 'GET' });
}

export async function semanticSearch(query) {
  return request(`/retriever/${encodeURIComponent(query)}/semantic`, { method: 'GET' });
}

