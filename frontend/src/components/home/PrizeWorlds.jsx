import { Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { ArrowRight, Crown, LockKeyhole } from 'lucide-react';
import { prizeWorldsAPI } from '../../lib/api';

import mini from '../../assets/world-banners/mini.jpg';
import miniSm from '../../assets/world-banners/mini-sm.jpg';
import mega from '../../assets/world-banners/mega.jpg';
import megaSm from '../../assets/world-banners/mega-sm.jpg';
import ultra from '../../assets/world-banners/ultra.jpg';
import ultraSm from '../../assets/world-banners/ultra-sm.jpg';
import legends from '../../assets/world-banners/legends.jpg';
import legendsSm from '../../assets/world-banners/legends-sm.jpg';
const BANNERS = { mini: [mini, miniSm], mega: [mega, megaSm], ultra: [ultra, ultraSm], legends: [legends, legendsSm] };
const TAGLINES = { mini: 'Festival of Skill', mega: 'Royal Riches Await', ultra: 'Into the Wild', legends: 'Rise of the Legends' };

const prizeText = (world) => {
  if (world.world_id === 'mini') return 'Real cash prizes every championship';
  const start = Number(world.starting_champion_prize || 0).toLocaleString('en-IN');
  const inc = Number(world.champion_prize_increment || 0);
  return inc ? `Starts at ₹${start} · +₹${inc.toLocaleString('en-IN')} / championship` : `₹${start} every championship`;
};

function WorldBanner({ world, index }) {
  const id = world.world_id;
  return (
    <Link to={world.href || `/prize-worlds/${id}`} data-testid={`prize-world-card-${id}`}
      className="group relative block overflow-hidden rounded-3xl shadow-lg ring-1 ring-black/5 transition-[transform,box-shadow] duration-300 hover:-translate-y-1 hover:shadow-2xl"
      style={{ animation: `pdBannerIn 0.6s ${index * 0.08}s both` }}>
      <picture>
        <source media="(max-width: 768px)" srcSet={BANNERS[id]?.[1]} />
        <img src={BANNERS[id]?.[0]} alt={`${world.name} banner`} loading="lazy"
          className="aspect-[3/2] w-full object-cover transition-transform duration-700 group-hover:scale-105" />
      </picture>
      <div className="absolute inset-0 bg-gradient-to-r from-[#04110a]/90 via-[#04110a]/45 to-transparent" />
      <div className="absolute inset-0 flex flex-col justify-between p-5 sm:p-7 text-white">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#FFD54A]/60 bg-black/35 px-3 py-1 text-[10px] font-black uppercase tracking-[0.2em] text-[#FFD54A] backdrop-blur">
            <Crown className="h-3.5 w-3.5" /> {TAGLINES[id]}
          </span>
          {!world.enabled && <span className="inline-flex items-center gap-1 rounded-full bg-white/85 px-2 py-1 text-[10px] font-black uppercase text-slate-700"><LockKeyhole className="h-3 w-3" /> Coming soon</span>}
        </div>
        <div className="max-w-[70%]">
          <h3 className="font-display text-3xl sm:text-4xl font-black leading-none" data-testid={`prize-world-name-${id}`}>
            <span className="bg-gradient-to-b from-[#FFF6C7] via-[#FFD54A] to-[#E9A700] bg-clip-text text-transparent">{world.name}</span>
          </h3>
          <p className="mt-2 text-sm text-white/80">{world.enabled ? `${world.normal_level_count} free levels per championship` : 'Launching soon'}</p>
          <p className="mt-1 text-sm font-black text-[#7CF5A8]" data-testid={`prize-world-prize-${id}`}>{prizeText(world)}</p>
          <span className="mt-4 inline-flex items-center gap-2 rounded-full bg-[#FFD54A] px-5 py-2.5 text-sm font-black text-[#2a1600] shadow-[0_8px_24px_rgba(233,167,0,0.45)] transition-transform duration-200 group-hover:translate-x-1">
            Play free <ArrowRight className="h-4 w-4" />
          </span>
        </div>
      </div>
    </Link>
  );
}

export default function PrizeWorlds() {
  const previewWorlds = [
    ['mega', 'Mega World', 30, 10000, 0],
    ['ultra', 'Ultra World', 10, 500, 500],
    ['legends', 'Legends World', 15, 1000, 1000],
  ].map(([world_id, name, normal_level_count, starting_champion_prize, champion_prize_increment]) => ({
    world_id, name, normal_level_count, starting_champion_prize, champion_prize_increment, enabled: true,
  }));
  const [worlds, setWorlds] = useState(previewWorlds);
  const miniWorld = { world_id: 'mini', name: 'Mini World', normal_level_count: 10, starting_champion_prize: 500, champion_prize_increment: 100, enabled: true, href: '/world' };
  useEffect(() => {
    let mounted = true;
    prizeWorldsAPI.list().then((data) => {
      if (mounted && data.worlds?.length) setWorlds(data.worlds.filter((w) => w.world_id !== 'mini'));
    }).catch(() => {});
    return () => { mounted = false; };
  }, []);
  return (
    <section className="mx-auto max-w-6xl px-4 py-10" data-testid="prize-worlds">
      <style>{'@keyframes pdBannerIn{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}'}</style>
      <div className="mb-6">
        <p className="text-xs font-black uppercase tracking-[.2em] text-emerald-600">Play for prizes. Enter for free.</p>
        <h2 className="mt-1 text-2xl font-black text-slate-900">Choose your world</h2>
      </div>
      <div className="grid gap-5 md:grid-cols-2">
        {[miniWorld, ...worlds].map((world, index) => <WorldBanner key={world.world_id} world={world} index={index} />)}
      </div>
    </section>
  );
}
