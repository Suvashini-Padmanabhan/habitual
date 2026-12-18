import { useState } from 'react';
import Modal from './Modal.jsx';
import { TYPES, formatValue } from '../lib/format.js';
import { ALL_DAYS, DAY_NAMES } from '../lib/dates.js';

const ICONS = ['✅', '🏋️', '💧', '💻', '🧘', '😴', '🤸', '📚', '🚭', '🍷', '🏃', '🥗', '🧠', '🎸', '📵', '🌿'];
const DEFAULTS = {
  check: { target: 1, unit: '' },
  count: { target: 8, unit: 'glasses' },
  duration: { target: 30, unit: '' },
  avoid: { target: 0, unit: 'cigarettes' },
};

const PRESETS = [
  ['Every day', ALL_DAYS],
  ['Weekdays', [1, 2, 3, 4, 5]],
  ['Weekends', [0, 6]],
  ['Alternate: Mon Wed Fri', [1, 3, 5]],
  ['Alternate: Tue Thu Sat', [2, 4, 6]],
];
const sameDays = (a, b) => a.length === b.length && a.every((d, i) => d === b[i]);

const blank = (today) => ({
  name: '', icon: '✅', type: 'check', target: 1, unit: '', days: ALL_DAYS, why: '',
  reminder: '', baseline: 0, cost: 0, created_on: today,
});

export default function HabitForm({ habit, today, onSave, onDelete, onClose, saving, serverError }) {
  const editing = Boolean(habit);
  const [h, setH] = useState(() => habit ?? blank(today));
  const [error, setError] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const set = (patch) => setH((x) => ({ ...x, ...patch }));

  const changeType = (type) => set({ type, ...DEFAULTS[type], days: type === 'avoid' ? ALL_DAYS : h.days });
  const toggleDay = (d) => set({ days: h.days.includes(d) ? h.days.filter((x) => x !== d) : [...h.days, d].sort() });

  const submit = (e) => {
    e.preventDefault();
    const target = Number(h.target);
    if (!h.name.trim()) return setError('Give your habit a name.');
    if (!Number.isFinite(target) || target < 0) return setError('Target must be a number.');
    if (h.type !== 'check' && h.type !== 'avoid' && target <= 0) return setError('Target must be greater than 0.');
    if (h.type !== 'avoid' && h.days.length === 0) return setError('Pick at least one day.');
    onSave({
      ...h,
      id: editing ? h.id : undefined,
      name: h.name.trim(),
      target: h.type === 'check' ? 1 : target,
      baseline: Number(h.baseline) || 0,
      cost: Number(h.cost) || 0,
      why: h.why.trim(),
    });
  };

  return (
    <Modal title={editing ? 'Edit habit' : 'New habit'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>
          Name
          <input autoFocus value={h.name} onChange={(e) => set({ name: e.target.value })} placeholder="e.g. Go to the gym" maxLength={40} />
        </label>

        <div>
          <span className="label">Icon</span>
          <div className="chips wrap">
            {ICONS.map((i) => (
              <button type="button" key={i} className={`emoji${h.icon === i ? ' on' : ''}`} onClick={() => set({ icon: i })} aria-label={`Icon ${i}`}>{i}</button>
            ))}
          </div>
        </div>

        <div>
          <span className="label">Type</span>
          <div className="seg">
            {Object.entries(TYPES).map(([k, t]) => (
              <button type="button" key={k} className={h.type === k ? 'on' : ''} onClick={() => changeType(k)}>{t.label}</button>
            ))}
          </div>
          <p className="muted small">{TYPES[h.type].hint}</p>
        </div>

        {h.type !== 'check' && (
          <div className="row">
            <label>
              {h.type === 'duration' ? 'Daily goal (minutes)' : h.type === 'avoid' ? 'Max per day (0 = quit)' : 'Daily goal'}
              <input type="number" min="0" step="any" value={h.target} onChange={(e) => set({ target: e.target.value })} />
              {h.type === 'duration' && Number(h.target) > 0 && <small className="muted">= {formatValue(h, Number(h.target))}</small>}
            </label>
            {h.type !== 'duration' && (
              <label>
                Unit
                <input value={h.unit} onChange={(e) => set({ unit: e.target.value })} placeholder="glasses, pages…" maxLength={14} />
              </label>
            )}
          </div>
        )}

        {h.type === 'avoid' && (
          <div className="row">
            <label>
              Used to have / day
              <input type="number" min="0" step="any" value={h.baseline} onChange={(e) => set({ baseline: e.target.value })} />
            </label>
            <label>
              Cost per unit
              <input type="number" min="0" step="any" value={h.cost} onChange={(e) => set({ cost: e.target.value })} />
            </label>
          </div>
        )}

        {h.type !== 'avoid' && (
          <div>
            <span className="label">Days</span>
            <div className="presets">
              {PRESETS.map(([label, days]) => (
                <button
                  type="button"
                  key={label}
                  className={`preset${sameDays(h.days, days) ? ' on' : ''}`}
                  aria-pressed={sameDays(h.days, days)}
                  onClick={() => set({ days })}
                >
                  {label}
                </button>
              ))}
            </div>
            <div className="days">
              {ALL_DAYS.map((d) => (
                <button type="button" key={d} className={h.days.includes(d) ? 'on' : ''} onClick={() => toggleDay(d)} aria-pressed={h.days.includes(d)}>
                  {DAY_NAMES[d]}
                </button>
              ))}
            </div>
            <p className="muted small">
              {h.days.length === 7 ? 'All 7 days.' : `${h.days.length} of 7 days.`} Rest days never break your streak.
            </p>
          </div>
        )}

        <label>
          <span>Reminder time <span className="muted">(optional)</span></span>
          <input type="time" value={h.reminder} onChange={(e) => set({ reminder: e.target.value })} />
        </label>

        <label>
          <span>Why does this matter to you? <span className="muted">(shown on tough days)</span></span>
          <textarea rows="2" value={h.why} onChange={(e) => set({ why: e.target.value })} maxLength={140} />
        </label>

        {(error || serverError) && <p className="warn" role="alert">{error || serverError}</p>}

        <div className="form-actions">
          {editing && (
            <button
              type="button"
              className="btn btn-danger-ghost"
              onClick={() => (confirmDelete ? onDelete(h.id) : setConfirmDelete(true))}
            >
              {confirmDelete ? 'Click again to delete' : 'Delete'}
            </button>
          )}
          <span className="spacer" />
          <button type="button" className="btn btn-soft" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving…' : editing ? 'Save' : 'Add habit'}
          </button>
        </div>
      </form>
    </Modal>
  );
}
