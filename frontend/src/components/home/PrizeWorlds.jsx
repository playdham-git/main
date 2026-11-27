import { Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { Crown, LockKeyhole } from 'lucide-react';
import { prizeWorldsAPI } from '../../lib/api';

export default function PrizeWorlds() {
  const previewWorlds = [
    ['mega', 'Mega World', 30, 10000, 0],
    ['ultra', 'Ultra World', 10, 500, 500],
    ['legends', 'Legends World', 15, 1000, 1000],
  ].map(([world_id, name, normal_level_count, starting_champion_prize, champion_prize_increment]) => ({
    world_id, name, normal_level_count, starting_champion_prize, champion_prize_increment,
    enabled: true, preview: true,
  }));
  const [worlds, setWorlds] = useState(previewWorlds);
  const miniWorld = { world_id: 'mini', name: 'Mini World', normal_level_count: 10, starting_champion_prize: 500, champion_prize_increment: 100, enabled: true, href: '/world' };
  useEffect(() => {
    let mounted = true;
    prizeWorldsAPI.list().then(data => {
      if (mounted && data.worlds?.length) setWorlds(data.worlds.filter(w => w.world_id !== 'mini'));
    }).catch(() => {});
    return () => { mounted = false; };
  }, []);
  return <section className="mx-auto max-w-6xl px-4 py-10" data-testid="prize-worlds">
    <div className="mb-5 flex items-end justify-between"><div><p className="text-xs font-black uppercase tracking-[.2em] text-emerald-600">Play for prizes. Enter for free.</p><h2 className="mt-1 text-2xl font-black text-slate-900">Prize Worlds</h2></div></div>
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {[miniWorld, ...worlds].map(world => <Link key={world.world_id} data-testid={`prize-world-card-${world.world_id}`} to={world.href || `/prize-worlds/${world.world_id}`} className="group rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
        <div className="flex items-center justify-between"><Crown className="h-7 w-7 text-amber-500" />{!world.enabled && <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-1 text-[10px] font-black uppercase text-slate-500"><LockKeyhole className="h-3 w-3" /> Coming Soon</span>}{world.enabled && <span className="rounded-full bg-emerald-100 px-2 py-1 text-[10px] font-black uppercase text-emerald-700">Preview live</span>}</div>
        <h3 className="mt-4 text-xl font-black text-slate-900">{world.name}</h3>
        <p className="mt-1 text-sm text-slate-500">{world.enabled ? `${world.normal_level_count} free levels` : 'Launching soon'}</p>
        <p className="mt-2 text-sm font-black text-emerald-700">{Number(world.champion_prize_increment || 0) ? `Starts at ₹${Number(world.starting_champion_prize || 0).toLocaleString('en-IN')} · +₹${Number(world.champion_prize_increment).toLocaleString('en-IN')} / championship` : `₹${Number(world.starting_champion_prize || 0).toLocaleString('en-IN')} every championship`}</p>
      </Link>)}
    </div>
  </section>;
}
