import { DAY_NAMES } from './dates.js';

export const TYPES = {
  check: { label: 'Yes / No', hint: 'Gym, yoga, reading…' },
  count: { label: 'Quantity', hint: 'Water, pages, steps…' },
  duration: { label: 'Time', hint: 'Work, relaxing, sleep…' },
  avoid: { label: 'Avoid / limit', hint: 'Smoking, drinking, junk food…' },
};

export function formatValue(habit, v) {
  if (habit.type === 'duration') {
    const m = Math.round(v);
    return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`;
  }
  return `${Math.round(v * 10) / 10}${habit.unit ? ' ' + habit.unit : ''}`;
}

export function scheduleLabel(h) {
  if (h.type === 'avoid') {
    return h.target === 0 ? 'Quit completely' : `Max ${h.target}${h.unit ? ' ' + h.unit : ''} / day`;
  }
  const goal =
    h.type === 'check' ? '' : h.type === 'duration' ? formatValue(h, h.target) : `${h.target}${h.unit ? ' ' + h.unit : ''}`;
  const days = h.days.length === 7 ? 'daily' : h.days.map((d) => DAY_NAMES[d]).join(' ');
  return [goal, days].filter(Boolean).join(' · ');
}

/**
 * Mirrors the server's completion rule, used ONLY to update the screen optimistically while a
 * request is in flight. The server's answer replaces it as soon as the request settles.
 */
export function derive(habit, value) {
  if (habit.type === 'check') {
    const done = value >= 1;
    return { done, progress: done ? 1 : 0 };
  }
  if (habit.type === 'avoid') {
    const done = value <= habit.target;
    return { done, progress: done ? 1 : 0 };
  }
  return {
    done: value >= habit.target,
    progress: habit.target > 0 ? Math.min(1, value / habit.target) : 0,
  };
}
