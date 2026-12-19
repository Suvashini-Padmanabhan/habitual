import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { startKeepAlive } from './keepAlive.js';

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true })));
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it('pings /health on start and then every four minutes', () => {
  const stop = startKeepAlive();
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch.mock.calls[0][0]).toMatch(/\/health$/);
  vi.advanceTimersByTime(4 * 60 * 1000);
  expect(fetch).toHaveBeenCalledTimes(2);
  stop();
  vi.advanceTimersByTime(8 * 60 * 1000);
  expect(fetch).toHaveBeenCalledTimes(2);
});

it('swallows network errors', () => {
  fetch.mockImplementation(() => Promise.reject(new Error('offline')));
  expect(() => startKeepAlive()()).not.toThrow();
});
