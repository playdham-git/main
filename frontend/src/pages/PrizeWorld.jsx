import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { LockKeyhole } from 'lucide-react';
import { prizeWorldsAPI } from '../lib/api';
import PrizeLeagueWorld from '../world/PrizeLeagueWorld';

export default function PrizeWorld() {
  const { worldId } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let live = true;
    prizeWorldsAPI.get(worldId).then(result => { if (live) setData(result); }).catch(err => {
      if (live) setError(err?.response?.data?.detail || 'Could not load this world.');
    });
    return () => { live = false; };
  }, [worldId]);

  if (!data) return <div className="p-8 text-center">{error || 'Loading world…'}</div>;
  if (!data.enabled) {
    return <main className="mx-auto max-w-2xl p-8 text-center">
      <div className="mx-auto mb-5 flex h-20 w-20 items-center justify-center rounded-full bg-amber-100"><LockKeyhole className="h-9 w-9 text-amber-700" /></div>
      <h1 className="text-4xl font-black">{data.name}</h1>
      <p className="mt-3 text-slate-600">Coming Soon. All entry is free and no deposit, token purchase, or subscription is required.</p>
    </main>;
  }

  return <PrizeLeagueWorld worldId={worldId} />;
}
