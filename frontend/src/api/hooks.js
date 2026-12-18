import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from './client.js';
import { derive } from '../lib/format.js';

// ---------- queries ----------
export const useDay = (date, today) =>
  useQuery({
    queryKey: ['day', date, today],
    queryFn: () => api(`/days/${date}`, { params: { today } }),
    placeholderData: keepPreviousData,
  });

export const useHabits = () => useQuery({ queryKey: ['habits'], queryFn: () => api('/habits') });

export const useCalendar = (start, end, habitId) =>
  useQuery({
    queryKey: ['calendar', start, end, habitId ?? 'all'],
    queryFn: () => api('/calendar', { params: { start, end, habit_id: habitId } }),
    placeholderData: keepPreviousData,
  });

export const useInsights = (today) =>
  useQuery({ queryKey: ['insights', today], queryFn: () => api('/insights', { params: { today } }) });

export const useTimer = () => useQuery({ queryKey: ['timer'], queryFn: () => api('/timer') });

// ---------- mutations ----------
const DATA_KEYS = ['day', 'calendar', 'insights', 'habits'];
const refreshData = (qc) => Promise.all(DATA_KEYS.map((k) => qc.invalidateQueries({ queryKey: [k] })));

function useDataMutation(mutationFn, { alsoTimer = false } = {}) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => {
      if (alsoTimer) qc.invalidateQueries({ queryKey: ['timer'] });
      return refreshData(qc);
    },
  });
}

/**
 * Logging a value updates the screen instantly (optimistic) and the server stays the source of
 * truth: the result is re-fetched when the request settles, and rolled back on error.
 */
function useLogMutation(mutationFn, nextValue) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn,
    onMutate: async (vars) => {
      await qc.cancelQueries({ queryKey: ['day'] });
      const previous = qc.getQueriesData({ queryKey: ['day'] });
      qc.setQueriesData({ queryKey: ['day'] }, (day) => {
        if (!day || day.date !== vars.date) return day;
        return {
          ...day,
          items: day.items.map((it) => {
            if (it.habit.id !== vars.habitId) return it;
            const value = nextValue(it.value, vars);
            return { ...it, value, ...derive(it.habit, value) };
          }),
        };
      });
      return { previous };
    },
    onError: (_err, _vars, ctx) => ctx?.previous.forEach(([key, data]) => qc.setQueryData(key, data)),
    onSettled: () => refreshData(qc),
  });
}

export const useIncrement = () =>
  useLogMutation(
    ({ habitId, date, delta }) =>
      api(`/habits/${habitId}/logs/${date}/increment`, { method: 'POST', body: { delta } }),
    (value, { delta }) => Math.max(0, value + delta),
  );

export const useSetLog = () =>
  useLogMutation(
    ({ habitId, date, value }) => api(`/habits/${habitId}/logs/${date}`, { method: 'PUT', body: { value } }),
    (_old, { value }) => value,
  );

export const useSaveHabit = () =>
  useDataMutation(({ id, ...body }) =>
    id ? api(`/habits/${id}`, { method: 'PUT', body }) : api('/habits', { method: 'POST', body }),
  );

export const useDeleteHabit = () =>
  useDataMutation((id) => api(`/habits/${id}`, { method: 'DELETE' }), { alsoTimer: true });

export const useAddSlip = () =>
  useDataMutation(({ habitId, date, trigger, reason }) =>
    api(`/habits/${habitId}/slips`, { method: 'POST', body: { date, trigger, reason: reason ?? '' } }),
  );

export const useUndoSlip = () =>
  useDataMutation(({ habitId, date }) =>
    api(`/habits/${habitId}/slips/latest`, { method: 'DELETE', params: { date } }),
  );

export const useAddUrge = () =>
  useDataMutation(({ habitId, date }) =>
    api(`/habits/${habitId}/urges`, { method: 'POST', body: { date } }),
  );

export const useSetMood = () =>
  useDataMutation(({ date, value }) => api(`/moods/${date}`, { method: 'PUT', body: { value } }));

export const useStartTimer = () =>
  useDataMutation((body) => api('/timer/start', { method: 'POST', body }), { alsoTimer: true });
export const useStopTimer = () =>
  useDataMutation(() => api('/timer/stop', { method: 'POST' }), { alsoTimer: true });
export const useDiscardTimer = () =>
  useDataMutation(() => api('/timer', { method: 'DELETE' }), { alsoTimer: true });

export const useLoadDemo = () =>
  useDataMutation((today) => api('/demo', { method: 'POST', params: { today } }), { alsoTimer: true });
export const useImportData = () =>
  useDataMutation((body) => api('/import', { method: 'POST', body }), { alsoTimer: true });
export const useEraseData = () =>
  useDataMutation(() => api('/data', { method: 'DELETE' }), { alsoTimer: true });
