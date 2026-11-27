import { useCallback, useEffect, useState } from 'react';
import { BarChart3, Download } from 'lucide-react';
import { prizeWorldsAPI } from '../../../lib/api';
import { istTime } from './LaunchPanel';

const secs = (ms) => (ms == null ? '—' : `${(ms / 1000).toFixed(2)}s`);
const levelName = (k) => (k === 'champion' ? 'Champion' : `Level ${String(k).slice(1)}`);

function downloadCsv(name, rows) {
  const csv = rows.map((r) => r.map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',')).join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = name;
  a.click();
}

function Table({ head, rows, testid }) {
  return <div className="max-h-96 overflow-auto rounded-xl border border-slate-100" data-testid={testid}>
    <table className="w-full text-xs"><thead className="sticky top-0 bg-slate-50 text-[10px] uppercase text-slate-500"><tr>{head.map((h) => <th key={h} className="px-3 py-2 text-left">{h}</th>)}</tr></thead>
      <tbody>{rows.length ? rows.map((r, i) => <tr key={i} className="border-t border-slate-100">{r.map((c, j) => <td key={j} className="px-3 py-1.5">{c}</td>)}</tr>)
        : <tr><td colSpan={head.length} className="px-3 py-6 text-center text-slate-400">No attempts yet</td></tr>}</tbody></table></div>;
}

export function WorldAnalytics({ worldId, name }) {
  const [data, setData] = useState(null);
  const [champ, setChamp] = useState('');
  const load = useCallback(() => prizeWorldsAPI.analytics(worldId, champ ? { championship_number: champ } : {}).then(setData).catch(() => setData(null)), [worldId, champ]);
  useEffect(() => { load(); }, [load]);
  if (!data) return null;
  const t = data.totals;
  const exportCsv = () => downloadCsv(`${worldId}-championship-${data.championship_number}-attempts.csv`, [
    ['Player', 'Email', 'Level', 'Game', 'Status', 'Passed', 'Time (ms)', 'Penalty (ms)', 'Integrity', 'Started (IST)'],
    ...data.attempts.map((a) => [a.name, data.users.find((u) => u.user_id === a.user_id)?.email, levelName(a.level_key), a.game_id, a.status, a.passed ? 'yes' : 'no', a.duration_ms, a.penalty_ms, a.integrity_status, istTime(a.created_at)]),
  ]);
  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5" data-testid="pw-analytics">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h3 className="flex items-center gap-2 text-lg font-black text-slate-900"><BarChart3 className="h-5 w-5 text-emerald-600" /> {name} attempts analytics</h3>
        <div className="flex items-end gap-2">
          <select value={champ || data.championship_number} onChange={(e) => setChamp(e.target.value)} className="h-9 rounded-md border border-slate-300 px-2 text-sm" data-testid="pw-analytics-championship">
            {(data.championships.length ? data.championships : [data.championship_number]).map((c) => <option key={c} value={c}>Championship {c}</option>)}</select>
          <button type="button" onClick={load} className="h-9 rounded-md border px-3 text-xs font-bold" data-testid="pw-analytics-refresh">Refresh</button>
          <button type="button" onClick={exportCsv} className="h-9 rounded-md bg-slate-900 px-3 text-xs font-bold text-white" data-testid="pw-analytics-csv"><Download className="mr-1 inline h-3.5 w-3.5" />CSV</button>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {[['Attempts', t.attempts], ['Players', t.players], ['Passes', t.passes], ['Flagged', t.flagged]].map(([k, v]) =>
          <div key={k} className="rounded-xl bg-slate-50 p-3" data-testid={`pw-analytics-total-${k.toLowerCase()}`}><p className="text-[10px] font-black uppercase text-slate-500">{k}</p><p className="text-xl font-black">{v}</p></div>)}
      </div>
      <Table testid="pw-analytics-levels" head={['Level', 'Attempts', 'Players', 'Passes', 'Pass rate', 'Best', 'Average', 'Flagged', 'Unfinished']}
        rows={data.levels.map((l) => [levelName(l.level_key), l.attempts, l.players, l.passes, `${l.pass_rate}%`, secs(l.best_ms), secs(l.avg_ms), l.flagged, l.abandoned])} />
      <Table testid="pw-analytics-users" head={['Player', 'Email', 'Levels passed', 'Attempts', 'Flagged', 'Per level (attempts / best)', 'Last attempt']}
        rows={data.users.map((u) => [u.name, u.email, u.passed_count, u.attempts, u.flagged,
          Object.entries(u.per_level).map(([k, v]) => `${levelName(k)}: ${v.attempts}×${v.best_ms != null ? ` / ${secs(v.best_ms)}` : ''}`).join(' · '), istTime(u.last_attempt_at)])} />
      <Table testid="pw-analytics-attempts" head={['When', 'Player', 'Level', 'Game', 'Result', 'Time', 'Integrity']}
        rows={data.attempts.map((a) => [istTime(a.created_at), a.name, levelName(a.level_key), a.game_id, a.passed ? 'Passed' : a.status === 'submitted' ? 'Failed' : 'Unfinished', secs(a.duration_ms), a.integrity_status || '—'])} />
    </section>
  );
}
