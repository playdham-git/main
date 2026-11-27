import { GAME_CATALOG } from '../../../lib/gameCatalog';
import { DIFFICULTY_LEVELS } from '../../../lib/difficulty';
import { GamePicker } from '../GamePicker';
import { ProGameFields, useProCatalog } from './ProGameFields';

const gameNames = Object.fromEntries(GAME_CATALOG.map((g) => [g.id, g.label]));
const allGameIds = GAME_CATALOG.map((g) => g.id);
const fieldClass = 'h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm disabled:bg-slate-100';
const labelClass = 'mb-1 block text-[11px] font-semibold text-slate-600';

export function LevelGameCard({ title, testKey, row, onChange, onReset, overridden, disabled, worldId, onPreview }) {
  const catalog = useProCatalog();
  const cfg = row.game_config || {};
  const isPro = Boolean(catalog?.games.some((g) => g.id === row.game_id));
  const setCfg = (patch) => onChange({ game_config: { ...cfg, ...patch } });
  const prizes = (row.rank_prizes || []).join(', ');
  return (
    <article className={`space-y-2 rounded-xl border p-3 ${disabled ? 'border-slate-200 bg-slate-50' : overridden ? 'border-amber-300 bg-amber-50/40' : 'border-slate-200 bg-white'}`} data-testid={`pw-level-card-${testKey}`}>
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-black text-slate-900">{title}</h4>
        {overridden && <button type="button" className="text-[11px] font-bold text-amber-700" onClick={onReset} disabled={disabled} data-testid={`pw-level-reset-${testKey}`}>Use default</button>}
      </div>
      <label className="block"><span className={labelClass}>Game</span>
        <GamePicker className={fieldClass} disabled={disabled} value={row.game_id || ''} options={allGameIds} labels={gameNames}
          onChange={(v) => onChange({ game_id: v, game_config: {} })} testid={`pw-game-${testKey}`} /></label>
      {isPro ? <ProGameFields gameId={row.game_id} config={cfg} disabled={disabled} worldId={worldId} testPrefix={`pw-${testKey}`} onChange={(next) => onChange({ game_config: next })} />
        : <label className="block"><span className={labelClass}>Difficulty</span>
          <select className={fieldClass} disabled={disabled} value={cfg.difficulty ?? 3} onChange={(e) => setCfg({ difficulty: Number(e.target.value) })} data-testid={`pw-difficulty-${testKey}`}>
            {DIFFICULTY_LEVELS.map((d) => <option key={d.level} value={d.level}>Level {d.level} · {d.name}</option>)}
          </select></label>}
      {testKey !== 'champion' && <div className="grid grid-cols-2 gap-2">
        <label><span className={labelClass}>Winners</span><input type="number" min="0" max="100" disabled={disabled} className={fieldClass} value={row.winner_count ?? 0}
          onChange={(e) => onChange({ winner_count: Number(e.target.value), rank_prizes: [] })} data-testid={`pw-winners-${testKey}`} /></label>
        <label><span className={labelClass}>Prizes ₹ (1st, 2nd…)</span><input disabled={disabled || !row.winner_count} className={fieldClass} defaultValue={prizes} key={prizes}
          onBlur={(e) => onChange({ rank_prizes: e.target.value.split(',').map((v) => v.trim()).filter(Boolean).map(Number) })} data-testid={`pw-prizes-${testKey}`} /></label>
      </div>}
      {row.game_id && <button type="button" onClick={() => onPreview(row)} className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-bold text-white transition-transform hover:-translate-y-0.5" data-testid={`pw-preview-${testKey}`}>Live preview</button>}
    </article>
  );
}
