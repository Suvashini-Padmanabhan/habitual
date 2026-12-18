import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { QueryGate } from '../components/Status.jsx';
import { useCalendar, useHabits } from '../api/hooks.js';
import { DAY_INITIALS, addDays, formatLong, fromKey, monthLabel, toKey, weekday } from '../lib/dates.js';
import { useToday } from '../lib/hooks.js';

const level = (ratio) => (ratio == null ? -1 : ratio === 0 ? 0 : ratio < 0.34 ? 1 : ratio < 0.67 ? 2 : ratio < 1 ? 3 : 4);

function useInfo(data, habitId) {
  return useMemo(() => {
    const byDate = new Map((data ?? []).map((d) => [d.date, d]));
    return (key) => {
      const d = byDate.get(key);
      if (!d || d.ratio == null) return null;
      return { ratio: d.ratio, label: habitId ? `${Math.round(d.ratio * 100)}%` : `${d.done}/${d.total}` };
    };
  }, [data, habitId]);
}

function Heatmap({ today, habitId, onPick }) {
  const weeks = 20;
  const start = addDays(today, -weekday(today) - (weeks - 1) * 7);
  const query = useCalendar(start, today, habitId);
  const info = useInfo(query.data, habitId);
  const cols = Array.from({ length: weeks }, (_, w) => addDays(start, w * 7));

  return (
    <QueryGate query={query}>
      {() => (
        <div className="heat-wrap">
          <div className="heat-months" style={{ gridTemplateColumns: `repeat(${weeks}, 1fr)` }}>
            {cols.map((c, i) => {
              const d = fromKey(c);
              const show = i === 0 || fromKey(cols[i - 1]).getMonth() !== d.getMonth();
              return <span key={c}>{show ? d.toLocaleDateString(undefined, { month: 'short' }) : ''}</span>;
            })}
          </div>
          <div className="heat" style={{ gridTemplateColumns: `repeat(${weeks}, 1fr)` }}>
            {cols.map((c) =>
              Array.from({ length: 7 }, (_, d) => addDays(c, d)).map((k) => {
                if (k > today) return <span key={k} className="cell blank" />;
                const i = info(k);
                return (
                  <button
                    key={k}
                    className={`cell l${level(i?.ratio)}`}
                    title={`${formatLong(k)}${i ? ' · ' + i.label : ' · nothing scheduled'}`}
                    onClick={() => onPick(k)}
                    aria-label={`${formatLong(k)} ${i ? i.label : ''}`}
                  />
                );
              }),
            )}
          </div>
          <div className="legend muted small">
            Less{' '}
            {[0, 1, 2, 3, 4].map((l) => (
              <span key={l} className={`cell l${l}`} />
            ))}{' '}
            More
          </div>
        </div>
      )}
    </QueryGate>
  );
}

function Month({ today, habitId, onPick }) {
  const t = fromKey(today);
  const [ym, setYm] = useState({ y: t.getFullYear(), m: t.getMonth() });
  const first = new Date(ym.y, ym.m, 1);
  const days = new Date(ym.y, ym.m + 1, 0).getDate();
  const lastKey = toKey(new Date(ym.y, ym.m, days));
  const query = useCalendar(toKey(first), lastKey < today ? lastKey : today, habitId);
  const info = useInfo(query.data, habitId);
  const atCurrent = ym.y === t.getFullYear() && ym.m === t.getMonth();
  const shift = (n) => {
    const d = new Date(ym.y, ym.m + n, 1);
    setYm({ y: d.getFullYear(), m: d.getMonth() });
  };

  return (
    <div>
      <div className="month-head">
        <button className="icon-btn" onClick={() => shift(-1)} aria-label="Previous month">
          ‹
        </button>
        <h3>{monthLabel(ym.y, ym.m)}</h3>
        <button className="icon-btn" onClick={() => shift(1)} disabled={atCurrent} aria-label="Next month">
          ›
        </button>
      </div>
      <div className="month-grid">
        {DAY_INITIALS.map((d, i) => (
          <div key={i} className="dow">
            {d}
          </div>
        ))}
        {Array.from({ length: first.getDay() }, (_, i) => (
          <div key={'b' + i} />
        ))}
        {Array.from({ length: days }, (_, i) => {
          const key = toKey(new Date(ym.y, ym.m, i + 1));
          const future = key > today;
          const inf = future ? null : info(key);
          return (
            <button
              key={key}
              disabled={future}
              className={`day l${level(inf?.ratio)}${key === today ? ' today' : ''}`}
              onClick={() => onPick(key)}
              title={inf ? inf.label : ''}
            >
              <span>{i + 1}</span>
              {inf && <small>{inf.label}</small>}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default function CalendarPage() {
  const { today } = useToday();
  const navigate = useNavigate();
  const habits = useHabits();
  const [filter, setFilter] = useState('all');
  const habitId = filter === 'all' ? undefined : filter;
  const openDay = (key) => navigate(key >= today ? '/' : `/?date=${key}`);

  return (
    <QueryGate query={habits}>
      {(list) =>
        list.length === 0 ? (
          <div className="empty card">
            <h2>No data yet</h2>
            <p className="muted">Add a habit and log a few days to see your calendar fill up.</p>
          </div>
        ) : (
          <section>
            <div className="section-head">
              <h1>Calendar</h1>
              <select value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter by habit">
                <option value="all">All habits</option>
                {list.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.icon} {h.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="card">
              <h3>Last 20 weeks</h3>
              <Heatmap today={today} habitId={habitId} onPick={openDay} />
            </div>
            <div className="card">
              <Month today={today} habitId={habitId} onPick={openDay} />
            </div>
            <p className="muted small center">Tap any day to view or edit it.</p>
          </section>
        )
      }
    </QueryGate>
  );
}
