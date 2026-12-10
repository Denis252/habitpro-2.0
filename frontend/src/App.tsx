import { useEffect, useMemo, useState } from 'react';
import { Check, Flame, Plus, Sparkles, Trophy, Target } from 'lucide-react';

type Habit = {
  id: number;
  title: string;
  emoji: string;
  reminder_time: string | null;
  completed_today: boolean;
};

type Dashboard = {
  first_name: string;
  xp: number;
  level: number;
  habits: Habit[];
  completed_count: number;
};

type TelegramWebApp = {
  initDataUnsafe?: { user?: { id: number; first_name?: string } };
  ready?: () => void;
  expand?: () => void;
};

declare global {
  interface Window {
    Telegram?: { WebApp?: TelegramWebApp };
  }
}

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
const DEV_AUTH = import.meta.env.VITE_DEV_AUTH === 'true';
const DEV_TELEGRAM_ID = Number(import.meta.env.VITE_DEV_TELEGRAM_ID || 0);

async function request<T>(path: string, telegramId: number, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}/api/v1${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-Telegram-Id': String(telegramId),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail || `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export default function App() {
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [telegramId, setTelegramId] = useState<number | null>(null);
  const [newTitle, setNewTitle] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busyHabitId, setBusyHabitId] = useState<number | null>(null);
  const [savingHabit, setSavingHabit] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const webApp = window.Telegram?.WebApp;
    webApp?.ready?.();
    webApp?.expand?.();

    async function bootstrap() {
      try {
        if (!DEV_AUTH) {
          throw new Error('Development API access is disabled. Telegram initData verification is required before public launch.');
        }
        const telegramUser = webApp?.initDataUnsafe?.user;
        const id = telegramUser?.id || DEV_TELEGRAM_ID;
        if (!id) throw new Error('Open the Mini App in Telegram or set VITE_DEV_TELEGRAM_ID for local development.');
        setTelegramId(id);
        await request('/auth/dev', id, {
          method: 'POST',
          body: new URLSearchParams({
            telegram_id: String(id),
            first_name: telegramUser?.first_name || 'Player',
          }),
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        });
        const data = await request<Dashboard>('/dashboard', id);
        setDashboard(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Could not connect to HabitPro API.');
      } finally {
        setLoading(false);
      }
    }
    void bootstrap();
  }, []);

  const habits = dashboard?.habits ?? [];
  const xp = dashboard?.xp ?? 0;
  const done = habits.filter(h => h.completed_today).length;
  const progress = habits.length ? Math.round(done / habits.length * 100) : 0;
  const level = Math.floor(xp / 100) + 1;
  const nextLevel = level * 100;
  const encouragement = useMemo(
    () => habits.length > 0 && done === habits.length
      ? 'You showed up for yourself today. Amazing!'
      : 'Small steps count. Keep going at your pace.',
    [done, habits.length],
  );

  async function completeHabit(id: number) {
    if (!telegramId || !dashboard || busyHabitId !== null) return;
    const habit = habits.find(item => item.id === id);
    if (!habit || habit.completed_today) return;
    setBusyHabitId(id);
    setError('');
    try {
      const result = await request<{ completed: boolean; xp_awarded: number; xp_total: number }>(
        `/habits/${id}/complete`, telegramId, { method: 'POST' },
      );
      setDashboard(current => current ? {
        ...current,
        xp: result.xp_total,
        level: Math.floor(result.xp_total / 100) + 1,
        completed_count: current.completed_count + (result.xp_awarded > 0 ? 1 : 0),
        habits: current.habits.map(item => item.id === id ? { ...item, completed_today: true } : item),
      } : current);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not complete this habit.');
    } finally {
      setBusyHabitId(null);
    }
  }

  async function addHabit() {
    const title = newTitle.trim();
    if (!title || !telegramId || !dashboard || habits.length >= 3 || savingHabit) return;
    setSavingHabit(true);
    setError('');
    try {
      const created = await request<Habit>('/habits', telegramId, {
        method: 'POST',
        body: JSON.stringify({ title, emoji: '✨' }),
      });
      setDashboard(current => current ? { ...current, habits: [...current.habits, created] } : current);
      setNewTitle('');
      setShowAdd(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add this habit.');
    } finally {
      setSavingHabit(false);
    }
  }

  if (loading) {
    return <main className="shell"><div className="eyebrow">HABITPRO</div><h1>Loading your progress…</h1><p className="muted">Connecting to your account.</p></main>;
  }

  if (error && !dashboard) {
    return <main className="shell"><div className="eyebrow">HABITPRO · CONNECTION</div><h1>Let's get you connected</h1><div className="encouragement">{error}</div><p className="muted">Check that the API is running and development access is enabled.</p></main>;
  }

  return <main className="shell">
    <header><div><div className="eyebrow">YOUR DAILY QUEST</div><h1>Good day, {dashboard?.first_name || 'Player'} <span>🌱</span></h1><p className="muted">One small win at a time.</p></div><div className="avatar">{(dashboard?.first_name || 'P').slice(0, 1).toUpperCase()}</div></header>
    <section className="level-card"><div className="level-top"><div><span className="eyebrow">CURRENT LEVEL</span><h2><Trophy size={19}/> Level {level}</h2></div><div className="xp-pill"><Sparkles size={15}/> {xp} XP</div></div><div className="progress-track"><div style={{width:`${Math.min(100, xp % 100)}%`}}/></div><div className="progress-meta"><span>{xp % 100} / 100 XP</span><span>{nextLevel - xp} XP to level up</span></div></section>
    <section className="stats"><div className="stat"><Flame/><strong>—</strong><span>day streak</span></div><div className="stat"><Target/><strong>{done}/{habits.length}</strong><span>today's wins</span></div><div className="stat"><Trophy/><strong>{level}</strong><span>your level</span></div></section>
    <section className="section-head"><div><div className="eyebrow">MAKE IT HAPPEN</div><h2>Today's habits</h2></div><span className="count">{progress}% done</span></section>
    {habits.length === 0 && <p className="muted">Start small. Choose one habit you want to build.</p>}
    <div className="habit-list">{habits.map(h => <button className={`habit ${h.completed_today ? 'completed' : ''}`} key={h.id} onClick={() => void completeHabit(h.id)} disabled={h.completed_today || busyHabitId !== null}><span className="habit-emoji">{h.emoji}</span><span className="habit-title">{h.title}<small>{h.completed_today ? 'Completed · nice work!' : busyHabitId === h.id ? 'Saving…' : '+10 XP when complete'}</small></span><span className="check">{h.completed_today && <Check size={18}/>}</span></button>)}</div>
    {habits.length < 3 && <button className="add-button" onClick={() => setShowAdd(v => !v)}><Plus size={17}/> Add a habit</button>}
    {showAdd && <div className="add-form"><input value={newTitle} onChange={e => setNewTitle(e.target.value)} placeholder="e.g. Stretch for 5 minutes" maxLength={120}/><button onClick={() => void addHabit()} disabled={!newTitle.trim() || savingHabit}>{savingHabit ? 'Saving…' : 'Add'}</button></div>}
    {error && <div className="encouragement" role="alert">{error}</div>}
    <div className="encouragement"><Sparkles size={18}/><span>{encouragement}</span></div>
    <footer>HabitPro · Progress, not perfection.</footer>
  </main>;
}
