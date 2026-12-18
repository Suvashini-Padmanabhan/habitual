export default function Ring({ value, children, done }) {
  const r = 22;
  const c = 2 * Math.PI * r;
  return (
    <div className={`ring${done ? ' done' : ''}`}>
      <svg viewBox="0 0 52 52" aria-hidden="true">
        <circle cx="26" cy="26" r={r} className="ring-bg" />
        <circle cx="26" cy="26" r={r} className="ring-fg" strokeDasharray={c} strokeDashoffset={c * (1 - value)} />
      </svg>
      <span>{children}</span>
    </div>
  );
}
