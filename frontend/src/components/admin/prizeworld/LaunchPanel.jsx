import { useState } from 'react';
import { CalendarClock, Rocket } from 'lucide-react';
import { prizeWorldsAPI } from '../../../lib/api';

export const istTime = (v) => (v ? new Date(v).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' }) : '—');
const toLocalInput = (iso) => new Date(iso).toLocaleString('sv-SE', { timeZone: 'Asia/Kolkata' }).replace(' ', 'T').slice(0, 16);
const tomorrowMidnight = () => { const d = new Date(Date.now() + 5.5 * 3600e3 + 864e5); return `${d.toISOString().slice(0, 10)}T00:00`; };
const STATE = { not_launched: ['Not launched', 'bg-slate-100 text-slate-700'], preview: ['Preview only', 'bg-sky-100 text-sky-800'],
  scheduled: ['Scheduled — levels locked', 'bg-amber-100 text-amber-800'], live: ['Live', 'bg-emerald-100 text-emerald-800'], finished: ['Finished', 'bg-slate-200 text-slate-700'] };

export function LaunchPanel({ world, onChanged, notify }) {
  const launch = world.launch || { state: 'not_launched' };
  const official = ['scheduled', 'live', 'finished'].includes(launch.state);
  const [when, setWhen] = useState(launch.state === 'scheduled' ? toLocalInput(launch.start_at) : tomorrowMidnight());
  const [busy, setBusy] = useState(false);
  const startAt = `${when}:00+05:30`;
  const run = async (fn, ok) => {
    setBusy(true);
    try { await fn(); notify(ok); await onChanged(); } catch (e) { notify(e?.response?.data?.detail || e.message, true); } finally { setBusy(false); }
  };
  const doLaunch = (now) => {
    const at = now ? new Date().toISOString() : startAt;
    if (!window.confirm(`${now ? 'Launch' : 'Schedule'} ${world.name} ${now ? 'right now' : `for ${istTime(at)} IST`}? Preview championships will be archived.`)) return;
    run(() => prizeWorldsAPI.launch(world.world_id, { start_at: at, preview_mode: false }), `${world.name} ${now ? 'launched' : 'scheduled'}`);
  };
  const [label, pill] = STATE[launch.state] || STATE.not_launched;
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="pw-launch-panel">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex items-center gap-2 text-lg font-black text-slate-900"><Rocket className="h-5 w-5 text-emerald-600" /> Launch & schedule</h3>
        <span className={`rounded-full px-3 py-1 text-xs font-black ${pill}`} data-testid="pw-launch-state">{label}{launch.championship_number ? ` · Championship ${launch.championship_number}` : ''}</span>
      </div>
      <p className="mb-3 text-xs text-slate-500">Like Mini World: Level 1 opens at the start time, every next level unlocks at 00:00 IST the following day, and the Champion Level opens after the last level. Before the start, players can see the world but every level is locked with a countdown. Each new championship starts automatically.</p>
      <div className="flex flex-wrap items-end gap-3">
        <label className="text-xs font-semibold text-slate-600">Start date & time (IST)
          <input type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} disabled={busy || launch.state === 'live'} data-testid="pw-launch-datetime" className="mt-1 block h-10 rounded-md border border-slate-300 px-3 text-sm" /></label>
        {!official && <>
          <button type="button" disabled={busy} onClick={() => doLaunch(false)} className="h-10 rounded-xl bg-amber-500 px-4 text-sm font-black text-white disabled:opacity-50" data-testid="pw-schedule-btn"><CalendarClock className="mr-1 inline h-4 w-4" />Schedule launch</button>
          <button type="button" disabled={busy} onClick={() => doLaunch(true)} className="h-10 rounded-xl bg-emerald-600 px-4 text-sm font-black text-white disabled:opacity-50" data-testid="pw-launch-now-btn">Launch now</button>
        </>}
        {launch.state === 'scheduled' && <button type="button" disabled={busy} onClick={() => run(() => prizeWorldsAPI.reschedule(world.world_id, { start_at: startAt }), 'Start date updated')} className="h-10 rounded-xl bg-slate-900 px-4 text-sm font-black text-white disabled:opacity-50" data-testid="pw-reschedule-btn">Save new start</button>}
      </div>
      {launch.start_at && <div className="mt-4 grid gap-2 sm:grid-cols-3 text-xs" data-testid="pw-launch-timeline">
        <div className="rounded-lg bg-slate-50 p-2"><b>Starts</b><br />{istTime(launch.start_at)}</div>
        <div className="rounded-lg bg-slate-50 p-2"><b>Champion opens</b><br />{istTime(launch.champion_opens_at)}</div>
        <div className="rounded-lg bg-slate-50 p-2"><b>Championship ends</b><br />{istTime(launch.champion_closes_at)}</div>
      </div>}
      {launch.levels && <details className="mt-2 text-xs"><summary className="cursor-pointer font-bold text-emerald-700">Level unlock times</summary>
        <div className="mt-2 grid gap-1 sm:grid-cols-3 md:grid-cols-5">{launch.levels.map((l) => <span key={l.level} className="rounded bg-slate-50 px-2 py-1">L{l.level}: {istTime(l.opens_at)}</span>)}</div></details>}
    </section>
  );
}
