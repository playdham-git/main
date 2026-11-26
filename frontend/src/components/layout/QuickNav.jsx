import { Link, useLocation } from 'react-router-dom';
import { Gamepad2, Globe2, Home, Trophy } from 'lucide-react';

// Main section navigation, shown right below the announcement bar.
const ITEMS = [
  { to: '/', label: 'Home', Icon: Home, testid: 'quick-nav-home' },
  { to: '/games', label: 'Free Games', Icon: Gamepad2, testid: 'quick-nav-free-games' },
  { to: '/world', label: 'Free World', Icon: Globe2, testid: 'quick-nav-free-world' },
  { to: '/challenge', label: 'Challenges', Icon: Trophy, testid: 'quick-nav-challenges' },
];

export default function QuickNav() {
  const { pathname } = useLocation();
  const active = (to) => (to === '/' ? pathname === '/' : pathname.startsWith(to));
  return (
    <nav className="bg-white border-b border-slate-200" aria-label="Main sections" data-testid="quick-nav">
      <div className="max-w-7xl mx-auto px-2 sm:px-4 lg:px-8 py-2">
        <div className="grid grid-cols-4 overflow-hidden rounded-xl border-2 border-slate-900 bg-white shadow-sm">
          {ITEMS.map(({ to, label, Icon, testid }) => (
            <Link
              key={to}
              to={to}
              className={`flex min-w-0 flex-col sm:flex-row items-center justify-center gap-1 sm:gap-2 border-r border-slate-900 px-1 py-2.5 text-[10px] sm:text-sm font-black uppercase leading-tight transition last:border-r-0 ${active(to) ? 'bg-slate-900 text-[#FFD54A]' : 'text-slate-900 hover:bg-emerald-50'}`}
              data-testid={testid}
            >
              <Icon className={`h-4 w-4 shrink-0 ${active(to) ? 'text-[#FFD54A]' : 'text-emerald-600'}`} /> <span className="truncate">{label}</span>
            </Link>
          ))}
        </div>
      </div>
    </nav>
  );
}
