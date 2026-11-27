import { useCallback, useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { prizeWorldsAPI } from '../../../lib/api';
import { useToast } from '../../../hooks/use-toast';
import { LaunchPanel } from './LaunchPanel';
import { WorldRulesForm } from './WorldRulesForm';
import { ChampionshipLevels } from './ChampionshipLevels';
import { WorldAnalytics } from './WorldAnalytics';
import { GamePreviewModal } from './GamePreviewModal';

// Full GC settings for Mega / Ultra / Legends: launch, rules, per-championship level games and analytics.
export function PrizeWorldGCPanel({ worldId }) {
  const { toast } = useToast();
  const [world, setWorld] = useState(null);
  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(null);
  const notify = (title, bad) => toast({ title: String(title), variant: bad ? 'destructive' : undefined });
  const load = useCallback(() => prizeWorldsAPI.adminSettings().then((r) => {
    const w = (r.worlds || []).find((x) => x.world_id === worldId);
    setWorld(w);
    setDraft(w ? JSON.parse(JSON.stringify(w)) : null);
  }), [worldId]);
  useEffect(() => { setWorld(null); load().catch(() => notify('Could not load world settings', true)); }, [load]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!world || !draft) return <p className="text-sm text-slate-500" data-testid="pw-panel-loading">Loading…</p>;
  const dirty = JSON.stringify(draft) !== JSON.stringify(world);
  const save = async () => {
    setBusy(true);
    try {
      const { launch, ...payload } = draft;
      await prizeWorldsAPI.saveSettings(worldId, payload);
      notify(`${world.name} settings saved`);
      await load();
    } catch (e) { notify(e?.response?.data?.detail || e.message, true); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-4" data-testid={`pw-panel-${worldId}`}>
      <GamePreviewModal preview={preview} onClose={() => setPreview(null)} />
      <div className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/95 p-3 backdrop-blur">
        <p className="text-sm font-bold text-emerald-900">{world.name} · {world.normal_level_count} levels + Champion {dirty && <span className="ml-2 rounded bg-amber-200 px-2 py-0.5 text-xs text-amber-900" data-testid="pw-unsaved">unsaved changes</span>}</p>
        <div className="flex gap-2">
          {dirty && <button type="button" onClick={() => setDraft(JSON.parse(JSON.stringify(world)))} className="rounded-xl border bg-white px-3 py-2 text-sm font-bold" data-testid="pw-discard">Discard</button>}
          <button type="button" disabled={busy || !dirty} onClick={save} className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-black text-white disabled:opacity-50" data-testid="pw-save"><Save className="mr-1 inline h-4 w-4" />Save settings</button>
        </div>
      </div>
      <LaunchPanel key={`${worldId}-${world.launch?.state}-${world.launch?.start_at}`} world={world} onChanged={load} notify={notify} />
      <WorldRulesForm config={draft} onChange={setDraft} disabled={busy} />
      <ChampionshipLevels config={draft} onChange={setDraft} launch={world.launch} worldId={worldId} onPreview={setPreview} />
      <WorldAnalytics worldId={worldId} name={world.name} />
    </div>
  );
}
