import { useEffect, useState } from 'react';
import { api } from '../../../lib/api';

let cached = null;
export function useProCatalog() {
  const [catalog, setCatalog] = useState(cached);
  useEffect(() => {
    if (!cached) api.get('/pro-games/catalog').then((r) => { cached = r.data; setCatalog(r.data); }).catch(() => {});
  }, []);
  return catalog;
}

const inputClass = 'mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm disabled:bg-slate-100';

function Field({ field, value, onChange, disabled, testid }) {
  if (field.type === 'bool') return <label className="flex items-center gap-2 text-xs font-semibold text-slate-600"><input type="checkbox" disabled={disabled} data-testid={testid} checked={Boolean(value)} onChange={(e) => onChange(e.target.checked)} />{field.label}</label>;
  if (field.type === 'select') return <label className="text-xs font-semibold text-slate-600">{field.label}<select disabled={disabled} data-testid={testid} value={value ?? ''} onChange={(e) => onChange(field.options.find((o) => String(o) === e.target.value) ?? '')} className={inputClass}><option value="">(difficulty preset)</option>{field.options.map((o) => <option key={o} value={o}>{String(o).replace(/_/g, ' ')}</option>)}</select></label>;
  return <label className="text-xs font-semibold text-slate-600">{field.label}<input disabled={disabled} data-testid={testid} type="number" min={field.range?.[0]} max={field.range?.[1]} value={value ?? ''} placeholder={field.range ? `${field.range[0]}–${field.range[1]}` : ''} onChange={(e) => onChange(e.target.value === '' ? '' : Number(e.target.value))} className={inputClass} /></label>;
}

// Difficulty preset + every variation field for one Pro game; blank fields fall back to the preset.
export function ProGameFields({ gameId, config, onChange, disabled, testPrefix, worldId }) {
  const catalog = useProCatalog();
  const [open, setOpen] = useState(false);
  if (!catalog) return <p className="text-xs text-slate-400">Loading game options…</p>;
  const game = catalog.games.find((g) => g.id === gameId);
  if (!game) return null;
  const recommended = catalog.world_recommended?.[worldId] || [];
  const set = (key, value) => {
    const next = { ...config, [key]: value };
    if (value === '' || value === undefined) delete next[key];
    onChange(next);
  };
  return (
    <div className="space-y-2" data-testid={`${testPrefix}-pro-fields`}>
      <div className="flex flex-wrap gap-1.5">
        {catalog.difficulties.map((d) => <button key={d} type="button" disabled={disabled} data-testid={`${testPrefix}-difficulty-${d}`}
          onClick={() => set('difficulty', config.difficulty === d ? '' : d)}
          className={`rounded-full px-2.5 py-1 text-[11px] font-black capitalize transition-colors ${config.difficulty === d ? 'bg-emerald-600 text-white' : 'border border-slate-200 bg-white text-slate-700 hover:bg-emerald-50'}`}>
          {d}{recommended.includes(d) ? ' ★' : ''}</button>)}
      </div>
      <button type="button" onClick={() => setOpen((o) => !o)} className="text-xs font-bold text-emerald-700" data-testid={`${testPrefix}-variations-toggle`}>
        {open ? 'Hide' : 'Show'} variation settings ({game.fields.length + catalog.common_fields.length})
      </button>
      {open && <div className="grid gap-2 sm:grid-cols-2">
        {[...game.fields, ...catalog.common_fields].map((f) => <Field key={f.key} field={f} value={config[f.key]} disabled={disabled}
          testid={`${testPrefix}-field-${f.key}`} onChange={(v) => set(f.key, v)} />)}
      </div>}
    </div>
  );
}
