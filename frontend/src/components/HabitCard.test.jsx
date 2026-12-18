import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import HabitCard from './HabitCard.jsx';

const item = (habit, extra = {}) => ({
  habit: {
    id: 'h1', name: 'Drink water', icon: '💧', type: 'count', target: 8, unit: 'glasses',
    days: [0, 1, 2, 3, 4, 5, 6], why: 'Better focus.', reminder: '', baseline: 0, cost: 0, ...habit,
  },
  value: 3, done: false, progress: 3 / 8, scheduled: true,
  streak: { current: 4, longest: 9, at_risk: false },
  consistency_30d: 80, milestone: null, money_saved: 0, urges_beaten: 0, ...extra,
});

function renderCard(it) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <HabitCard item={it} dateKey="2026-03-18" today="2026-03-18" timerBusy={false}
        onEdit={() => {}} onCraving={() => {}} onSlip={() => {}} />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe('HabitCard', () => {
  it('shows progress, streak and the personal "why"', () => {
    renderCard(item());
    expect(screen.getByText('3 glasses / 8 glasses')).toBeInTheDocument();
    expect(screen.getByText(/4 day streak/)).toBeInTheDocument();
    expect(screen.getByText(/Best 9/)).toBeInTheDocument();
    expect(screen.getByText(/Better focus/)).toBeInTheDocument();
  });

  it('increments through the API when +1 is pressed', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ status: 200, ok: true, json: async () => ({ value: 4 }) });
    vi.stubGlobal('fetch', fetchMock);
    renderCard(item());

    await userEvent.click(screen.getByRole('button', { name: 'Increase' }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const [url, init] = fetchMock.mock.calls[0];
    expect(url.pathname).toBe('/api/habits/h1/logs/2026-03-18/increment');
    expect(init).toMatchObject({ method: 'POST', body: '{"delta":1}' });
  });

  it('warns when the streak is at risk and nothing is done yet', () => {
    renderCard(item({}, { streak: { current: 4, longest: 4, at_risk: true } }));
    expect(screen.getByText(/Streak at risk/)).toBeInTheDocument();
  });

  it('offers slip logging and craving help for avoid habits', () => {
    renderCard(item({ type: 'avoid', target: 0, unit: 'cigarettes', name: 'No smoking' }, { value: 0, done: true, progress: 1 }));
    expect(screen.getByText('Clean')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Log a slip' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Craving/ })).toBeInTheDocument();
  });
});
