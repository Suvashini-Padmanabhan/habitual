import { NavLink, Outlet, Route, Routes } from 'react-router-dom';
import ErrorBoundary from './components/ErrorBoundary.jsx';
import TimerBar from './components/TimerBar.jsx';
import TodayPage from './pages/TodayPage.jsx';
import CalendarPage from './pages/CalendarPage.jsx';
import InsightsPage from './pages/InsightsPage.jsx';
import SettingsPage from './pages/SettingsPage.jsx';

const TABS = [
  ['/', 'Today'],
  ['/calendar', 'Calendar'],
  ['/insights', 'Insights'],
  ['/settings', 'Settings'],
];

function Layout() {
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">Habitual</div>
        <nav aria-label="Main">
          {TABS.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <TimerBar />
      <main>
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>
    </div>
  );
}

function NotFound() {
  return (
    <div className="empty card">
      <h2>Page not found</h2>
      <NavLink className="btn btn-primary" to="/">
        Back to Today
      </NavLink>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<TodayPage />} />
        <Route path="calendar" element={<CalendarPage />} />
        <Route path="insights" element={<InsightsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
