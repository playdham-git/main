import { WorldTabs } from '../../components/admin/prizeworld/WorldTabs';

export default function PrizeWorldAdmin() {
  return (
    <div className="mx-auto max-w-7xl space-y-5" data-testid="prize-world-admin">
      <div><h1 className="text-2xl font-black text-slate-900">Prize World GC Settings</h1>
        <p className="mt-1 text-sm text-slate-500">Launch, schedule, level games and attempt analytics for every world. Entry is always free.</p></div>
      <WorldTabs />
    </div>
  );
}
