import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import HabitCard from '../components/HabitCard.jsx';
import HabitForm from '../components/HabitForm.jsx';
import CravingModal from '../components/CravingModal.jsx';
import SlipDialog from '../components/SlipDialog.jsx';
import { QueryGate } from '../components/Status.jsx';
import {
  useAddSlip, useAddUrge, useDay, useDeleteHabit, useLoadDemo, useSaveHabit, useSetMood, useTimer,
} from '../api/hooks.js';
import { addDays, formatLong } from '../lib/dates.js';
import { useReminders, useToday } from '../lib/hooks.js';

const MOODS = ['😞', '🙁', '😐', '🙂', '😄'];
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

export default function TodayPage() {
  const { today, now } = useToday();
  const [params, setParams] = useSearchParams();
  const requested = params.get('date');
  const viewDate = requested && DATE_RE.test(requested) && requested < today ? requested : today;
  const setViewDate = (key) => setParams(key >= today ? {} : { date: key });
  const isToday = viewDate === today;

  const query = useDay(viewDate, today);
  const timer = useTimer();
  const reminders = useReminders(query.data?.items ?? [], today, now, isToday);

  const [editing, setEditing] = useState(null); // null | 'new' | habit
  const [craving, setCraving] = useState(null);
  const [slip, setSlip] = useState(null); // { habit, date }

  const saveHabit = useSaveHabit();
  const deleteHabit = useDeleteHabit();
  const addSlip = useAddSlip();
  const addUrge = useAddUrge();
  const setMood = useSetMood();
  const loadDemo = useLoadDemo();

  return (
    <section>
      <div className="daynav">
        <button className="icon-btn" onClick={() => setViewDate(addDays(viewDate, -1))} aria-label="Previous day">
          ‹
        </button>
        <div className="daynav-title">
          <h1>{isToday ? 'Today' : formatLong(viewDate)}</h1>
          {isToday && <span className="muted">{formatLong(viewDate)}</span>}
        </div>
        <button className="icon-btn" onClick={() => setViewDate(addDays(viewDate, 1))} disabled={isToday} aria-label="Next day">
          ›
        </button>
        {!isToday && (
          <button className="btn btn-soft" onClick={() => setViewDate(today)}>
            Back to today
          </button>
        )}
      </div>

      <QueryGate query={query}>
        {(day) => (
          <>
            {!isToday && <p className="notice">You are editing a past day. Backfilling is fine, but be honest with yourself.</p>}

            {day.message && (
              <div className="banner">
                <span aria-hidden="true">{day.message.icon}</span>
                <p>{day.message.text}</p>
              </div>
            )}

            {reminders.length > 0 && (
              <div className="banner due">
                <span aria-hidden="true">⏰</span>
                <p>
                  Reminder: {reminders.map((i) => `${i.habit.icon} ${i.habit.name}`).join(', ')}{' '}
                  {reminders.length === 1 ? 'is' : 'are'} still waiting.
                </p>
              </div>
            )}

            {day.completion && (
              <div className="summary">
                <div className="summary-text">
                  <strong>
                    {day.completion.done} of {day.completion.total}
                  </strong>{' '}
                  habits on track
                </div>
                <div className="bar">
                  <div style={{ width: `${day.completion.ratio * 100}%` }} />
                </div>
              </div>
            )}

            {day.items.length > 0 && (
              <div className="mood card">
                <span>How is your mood {isToday ? 'today' : 'that day'}?</span>
                <div className="moods" role="radiogroup" aria-label="Mood">
                  {MOODS.map((m, i) => (
                    <button
                      key={m}
                      role="radio"
                      aria-checked={day.mood === i + 1}
                      className={day.mood === i + 1 ? 'on' : ''}
                      onClick={() => setMood.mutate({ date: viewDate, value: i + 1 })}
                    >
                      {m}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="list">
              {day.items.map((item) => (
                <HabitCard
                  key={item.habit.id}
                  item={item}
                  dateKey={viewDate}
                  today={today}
                  timerBusy={Boolean(timer.data)}
                  onEdit={setEditing}
                  onCraving={setCraving}
                  onSlip={(habit, date) => setSlip({ habit, date })}
                />
              ))}
            </div>

            {day.items.length === 0 && viewDate === today ? (
              <div className="empty card">
                <h2>Build your first habit</h2>
                <p className="muted">Track yes/no habits, quantities, time and things you want to cut down on.</p>
                <div className="stepper center-row">
                  <button className="btn btn-primary" onClick={() => setEditing('new')}>
                    + Add a habit
                  </button>
                  <button className="btn btn-soft" onClick={() => loadDemo.mutate(today)} disabled={loadDemo.isPending}>
                    {loadDemo.isPending ? 'Loading…' : 'Load demo data'}
                  </button>
                </div>
                {loadDemo.isError && <p className="warn">{loadDemo.error.message}</p>}
              </div>
            ) : (
              <button className="btn btn-add" onClick={() => setEditing('new')}>
                + Add habit
              </button>
            )}
          </>
        )}
      </QueryGate>

      {editing && (
        <HabitForm
          habit={editing === 'new' ? null : editing}
          today={today}
          saving={saveHabit.isPending}
          serverError={saveHabit.error?.message}
          onClose={() => {
            saveHabit.reset();
            setEditing(null);
          }}
          onSave={(habit) => saveHabit.mutate(habit, { onSuccess: () => setEditing(null) })}
          onDelete={(id) => deleteHabit.mutate(id, { onSuccess: () => setEditing(null) })}
        />
      )}

      {craving && (
        <CravingModal
          habit={craving}
          onClose={() => setCraving(null)}
          onBeaten={() => {
            addUrge.mutate({ habitId: craving.id, date: today });
            setCraving(null);
          }}
          onSlip={() => {
            setSlip({ habit: craving, date: today });
            setCraving(null);
          }}
        />
      )}

      {slip && (
        <SlipDialog
          habit={slip.habit}
          onClose={() => setSlip(null)}
          onPick={(trigger, reason) => {
            addSlip.mutate({ habitId: slip.habit.id, date: slip.date, trigger, reason });
            setSlip(null);
          }}
        />
      )}
    </section>
  );
}
