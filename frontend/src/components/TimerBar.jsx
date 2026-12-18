import { useEffect, useRef } from 'react';
import { useDiscardTimer, useHabits, useStopTimer, useTimer } from '../api/hooks.js';
import { clock, useNow } from '../lib/hooks.js';

function RunningTimer({ timer, habit, fetchedAt }) {
  const now = useNow(1000);
  const stop = useStopTimer();
  const discard = useDiscardTimer();
  const notified = useRef(false);

  // The server owns the start time; correct for any difference between its clock and ours.
  const skew = Date.parse(timer.server_now) - fetchedAt;
  const elapsed = now + skew - Date.parse(timer.started_at);
  const limitMs = timer.limit_min ? timer.limit_min * 60000 : null;
  const finished = limitMs != null && elapsed >= limitMs;

  useEffect(() => {
    document.title = `${clock(limitMs && !finished ? limitMs - elapsed : elapsed)} · ${habit?.name ?? 'Timer'}`;
    return () => {
      document.title = 'Habitual – Habit Tracker';
    };
  });

  useEffect(() => {
    if (!finished || notified.current) return;
    notified.current = true;
    try {
      if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
        new Notification('Session complete 🎉', { body: `${habit?.name}: ${timer.limit_min} minutes done.` });
      }
    } catch {
      /* ignore */
    }
  }, [finished, habit, timer.limit_min]);

  return (
    <div className={`timerbar${finished ? ' finished' : ''}`} role="timer">
      <div>
        <strong>
          {habit?.icon} {habit?.name}
        </strong>
        <span className="muted small">
          {limitMs ? (finished ? ' · time is up, stop to log it' : ` · ${timer.limit_min} min session`) : ' · stopwatch'}
        </span>
      </div>
      <div className="timer-clock">{clock(limitMs && !finished ? limitMs - elapsed : elapsed)}</div>
      <div className="stepper">
        <button className="btn btn-primary" onClick={() => stop.mutate()} disabled={stop.isPending}>
          Stop &amp; log
        </button>
        <button className="btn btn-soft" onClick={() => discard.mutate()} disabled={discard.isPending}>
          Discard
        </button>
      </div>
    </div>
  );
}

export default function TimerBar() {
  const { data: timer, dataUpdatedAt } = useTimer();
  const { data: habits } = useHabits();
  if (!timer) return null;
  return <RunningTimer timer={timer} habit={habits?.find((h) => h.id === timer.habit_id)} fetchedAt={dataUpdatedAt} />;
}
