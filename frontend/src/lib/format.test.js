import { describe, expect, it } from 'vitest';
import { derive, formatValue, scheduleLabel } from './format.js';

const base = { unit: '', days: [0, 1, 2, 3, 4, 5, 6] };

describe('formatValue', () => {
  it('formats minutes as hours and minutes', () => {
    expect(formatValue({ type: 'duration' }, 45)).toBe('45m');
    expect(formatValue({ type: 'duration' }, 125)).toBe('2h 5m');
  });
  it('appends the unit for counts', () => {
    expect(formatValue({ type: 'count', unit: 'glasses' }, 3)).toBe('3 glasses');
  });
});

describe('scheduleLabel', () => {
  it('describes quit-completely and limits', () => {
    expect(scheduleLabel({ ...base, type: 'avoid', target: 0 })).toBe('Quit completely');
    expect(scheduleLabel({ ...base, type: 'avoid', target: 2, unit: 'drinks' })).toBe('Max 2 drinks / day');
  });
  it('lists weekdays unless the habit is daily', () => {
    expect(scheduleLabel({ ...base, type: 'check', target: 1, days: [1, 3] })).toBe('Mon Wed');
    expect(scheduleLabel({ ...base, type: 'count', target: 8, unit: 'glasses' })).toBe('8 glasses · daily');
  });
});

describe('derive (optimistic completion)', () => {
  it('matches the server rules per habit type', () => {
    expect(derive({ type: 'check' }, 1)).toEqual({ done: true, progress: 1 });
    expect(derive({ type: 'count', target: 8 }, 4)).toEqual({ done: false, progress: 0.5 });
    expect(derive({ type: 'duration', target: 30 }, 45)).toEqual({ done: true, progress: 1 });
    expect(derive({ type: 'avoid', target: 0 }, 1)).toEqual({ done: false, progress: 0 });
    expect(derive({ type: 'avoid', target: 2 }, 2)).toEqual({ done: true, progress: 1 });
  });
});
