import { useCallback, useEffect, useState } from 'react';
import { prizeWorldsAPI } from '../../lib/api';
import { useToast } from '../../hooks/use-toast';
import { ProGameLevelEditor } from '../../components/admin/ProGameLevelEditor';

export default function PrizeWorldAdmin() {
  const { toast } = useToast();
  const [worlds, setWorlds] = useState([]);
  const [selected, setSelected] = useState('');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const world = worlds.find(item => item.world_id === selected);

  const load = useCallback(() => prizeWorldsAPI.adminSettings().then(result => {
    setWorlds(result.worlds || []);
    setSelected(current => current || result.worlds?.[0]?.world_id || '');
  }), []);
  useEffect(() => { load().catch(() => toast({ title: 'Could not load Prize World settings', variant: 'destructive' })); }, [load, toast]);
  useEffect(() => { if (world) setText(JSON.stringify(world, null, 2)); }, [world]);

  const save = async () => {
    setBusy(true);
    try {
      const updated = await prizeWorldsAPI.saveSettings(selected, JSON.parse(text));
      setWorlds(rows => rows.map(row => row.world_id === selected ? updated : row));
      toast({ title: `${updated.name} settings saved` });
    } catch (error) {
      toast({ title: 'Settings not saved', description: error?.response?.data?.detail || error.message, variant: 'destructive' });
    } finally { setBusy(false); }
  };

  const launch = async () => {
    if (!window.confirm(`Launch ${world?.name} and create Championship 1? Entry remains free.`)) return;
    setBusy(true);
    try {
      const config = JSON.parse(text);
      const saved = await prizeWorldsAPI.saveSettings(selected, {
        ...config,
        enabled: false,
      });
      setWorlds(rows => rows.map(row => row.world_id === selected ? saved : row));
      await prizeWorldsAPI.launch(selected, {
        start_at: new Date().toISOString(),
        preview_mode: true,
      });
      toast({ title: `${world.name} launched` });
      await load();
    } catch (error) {
      toast({ title: 'Launch failed', description: error?.response?.data?.detail || error.message, variant: 'destructive' });
    } finally { setBusy(false); }
  };

  const launchAll = async () => {
    if (!window.confirm('Launch all four worlds in preview mode? Scores and prizes are isolated and can be reset later.')) return;
    setBusy(true);
    try {
      await prizeWorldsAPI.launchAll({ start_at: new Date().toISOString(), preview_mode: true });
      toast({ title: 'All Prize Worlds launched for preview' });
      await load();
    } catch (error) {
      toast({ title: 'Launch all failed', description: error?.response?.data?.detail || error.message, variant: 'destructive' });
    } finally { setBusy(false); }
  };

  const reset = async () => {
    if (!world || !window.confirm(`Reset ${world.name}? This permanently removes that world's preview championships, scores, participation, sessions and results.`)) return;
    setBusy(true);
    try {
      await prizeWorldsAPI.reset(selected, world.name);
      toast({ title: `${world.name} reset` });
      await load();
    } catch (error) {
      toast({ title: 'Reset failed', description: error?.response?.data?.detail || error.message, variant: 'destructive' });
    } finally { setBusy(false); }
  };

  return <div className="mx-auto max-w-6xl space-y-5" data-testid="prize-world-admin">
    <div><h1 className="text-2xl font-black text-slate-900">Prize World GC Settings</h1><p className="mt-1 text-sm text-slate-500">Independent settings and immutable championship snapshots. All competitions remain free to enter.</p></div>
    <div className="flex justify-end"><button type="button" disabled={busy || !worlds.length} onClick={launchAll} className="rounded-xl bg-emerald-600 px-5 py-2.5 font-black text-white disabled:opacity-50">Launch all four worlds for preview</button></div>
    <div className="flex flex-wrap gap-2">{worlds.map(item => <button key={item.world_id} type="button" onClick={() => setSelected(item.world_id)} className={`rounded-full px-4 py-2 text-sm font-black ${selected === item.world_id ? 'bg-emerald-600 text-white' : 'bg-white text-slate-700'}`}>{item.name} · {item.enabled ? 'Live' : 'Coming Soon'}</button>)}</div>
    {world && <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="text-lg font-black">{world.name}</h2><p className="text-xs text-slate-500">Edit level prizes, winner counts, rank distributions, games, variations, difficulty, timings, funding and monthly leaderboards below.</p></div>
        <div className="flex gap-2"><button type="button" disabled={busy} onClick={save} className="rounded-xl bg-emerald-600 px-4 py-2 font-bold text-white disabled:opacity-50">Save settings</button><button type="button" disabled={busy || world.enabled} onClick={launch} className="rounded-xl bg-amber-500 px-4 py-2 font-bold text-white disabled:opacity-50">Launch preview</button><button type="button" disabled={busy} onClick={reset} className="rounded-xl bg-rose-600 px-4 py-2 font-bold text-white disabled:opacity-50">Reset this world</button></div>
      </div>
      <ProGameLevelEditor worldId={selected} config={(() => { try { return JSON.parse(text); } catch { return world; } })()} onApply={(next) => { setText(JSON.stringify(next, null, 2)); toast({ title: 'Level updated — press Save settings to keep it' }); }} />
      <label className="mb-2 mt-4 block text-xs font-black uppercase tracking-wide text-slate-500">World configuration JSON</label>
      <textarea value={text} onChange={event => setText(event.target.value)} spellCheck={false} className="h-[650px] w-full rounded-xl border border-slate-300 bg-slate-950 p-4 font-mono text-xs text-emerald-100" />
      <div className="mt-3 rounded-lg bg-amber-50 p-3 text-xs text-amber-900"><b>Preview:</b> launch-all and preview launches bypass funding only for evaluation; reset removes that world’s preview records. Set <code>auto_approve_next</code> and a funded balance for normal championship automation.</div>
    </section>}
  </div>;
}
