import { useState } from 'react';
import { LevelGameCard } from './LevelGameCard';

const deep = (v) => JSON.parse(JSON.stringify(v));

export function ChampionshipLevels({ config, onChange, launch, worldId, onPreview }) {
  const [champ, setChamp] = useState('default');
  const current = launch?.championship_number || 0;
  const started = launch && ['live', 'finished'].includes(launch.state);
  const n = champ === 'default' ? null : Number(champ);
  const locked = n !== null && current > 0 && (n < current || (n === current && started));
  const override = n ? config.championship_overrides?.[String(n)] || {} : {};
  const overrideRow = (level) => (override.levels || []).find((r) => r.level === level);
  const rowFor = (level) => ({ ...config.levels[level - 1], ...(overrideRow(level) || {}) });
  const champRow = { ...config.champion, ...(override.champion || {}) };

  const write = (level, patch) => {
    const next = deep(config);
    if (n === null) {
      if (level === 'champion') next.champion = { ...next.champion, ...patch };
      else next.levels[level - 1] = { ...next.levels[level - 1], ...patch };
    } else {
      next.championship_overrides = next.championship_overrides || {};
      const entry = next.championship_overrides[String(n)] || { levels: [] };
      if (level === 'champion') entry.champion = { ...champRow, ...patch };
      else entry.levels = [...(entry.levels || []).filter((r) => r.level !== level), { ...rowFor(level), ...patch, level }];
      next.championship_overrides[String(n)] = entry;
    }
    onChange(next);
  };
  const reset = (level) => {
    const next = deep(config);
    const entry = next.championship_overrides?.[String(n)];
    if (!entry) return;
    if (level === 'champion') delete entry.champion; else entry.levels = (entry.levels || []).filter((r) => r.level !== level);
    if (!entry.champion && !(entry.levels || []).length) delete next.championship_overrides[String(n)];
    onChange(next);
  };
  const cards = [...config.levels.map((l) => l.level), 'champion'];
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="pw-championship-levels">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
        <div><h3 className="text-lg font-black text-slate-900">Championship levels & games</h3>
          <p className="text-xs text-slate-500">Pick any game, variation and difficulty for every level. Default applies to every championship; choose a championship to give it its own games.</p></div>
        <label className="text-xs font-semibold text-slate-600">Championship
          <select value={champ} onChange={(e) => setChamp(e.target.value)} data-testid="pw-championship-select" className="mt-1 block h-10 rounded-md border border-slate-300 px-3 text-sm">
            <option value="default">Default (all championships)</option>
            {Array.from({ length: config.maximum_championships || 100 }, (_, i) => i + 1).map((c) => <option key={c} value={c}>Championship {c}{c === current ? ` (${launch.state})` : ''}{config.championship_overrides?.[String(c)] ? ' · custom' : ''}</option>)}
          </select></label>
      </div>
      {locked && <p className="mb-3 rounded-lg bg-slate-100 p-2 text-xs font-bold text-slate-600" data-testid="pw-championship-locked">This championship has started — its games are locked to keep it fair.</p>}
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {cards.map((level) => {
          const isChamp = level === 'champion';
          const row = isChamp ? champRow : rowFor(level);
          const overridden = n !== null && (isChamp ? Boolean(override.champion) : Boolean(overrideRow(level)));
          const title = isChamp ? 'Champion Level' : `Level ${level}`;
          return <LevelGameCard key={`${champ}-${level}`} title={title} testKey={isChamp ? 'champion' : level} row={row} worldId={worldId}
            disabled={locked} overridden={overridden} onChange={(patch) => write(level, patch)} onReset={() => reset(level)}
            onPreview={(r) => onPreview({ row: r, label: `${title}${n ? ` · Championship ${n}` : ''}` })} />;
        })}
      </div>
    </section>
  );
}
