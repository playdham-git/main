const FIELDS = [
  ['starting_champion_prize', 'Champion prize ₹ (Championship 1)'],
  ['champion_prize_increment', 'Prize increase ₹ per championship'],
  ['champion_winner_count', 'Champion winners'],
  ['normal_level_duration_hours', 'Hours between level unlocks'],
  ['champion_level_duration_hours', 'Champion Level open (hours)'],
  ['maximum_championships', 'Championships in season'],
  ['prize_funding_balance', 'Prize funding balance ₹'],
];

export function WorldRulesForm({ config, onChange, disabled }) {
  const setNumber = (key, value) => {
    const next = { ...config, [key]: Number(value) };
    if (key === 'champion_winner_count') {
      const n = Math.max(1, Number(value) || 1);
      next.champion_rank_prizes = Array.from({ length: n }, (_, i) => config.champion_rank_prizes?.[i] ?? 1 / n);
    }
    onChange(next);
  };
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="pw-rules-form">
      <h3 className="mb-3 text-lg font-black text-slate-900">World rules</h3>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {FIELDS.map(([key, label]) => <label key={key} className="text-xs font-semibold text-slate-600">{label}
          <input type="number" min="0" disabled={disabled} value={config[key] ?? 0} onChange={(e) => setNumber(key, e.target.value)} data-testid={`pw-rule-${key}`}
            className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3 text-sm" /></label>)}
        <label className="text-xs font-semibold text-slate-600 sm:col-span-2">Champion prize split (% per rank, comma separated)
          <input disabled={disabled} key={(config.champion_rank_prizes || []).join()} defaultValue={(config.champion_rank_prizes || []).map((v) => Math.round(v * 1000) / 10).join(', ')}
            onBlur={(e) => onChange({ ...config, champion_rank_prizes: e.target.value.split(',').map((v) => Number(v.trim())).filter((v) => !Number.isNaN(v)) })}
            data-testid="pw-rule-champion-split" className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3 text-sm" /></label>
        <label className="flex items-center gap-2 text-sm font-semibold text-slate-700"><input type="checkbox" disabled={disabled} checked={Boolean(config.auto_approve_next)}
          onChange={(e) => onChange({ ...config, auto_approve_next: e.target.checked })} data-testid="pw-rule-auto-next" /> Start next championship automatically</label>
      </div>
      <p className="mt-2 text-[11px] text-slate-500">{config.normal_level_count} normal levels + Champion Level. Funding must cover the champion prize plus level prizes before an official championship starts.</p>
    </section>
  );
}
