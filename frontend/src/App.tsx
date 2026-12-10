import { useMemo, useState } from 'react';
import { Check, Flame, Plus, Sparkles, Trophy, Target } from 'lucide-react';

type Habit = { id: number; title: string; emoji: string; done: boolean };
const initial: Habit[] = [
  { id: 1, title: 'Drink a glass of water', emoji: '💧', done: true },
  { id: 2, title: 'Read for 10 minutes', emoji: '📚', done: false },
  { id: 3, title: 'Take a short walk', emoji: '🚶', done: false },
];

export default function App() {
  const [habits, setHabits] = useState(initial);
  const [newTitle, setNewTitle] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [xp, setXp] = useState(120);
  const done = habits.filter(h => h.done).length;
  const progress = habits.length ? Math.round(done / habits.length * 100) : 0;
  const level = Math.floor(xp / 100) + 1;
  const nextLevel = level * 100;
  const encouragement = useMemo(() => done === habits.length ? 'You showed up for yourself today. Amazing!' : 'Small steps count. Keep going at your pace.', [done, habits.length]);

  function toggle(id: number) {
    setHabits(old => old.map(h => {
      if (h.id !== id) return h;
      if (!h.done) setXp(v => v + 10);
      return { ...h, done: !h.done };
    }));
  }
  function addHabit() {
    const title = newTitle.trim();
    if (!title || habits.length >= 3) return;
    setHabits(old => [...old, { id: Date.now(), title, emoji: '✨', done: false }]);
    setNewTitle(''); setShowAdd(false);
  }

  return <main className="shell">
    <header><div><div className="eyebrow">YOUR DAILY QUEST</div><h1>Good day, Player <span>🌱</span></h1><p className="muted">One small win at a time.</p></div><div className="avatar">P</div></header>
    <section className="level-card"><div className="level-top"><div><span className="eyebrow">CURRENT LEVEL</span><h2><Trophy size={19}/> Level {level}</h2></div><div className="xp-pill"><Sparkles size={15}/> {xp} XP</div></div><div className="progress-track"><div style={{width:`${Math.min(100, xp % 100)}%`}}/></div><div className="progress-meta"><span>{xp % 100} / 100 XP</span><span>{nextLevel - xp} XP to level up</span></div></section>
    <section className="stats"><div className="stat"><Flame/><strong>0</strong><span>day streak</span></div><div className="stat"><Target/><strong>{done}/{habits.length}</strong><span>today's wins</span></div><div className="stat"><Trophy/><strong>{level}</strong><span>your level</span></div></section>
    <section className="section-head"><div><div className="eyebrow">MAKE IT HAPPEN</div><h2>Today's habits</h2></div><span className="count">{progress}% done</span></section>
    <div className="habit-list">{habits.map(h => <button className={`habit ${h.done ? 'completed' : ''}`} key={h.id} onClick={() => toggle(h.id)}><span className="habit-emoji">{h.emoji}</span><span className="habit-title">{h.title}<small>{h.done ? 'Completed · nice work!' : '+10 XP when complete'}</small></span><span className="check">{h.done && <Check size={18}/>}</span></button>)}</div>
    {habits.length < 3 && <button className="add-button" onClick={() => setShowAdd(v => !v)}><Plus size={17}/> Add a habit</button>}
    {showAdd && <div className="add-form"><input value={newTitle} onChange={e => setNewTitle(e.target.value)} placeholder="e.g. Stretch for 5 minutes" maxLength={120}/><button onClick={addHabit} disabled={!newTitle.trim()}>Add</button></div>}
    <div className="encouragement"><Sparkles size={18}/><span>{encouragement}</span></div>
    <footer>HabitPro · Progress, not perfection.</footer>
  </main>;
}
