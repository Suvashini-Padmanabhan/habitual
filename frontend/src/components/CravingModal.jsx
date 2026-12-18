import { useState } from 'react';
import Modal from './Modal.jsx';
import { clock, useNow } from '../lib/hooks.js';

const DURATION = 10 * 60 * 1000; // cravings typically peak and pass within ~10 minutes

export default function CravingModal({ habit, onBeaten, onSlip, onClose }) {
  const [endAt] = useState(() => Date.now() + DURATION);
  const now = useNow(250);
  const left = Math.max(0, endAt - now);
  const phase = Math.floor(((DURATION - left) / 4000) % 2) === 0 ? 'Breathe in…' : 'Breathe out…';

  return (
    <Modal title="Ride out the urge" onClose={onClose}>
      <div className="craving">
        <div className="breath" aria-hidden="true"><span>{left > 0 ? phase : 'You did it'}</span></div>
        <div className="timer-clock big">{clock(left)}</div>
        <p className="muted center">
          Urges rise, peak and fade, usually within a few minutes. Just watch it pass. Drink some water or take a short walk.
        </p>
        {habit.why && <p className="why center">“{habit.why}”</p>}
        <div className="stepper">
          <button className="btn btn-primary" onClick={onBeaten}>I got through it 💪</button>
          <button className="btn btn-soft" onClick={onSlip}>I slipped</button>
        </div>
      </div>
    </Modal>
  );
}
