import { useState } from 'react';
import Modal from './Modal.jsx';

const TRIGGERS = ['Stress', 'Social', 'Boredom', 'After meals', 'Tired', 'Other'];

export default function SlipDialog({ habit, onPick, onClose }) {
  const [trigger, setTrigger] = useState(null);
  const [reason, setReason] = useState('');
  const isOther = trigger === 'Other';
  const ready = trigger && (!isOther || reason.trim().length > 0);

  const submit = (e) => {
    e.preventDefault();
    if (ready) onPick(trigger, isOther ? reason.trim() : '');
  };

  return (
    <Modal title={`Log a slip: ${habit.name}`} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <p className="muted">A slip is data, not failure. What set it off? Spotting your triggers is how you beat them.</p>
        <div className="chips wrap" role="radiogroup" aria-label="Trigger">
          {TRIGGERS.map((t) => (
            <button
              type="button"
              key={t}
              role="radio"
              aria-checked={trigger === t}
              className={`btn btn-soft pick${trigger === t ? ' on' : ''}`}
              onClick={() => setTrigger(t)}
            >
              {t}
            </button>
          ))}
        </div>

        {isOther && (
          <label>
            What happened?
            <textarea
              autoFocus
              rows="3"
              maxLength={200}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Write the reason in your own words"
              required
            />
            <small className="muted">{reason.length}/200</small>
          </label>
        )}

        <div className="form-actions">
          <span className="small muted">Your streak resets, but your history and progress stay.</span>
          <span className="spacer" />
          <button type="submit" className="btn btn-danger" disabled={!ready}>
            Log slip
          </button>
        </div>
      </form>
    </Modal>
  );
}
