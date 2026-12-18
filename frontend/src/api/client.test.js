import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api } from './client.js';

const respond = (status, body) =>
  vi.fn().mockResolvedValue({ status, ok: status < 400, json: async () => body });

afterEach(() => vi.unstubAllGlobals());

describe('api client', () => {
  it('builds the URL with query params and skips undefined ones', async () => {
    const fetchMock = respond(200, []);
    vi.stubGlobal('fetch', fetchMock);
    await api('/calendar', { params: { start: '2026-03-01', habit_id: undefined } });
    const url = fetchMock.mock.calls[0][0];
    expect(url.pathname).toBe('/api/calendar');
    expect(url.searchParams.get('start')).toBe('2026-03-01');
    expect(url.searchParams.has('habit_id')).toBe(false);
  });

  it('sends JSON bodies and returns null for 204', async () => {
    const fetchMock = respond(204, null);
    vi.stubGlobal('fetch', fetchMock);
    expect(await api('/habits/1', { method: 'DELETE' })).toBeNull();

    const post = respond(201, { id: '1' });
    vi.stubGlobal('fetch', post);
    await api('/habits', { method: 'POST', body: { name: 'Gym' } });
    expect(post.mock.calls[0][1]).toMatchObject({ method: 'POST', body: '{"name":"Gym"}' });
  });

  it('maps the API error shape to ApiError', async () => {
    vi.stubGlobal('fetch', respond(404, { detail: 'Habit not found', code: 'not_found' }));
    await expect(api('/habits/x')).rejects.toMatchObject({ status: 404, code: 'not_found', message: 'Habit not found' });
  });

  it('turns FastAPI validation errors into a readable message', async () => {
    vi.stubGlobal('fetch', respond(422, { detail: [{ loc: ['body', 'name'], msg: 'String should have at least 1 character' }] }));
    await expect(api('/habits', { method: 'POST', body: {} })).rejects.toThrow('name: String should have at least 1 character');
  });

  it('reports an unreachable server', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    const err = await api('/habits').catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(0);
    expect(err.message).toMatch(/Cannot reach the server/);
  });
});
