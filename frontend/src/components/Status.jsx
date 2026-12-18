export function Loading({ label = 'Loading…' }) {
  return (
    <div className="skeleton" role="status" aria-live="polite">
      <div className="sk-line wide" />
      <div className="sk-card" />
      <div className="sk-card" />
      <span className="sr-only">{label}</span>
    </div>
  );
}

export function ErrorBox({ error, onRetry }) {
  return (
    <div className="card error-box" role="alert">
      <h2>Something went wrong</h2>
      <p className="muted">{error?.message ?? 'Unexpected error'}</p>
      {onRetry && (
        <button className="btn btn-primary" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

/** Renders loading / error states for a React Query result, then the children once data exists. */
export function QueryGate({ query, children }) {
  if (query.isPending) return <Loading />;
  if (query.isError && !query.data) return <ErrorBox error={query.error} onRetry={() => query.refetch()} />;
  return children(query.data);
}
