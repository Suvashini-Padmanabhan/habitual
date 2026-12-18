import { useState } from 'react';
import Ring from './Ring.jsx';
import { useIncrement, useSetLog, useStartTimer, useUndoSlip } from '../api/hooks.js';
import { formatValue, scheduleLabel } from '../lib/format.js';

export default function HabitCard({ item, dateKey, today, timerBusy, onEdit, onCraving, onSlip }) {
  const { habit: h, value: v, done, scheduled, streak: st, consistency_30d: cons, milestone: badge } = item;
  const [timerMenu, setTimerMenu] = useState(false);
  const isToday = dateKey === today;

  const increment = useIncrement();
  const setLog = useSetLog();
  const startTimer = useStartTimer();
  const undoSlip = useUndoSlip();
  const add = (delta) => increment.mutate({ habitId: h.id, date: dateKey, delta });

  let status;
  if (h.type === 'check') status = done ? 'Done' : 'Not yet';
  else if (h.type === 'avoid')
    status = v === 0 ? 'Clean' : `${v} ${h.unit || 'slip' + (v > 1 ? 's' : '')}${h.target ? ` (max ${h.target})` : ''}`;
  else status = `${formatValue(h, v)} / ${formatValue(h, h.target)}`;

  return (
    <article className={`card habit${done ? ' is-done' : ''}${!scheduled ? ' rest' : ''}`}>
      <Ring value={item.progress} done={done}>
        {h.icon}
      </Ring>

      <div className="habit-main">
        <div className="habit-title">
          <h3>{h.name}</h3>
          {!scheduled && <span className="tag">Rest day</span>}
          <button className="icon-btn subtle" onClick={() => onEdit(h)} aria-label={`Edit ${h.name}`}>
            ⋯
          </button>
        </div>
        <p className="muted small">{scheduleLabel(h)}</p>

        <div className="chips">
          <span className="chip" title="Streaks forgive one miss; two scheduled misses in a row reset it.">
            🔥 {st.current} {h.type === 'avoid' ? 'days clean' : 'day streak'}
          </span>
          {st.longest > st.current && <span className="chip ghost">Best {st.longest}</span>}
          {badge && <span className="chip gold">🏅 {badge}</span>}
          {cons != null && <span className="chip ghost">{cons}% · 30d</span>}
          {item.money_saved > 0 && <span className="chip ghost">≈ {Math.round(item.money_saved)} saved</span>}
          {item.urges_beaten > 0 && <span className="chip ghost">{item.urges_beaten} cravings beaten</span>}
        </div>

        {st.at_risk && isToday && !done && (
          <p className="risk small">Streak at risk: do this today to keep it alive.</p>
        )}
        {h.why && (!done || st.at_risk) && <p className="why small">“{h.why}”</p>}
      </div>

      <div className="habit-actions">
        <div className={`status${done ? ' ok' : ''}`}>{status}</div>

        {h.type === 'check' && (
          <button
            className={`btn ${done ? 'btn-soft' : 'btn-primary'}`}
            onClick={() => setLog.mutate({ habitId: h.id, date: dateKey, value: done ? 0 : 1 })}
          >
            {done ? 'Undo' : 'Mark done'}
          </button>
        )}

        {h.type === 'count' && (
          <div className="stepper">
            <button className="btn btn-soft" onClick={() => add(-1)} disabled={v <= 0} aria-label="Decrease">
              −
            </button>
            <button className="btn btn-primary" onClick={() => add(1)} aria-label="Increase">
              +1
            </button>
          </div>
        )}

        {h.type === 'duration' && (
          <div className="stack">
            <div className="stepper">
              <button className="btn btn-soft" onClick={() => add(-15)} disabled={v <= 0}>
                −15
              </button>
              {[15, 30, 60].map((m) => (
                <button key={m} className="btn btn-primary" onClick={() => add(m)}>
                  +{m}
                </button>
              ))}
            </div>
            {isToday &&
              (timerMenu ? (
                <div className="stepper">
                  {[
                    ['Stopwatch', null],
                    ['25 min', 25],
                    ['50 min', 50],
                  ].map(([label, m]) => (
                    <button
                      key={label}
                      className="btn btn-soft"
                      onClick={() => {
                        startTimer.mutate({ habit_id: h.id, date: dateKey, limit_min: m });
                        setTimerMenu(false);
                      }}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              ) : (
                <button
                  className="btn btn-soft"
                  disabled={timerBusy}
                  onClick={() => setTimerMenu(true)}
                  title={timerBusy ? 'A timer is already running' : ''}
                >
                  ▶ Start timer
                </button>
              ))}
          </div>
        )}

        {h.type === 'avoid' && (
          <div className="stack">
            <div className="stepper">
              <button
                className="btn btn-soft"
                onClick={() => undoSlip.mutate({ habitId: h.id, date: dateKey })}
                disabled={v <= 0}
              >
                Undo
              </button>
              <button className="btn btn-danger" onClick={() => onSlip(h, dateKey)}>
                Log a slip
              </button>
            </div>
            {isToday && (
              <button className="btn btn-primary" onClick={() => onCraving(h)}>
                Craving? Ride it out
              </button>
            )}
          </div>
        )}
      </div>
    </article>
  );
}
