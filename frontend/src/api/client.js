// Single place that talks HTTP. Everything else uses the hooks in ./hooks.js.
const BASE = (import.meta.env.VITE_API_BASE ?? '/api').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

function messageFrom(data, status) {
  if (typeof data?.detail === 'string') return data.detail;
  // FastAPI validation errors: [{ loc: ['body', 'name'], msg: '...' }]
  if (Array.isArray(data?.detail) && data.detail[0]) {
    const { loc = [], msg } = data.detail[0];
    const field = loc.filter((p) => p !== 'body').join('.');
    return field ? `${field}: ${msg}` : msg;
  }
  return `Request failed (${status})`;
}

export async function api(path, { method = 'GET', body, params } = {}) {
  const url = new URL(BASE + path, window.location.origin);
  for (const [k, v] of Object.entries(params ?? {})) {
    if (v !== undefined && v !== null) url.searchParams.set(k, v);
  }

  let res;
  try {
    res = await fetch(url, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'network', 'Cannot reach the server. Is the API running?');
  }

  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, data?.code ?? 'error', messageFrom(data, res.status));
  return data;
}
