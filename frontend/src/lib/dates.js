// All dates are handled as local "YYYY-MM-DD" keys so timezones never shift a log to the wrong day.
const pad = (n) => String(n).padStart(2, '0');

export const toKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const fromKey = (k) => {
  const [y, m, d] = k.split('-').map(Number);
  return new Date(y, m - 1, d);
};
export const todayKey = () => toKey(new Date());
export const addDays = (key, n) => {
  const d = fromKey(key);
  d.setDate(d.getDate() + n);
  return toKey(d);
};
export const weekday = (key) => fromKey(key).getDay();
export const diffDays = (a, b) => Math.round((fromKey(a) - fromKey(b)) / 86400000);

/** `count` consecutive day keys ending at endKey (inclusive), oldest first. */
export const rangeKeys = (endKey, count) =>
  Array.from({ length: count }, (_, i) => addDays(endKey, i - (count - 1)));

export const formatLong = (key) =>
  fromKey(key).toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric' });
export const formatShort = (key) =>
  fromKey(key).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
export const monthLabel = (year, month) =>
  new Date(year, month, 1).toLocaleDateString(undefined, { month: 'long', year: 'numeric' });

export const DAY_INITIALS = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
export const DAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
export const ALL_DAYS = [0, 1, 2, 3, 4, 5, 6];
