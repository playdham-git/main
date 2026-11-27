import { useSearchParams, Link } from 'react-router-dom';
import { PrizeWorldGCPanel } from './PrizeWorldGCPanel';

const WORLDS = [['mini', 'Mini World'], ['mega', 'Mega World'], ['ultra', 'Ultra World'], ['legends', 'Legends World']];

// World selector shared by GC Settings: Mini keeps its own settings, the others use the Prize World panel.
export function WorldTabs({ renderMini }) {
  const [params, setParams] = useSearchParams();
  const worlds = renderMini ? WORLDS : WORLDS.slice(1);
  const selected = worlds.some(([id]) => id === params.get('world')) ? params.get('world') : worlds[0][0];
  return (
    <div className="space-y-5" data-testid="gc-world-tabs">
      <div className="flex flex-wrap gap-2 rounded-2xl bg-slate-900 p-1.5">
        {worlds.map(([id, label]) => <button key={id} type="button" onClick={() => setParams({ world: id })} data-testid={`gc-world-tab-${id}`}
          className={`rounded-xl px-4 py-2 text-sm font-black transition-colors ${selected === id ? 'bg-[#FFD54A] text-slate-950' : 'text-white/80 hover:bg-white/10'}`}>{label}</button>)}
      </div>
      {selected === 'mini' ? <>
        {renderMini()}
        <p className="text-xs text-slate-500">Mini World launch controls and player attempt analytics are in <Link to="/admin/free-world" className="font-bold text-emerald-700 underline" data-testid="gc-mini-analytics-link">Mini World admin</Link>.</p>
      </> : <PrizeWorldGCPanel key={selected} worldId={selected} />}
    </div>
  );
}
