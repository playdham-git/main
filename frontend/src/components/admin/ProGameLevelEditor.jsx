import { useEffect, useState } from 'react';
import { api } from '../../lib/api';
import { GAME_CATALOG } from '../../lib/gameCatalog';
import { ProGame } from '../games/pro/ProGames';

const TEMPLATE_KEY = 'pd_pro_game_templates';
const loadTemplates = () => { try { return JSON.parse(localStorage.getItem(TEMPLATE_KEY)) || {}; } catch { return {}; } };

function Field({ field, value, onChange }) {
  const id = `pro-field-${field.key}`;
  if (field.type === 'bool') return <label className="flex items-center gap-2 text-sm"><input type="checkbox" data-testid={id} checked={Boolean(value)} onChange={(e) => onChange(e.target.checked)} />{field.label}</label>;
  if (field.type === 'select') return <label className="text-xs font-bold text-slate-600">{field.label}<select data-testid={id} value={value ?? ''} onChange={(e) => onChange(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm"><option value="">(preset)</option>{field.options.map((o) => <option key={o} value={o}>{o}</option>)}</select></label>;
  return <label className="text-xs font-bold text-slate-600">{field.label}<input data-testid={id} type="number" min={field.range?.[0]} max={field.range?.[1]} value={value ?? ''} onChange={(e) => onChange(e.target.value === '' ? '' : Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm" /></label>;
}

// Visual editor for one level's game, variation and difficulty; writes into the world JSON.
export function ProGameLevelEditor({ worldId, config, onApply }) {
  const [catalog, setCatalog] = useState(null);
  const [levelKey, setLevelKey] = useState('1');
  const [gameId, setGameId] = useState('pro_number_sequence');
  const [values, setValues] = useState({});
  const [preview, setPreview] = useState(0);
  const [templates, setTemplates] = useState(loadTemplates);
  const [copyTo, setCopyTo] = useState('');
  useEffect(() => { api.get('/pro-games/catalog').then((r) => setCatalog(r.data)).catch(() => {}); }, []);
  const row = levelKey === 'champion' ? config?.champion : config?.levels?.find((l) => String(l.level) === levelKey);
  useEffect(() => { if (row) { setGameId(row.game_id); setValues(row.game_config || {}); } }, [levelKey, config?.world_id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!catalog || !config) return null;
  const game = catalog.games.find((g) => g.id === gameId);
  const recommended = catalog.world_recommended[worldId] || [];
  const set = (k, v) => setValues((old) => ({ ...old, [k]: v }));
  const clean = Object.fromEntries(Object.entries(values).filter(([, v]) => v !== '' && v !== undefined));
  const writeLevel = (key, gid, cfg) => {
    const next = JSON.parse(JSON.stringify(config));
    if (key === 'champion') next.champion = { ...next.champion, game_id: gid, game_config: cfg };
    else next.levels = next.levels.map((l) => (String(l.level) === key ? { ...l, game_id: gid, game_config: cfg } : l));
    return next;
  };
  const saveTemplate = () => {
    const name = window.prompt('Template name');
    if (!name) return;
    const next = { ...templates, [name]: { game_id: gameId, game_config: clean } };
    localStorage.setItem(TEMPLATE_KEY, JSON.stringify(next));
    setTemplates(next);
  };
  return (
    <section className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-3" data-testid="pro-level-editor">
      <h3 className="font-black text-slate-900">Level game editor</h3>
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="text-xs font-bold text-slate-600">Level<select data-testid="pro-editor-level" value={levelKey} onChange={(e) => setLevelKey(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm">
          {config.levels.map((l) => <option key={l.level} value={String(l.level)}>Level {l.level}</option>)}<option value="champion">Champion Level</option></select></label>
        <label className="text-xs font-bold text-slate-600 sm:col-span-2">Game<select data-testid="pro-editor-game" value={gameId} onChange={(e) => { setGameId(e.target.value); setValues({}); }} className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm">
          <optgroup label="Pro skill games (server-checked)">{catalog.games.map((g) => <option key={g.id} value={g.id}>{g.label}</option>)}</optgroup>
          <optgroup label="Other games">{GAME_CATALOG.filter((g) => !g.id.startsWith('pro_')).map((g) => <option key={g.id} value={g.id}>{g.label}</option>)}</optgroup></select></label>
      </div>
      {game && <>
        <div className="flex flex-wrap gap-2" data-testid="pro-editor-difficulty">
          {catalog.difficulties.map((d) => <button key={d} type="button" data-testid={`pro-difficulty-${d}`} onClick={() => set('difficulty', values.difficulty === d ? '' : d)}
            className={`rounded-full px-3 py-1 text-xs font-black capitalize ${values.difficulty === d ? 'bg-emerald-600 text-white' : 'bg-white text-slate-700 border border-slate-200'}`}>{d}{recommended.includes(d) ? ' ★' : ''}</button>)}
          <span className="text-[11px] text-slate-500 self-center">★ recommended for this world. Fields below override the preset.</span>
        </div>
        <div className="grid gap-3 sm:grid-cols-3">{[...game.fields, ...catalog.common_fields].map((f) => <Field key={f.key} field={f} value={values[f.key]} onChange={(v) => set(f.key, v)} />)}</div>
      </>}
      <div className="flex flex-wrap gap-2">
        <button type="button" data-testid="pro-editor-apply" onClick={() => onApply(writeLevel(levelKey, gameId, clean))} className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-bold text-white">Apply to {levelKey === 'champion' ? 'Champion Level' : `Level ${levelKey}`}</button>
        {game && <button type="button" data-testid="pro-editor-preview" onClick={() => setPreview((n) => n + 1)} className="rounded-xl bg-amber-500 px-4 py-2 text-sm font-bold text-white">Live preview</button>}
        <button type="button" data-testid="pro-editor-save-template" onClick={saveTemplate} className="rounded-xl bg-white px-4 py-2 text-sm font-bold text-slate-700 border">Save as template</button>
        {Object.keys(templates).length > 0 && <select data-testid="pro-editor-template" defaultValue="" onChange={(e) => { const t = templates[e.target.value]; if (t) { setGameId(t.game_id); setValues(t.game_config); } }} className="rounded-xl border px-2 text-sm"><option value="">Use template…</option>{Object.keys(templates).map((n) => <option key={n}>{n}</option>)}</select>}
        <select data-testid="pro-editor-copy-to" value={copyTo} onChange={(e) => setCopyTo(e.target.value)} className="rounded-xl border px-2 text-sm"><option value="">Duplicate to…</option>{config.levels.map((l) => <option key={l.level} value={String(l.level)}>Level {l.level}</option>)}<option value="champion">Champion</option></select>
        {copyTo && <button type="button" data-testid="pro-editor-copy" onClick={() => { onApply(writeLevel(copyTo, gameId, clean)); setCopyTo(''); }} className="rounded-xl bg-white px-3 py-2 text-sm font-bold border">Copy</button>}
      </div>
      {preview > 0 && game && <div className="rounded-xl bg-white p-3 border" data-testid="pro-editor-preview-panel"><p className="mb-2 text-xs font-bold text-slate-500">Practice preview — a fresh puzzle with these settings (not an official layout)</p>
        <ProGame key={`${preview}-${gameId}`} gameId={gameId} config={clean} onComplete={() => {}} /></div>}
    </section>
  );
}
