import { QueryGate } from '../components/Status.jsx';
import { useInsights } from '../api/hooks.js';
import { formatValue } from '../lib/format.js';
import { formatShort } from '../lib/dates.js';
import { useToday } from '../lib/hooks.js';

function Bars({ items }) {
  return (
    <div className="bars">
      {items.map((b) => (
        <div key={b.label} className="bar-col" title={b.title}>
          <div className="bar-track">
            <div className="bar-fill" style={{ height: `${b.value == null ? 0 : Math.max(2, b.value)}%` }} />
          </div>
          <span className="small muted">{b.label}</span>
        </div>
      ))}
    </div>
  );
}

export default function InsightsPage() {
  const { today } = useToday();
  const query = useInsights(today);

  return (
    <QueryGate query={query}>
      {(d) =>
        d.habits.length === 0 ? (
          <div className="empty card">
            <h2>Nothing to analyse yet</h2>
            <p className="muted">Insights appear after a few days of tracking.</p>
          </div>
        ) : (
          <section>
            <h1>Insights</h1>

            <div className="tiles">
              <div className="tile">
                <span className="muted small">7-day completion</span>
                <strong>{d.avg_7d == null ? '–' : d.avg_7d + '%'}</strong>
              </div>
              <div className="tile">
                <span className="muted small">Best current streak</span>
                <strong>🔥 {d.best_streak}</strong>
              </div>
              <div className="tile">
                <span className="muted small">Avg mood (30d)</span>
                <strong>{d.avg_mood_30d ?? '–'}</strong>
              </div>
              {d.avg_sleep_minutes != null && (
                <div className="tile">
                  <span className="muted small">Avg sleep (30d)</span>
                  <strong>{formatValue({ type: 'duration' }, d.avg_sleep_minutes)}</strong>
                </div>
              )}
              {d.total_saved > 0 && (
                <div className="tile">
                  <span className="muted small">Saved by quitting</span>
                  <strong>{Math.round(d.total_saved)}</strong>
                </div>
              )}
            </div>

            <div className="card">
              <h3>What your data says</h3>
              {d.insights.length ? (
                <ul className="insights">
                  {d.insights.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                </ul>
              ) : (
                <p className="muted">Keep logging. Patterns show up after about two weeks.</p>
              )}
            </div>

            <div className="card">
              <h3>Weekly completion</h3>
              <Bars
                items={d.weekly.map((w) => ({
                  label: formatShort(w.start),
                  value: w.pct,
                  title: w.pct == null ? 'No data' : `${w.pct}%`,
                }))}
              />
            </div>

            <div className="card">
              <h3>Best days of the week</h3>
              <Bars
                items={d.weekdays.map((w) => ({
                  label: w.day,
                  value: w.pct,
                  title: w.pct == null ? 'No data' : `${w.pct}%`,
                }))}
              />
            </div>

            <div className="card">
              <h3>Per habit</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Habit</th>
                      <th>30-day</th>
                      <th>Streak</th>
                      <th>Best</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.habits.map((s) => (
                      <tr key={s.habit.id}>
                        <td>
                          {s.habit.icon} {s.habit.name}
                        </td>
                        <td>
                          <div className="mini-bar">
                            <div style={{ width: `${s.consistency_30d ?? 0}%` }} />
                          </div>
                          <span className="small">{s.consistency_30d == null ? '–' : s.consistency_30d + '%'}</span>
                        </td>
                        <td>{s.current}</td>
                        <td>{s.longest}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {d.triggers.length > 0 && (
              <div className="card">
                <h3>What triggers your slips</h3>
                <div className="chips wrap">
                  {d.triggers.map((t) => (
                    <span key={t.trigger} className="chip">
                      {t.trigger} · {t.count}
                    </span>
                  ))}
                </div>
                <p className="muted small">
                  Plan a replacement action for your top trigger. That is the most effective way to cut slips.
                </p>
              </div>
            )}
          </section>
        )
      }
    </QueryGate>
  );
}
