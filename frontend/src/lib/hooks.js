import { useEffect, useState } from 'react';
import { toKey } from './dates.js';

export function useNow(ms = 1000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), ms);
    return () => clearInterval(id);
  }, [ms]);
  return now;
}

const pad = (n) => String(n).padStart(2, '0');
const minutesOf = (hhmm) => {
  const [h, m] = hhmm.split(':').map(Number);
  return h * 60 + m;
};

/**
 * Items whose reminder time has passed and that aren't done yet (shown as an in-app banner).
 * With notification permission, also fires one browser notification per habit per day.
 * Browser notifications only fire while the tab/PWA is open; true background push needs a
 * service worker + push server (see README roadmap).
 */
export function useReminders(items, today, now, enabled) {
  const d = new Date(now);
  const nowMin = d.getHours() * 60 + d.getMinutes();
  const due = enabled
    ? items.filter((i) => i.habit.reminder && i.scheduled && !i.done && nowMin >= minutesOf(i.habit.reminder))
    : [];
  const dueKey = due.map((i) => i.habit.id).join(',');

  useEffect(() => {
    if (typeof Notification === 'undefined' || Notification.permission !== 'granted') return;
    due.forEach(({ habit }) => {
      if (nowMin - minutesOf(habit.reminder) > 120) return; // don't nag about something from hours ago
      const key = `habitual.reminded.${today}.${habit.id}`;
      try {
        if (localStorage.getItem(key)) return;
        localStorage.setItem(key, '1');
        new Notification(`${habit.icon} ${habit.name}`, { body: habit.why || 'Time for your habit.' });
      } catch {
        /* some mobile browsers only allow notifications via service workers */
      }
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dueKey, today]);

  return due;
}

export const clock = (ms) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  return `${h ? h + ':' + pad(m) : m}:${pad(s % 60)}`;
};

/** The user's local calendar day, refreshed across midnight. The server never guesses it. */
export function useToday() {
  const now = useNow(30000);
  return { today: toKey(new Date(now)), now };
}
