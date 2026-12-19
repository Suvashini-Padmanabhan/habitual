// The free hosting tier puts the API to sleep after ~15 minutes without traffic.
// Pinging /health as soon as the app opens starts the wake-up while the page renders,
// and a slow ping while a tab stays open keeps it from dozing off mid-session.
const BASE = (import.meta.env.VITE_API_BASE ?? '/api').replace(/\/$/, '');
const EVERY_MS = 4 * 60 * 1000;

function ping() {
  return fetch(`${BASE}/health`, { cache: 'no-store' }).catch(() => {});
}

export function startKeepAlive() {
  ping();
  const id = setInterval(() => {
    if (document.visibilityState === 'visible') ping();
  }, EVERY_MS);
  return () => clearInterval(id);
}
