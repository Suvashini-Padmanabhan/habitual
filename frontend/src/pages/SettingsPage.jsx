import { useRef, useState } from 'react';
import { api } from '../api/client.js';
import { useEraseData, useImportData, useLoadDemo } from '../api/hooks.js';
import { useToday } from '../lib/hooks.js';

export default function SettingsPage() {
  const { today } = useToday();
  const fileRef = useRef(null);
  const [msg, setMsg] = useState('');
  const [confirm, setConfirm] = useState('');
  const supported = typeof Notification !== 'undefined';
  const [perm, setPerm] = useState(supported ? Notification.permission : 'unsupported');

  const importData = useImportData();
  const loadDemo = useLoadDemo();
  const erase = useEraseData();

  const exportData = async () => {
    try {
      const data = await api('/export');
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `habitual-backup-${today}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      setMsg(e.message);
    }
  };

  const onFile = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      importData.mutate(data, {
        onSuccess: (r) => setMsg(`Imported ${r.habits} habits.`),
        onError: (err) => setMsg(`Import failed: ${err.message}`),
      });
    } catch {
      setMsg('That file is not a valid backup.');
    }
  };

  const danger = (id, action) => () => {
    if (confirm === id) {
      action();
      setConfirm('');
    } else setConfirm(id);
  };

  return (
    <section>
      <h1>Settings</h1>

      <div className="card">
        <h3>Reminders</h3>
        <p className="muted">
          Habits with a reminder time show an in-app banner, and can also send a browser notification while this tab or
          installed app is open.
        </p>
        {perm === 'unsupported' && <p className="warn">This browser does not support notifications.</p>}
        {perm === 'default' && (
          <button className="btn btn-primary" onClick={async () => setPerm(await Notification.requestPermission())}>
            Enable notifications
          </button>
        )}
        {perm === 'granted' && <p className="ok">Notifications are on.</p>}
        {perm === 'denied' && <p className="warn">Notifications are blocked. Allow them in your browser's site settings.</p>}
      </div>

      <div className="card">
        <h3>Your data</h3>
        <p className="muted">Stored in the API's PostgreSQL database. Export a JSON backup any time, or restore one.</p>
        <div className="stepper wrap">
          <button className="btn btn-soft" onClick={exportData}>
            Export JSON
          </button>
          <button className="btn btn-soft" onClick={() => fileRef.current?.click()}>
            Import JSON
          </button>
          <input ref={fileRef} type="file" accept="application/json" hidden onChange={onFile} />
        </div>
        {msg && (
          <p className="small" role="status">
            {msg}
          </p>
        )}
      </div>

      <div className="card">
        <h3>Demo &amp; reset</h3>
        <div className="stepper wrap">
          <button className="btn btn-soft" onClick={danger('demo', () => loadDemo.mutate(today))}>
            {confirm === 'demo' ? 'Replace my data with demo?' : 'Load demo data'}
          </button>
          <button className="btn btn-danger-ghost" onClick={danger('reset', () => erase.mutate())}>
            {confirm === 'reset' ? 'Click again to erase everything' : 'Erase all data'}
          </button>
        </div>
        {loadDemo.isError && <p className="warn small">{loadDemo.error.message}</p>}
      </div>
    </section>
  );
}
