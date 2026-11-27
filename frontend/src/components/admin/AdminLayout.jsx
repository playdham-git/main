import { useEffect, useState } from 'react';
import { NavLink, Outlet, Link, useNavigate, useLocation } from 'react-router-dom';
import { LayoutDashboard, Users, Trophy, Crown, BarChart3, LogOut, Shield, Settings as SettingsIcon, ShieldCheck, Wallet as WalletIcon, Gamepad2, Menu, X, ClipboardList, FileText, Building2, Gift, Banknote, Bell, Medal, LifeBuoy, Handshake, CalendarCog, Megaphone, Globe2 } from 'lucide-react';
import Package from 'lucide-react/dist/esm/icons/package';
import ShoppingBag from 'lucide-react/dist/esm/icons/shopping-bag';
import CreditCard from 'lucide-react/dist/esm/icons/credit-card';
import Mailbox from 'lucide-react/dist/esm/icons/mailbox';
import { useAuth } from '../../context/AuthContext';
import PrizeLeagueLogo from '../layout/PrizeLeagueLogo';
import MeeraChat from '../MeeraChat';
import AdminErrorBoundary from './AdminErrorBoundary';

const LINKS = [
 { group: 'Overview', items: [
   { to: '/admin', label: 'Dashboard', icon: LayoutDashboard, end: true },
   { to: '/admin/users', label: 'Users', icon: Users },
   { to: '/admin/otp-diagnostics', label: 'OTP Diagnostics', icon: Shield },
   { to: '/admin/analytics', label: 'Analytics', icon: BarChart3, end: true },
   { to: '/admin/analytics/countries', label: 'Analytics · Countries', icon: Globe2, superOnly: true },
   { to: '/admin/audit-logs', label: 'Audit logs', icon: ClipboardList },
   { to: '/admin/settings', label: 'Settings', icon: SettingsIcon, end: true },
   { to: '/admin/settings/countries', label: 'Settings · Country Management', icon: Globe2, superOnly: true },
   { to: '/admin/settings/otp', label: 'Settings · OTP & SMS Costs', icon: Shield, superOnly: true },
   { to: '/admin/announcements', label: 'Announcement Management', icon: Megaphone, superOnly: true },
 ] },
 { group: 'Games & Payouts', items: [
   { to: '/admin/games', label: 'Games', icon: Gamepad2 },
   { to: '/admin/leaderboards', label: 'All Leaderboards', icon: Medal },
   { to: '/admin/cash-out', label: 'Cash Out', icon: Banknote },
 ] },
 { group: 'Mini World', items: [
   { to: '/admin/free-world', label: 'Mini World', icon: Trophy },
   { to: '/admin/prize-worlds', label: 'Prize Worlds', icon: Crown },
   { to: '/admin/world-gc-settings', label: 'GC Competition Settings', icon: CalendarCog, superOnly: true },
  { to: '/admin/leaderboards', label: 'Leaderboard', icon: Medal, superOnly: true },
   { to: '/admin/special-challenge', label: 'Special Challenge', icon: Trophy },
   { to: '/admin/signup-challenge', label: 'Signup Challenge', icon: Gift, superOnly: true },
   { to: '/admin/free-games', label: 'Free Games (Stats & Ads)', icon: Gamepad2 },
 ] },
 { group: 'Operations', items: [
   { to: '/admin/alerts', label: 'Alerts', icon: Bell },
   { to: '/admin/gameplay-investigation', label: 'Gameplay Investigation', icon: ShieldCheck, superOnly: true },
   { to: '/admin/support', label: 'Customer Support', icon: LifeBuoy },
   { to: '/admin/referrals', label: 'Refer & Earn', icon: Gift },
   { to: '/admin/roles', label: 'Roles & Permissions', icon: ShieldCheck },
   { to: '/admin/kyc', label: 'KYC', icon: Shield },
  { to: '/admin/influencers', label: 'Influencers', icon: Handshake, adminOnly: true },
   { to: '/admin/legal', label: 'Legal Docs', icon: FileText },
   { to: '/admin/company', label: 'Company Settings', icon: Building2 },
 ] },
];

/**
 * Playdham — premium admin layout.
 * Palette matches the public site: dark #071A10 sidebar, purple hover, gold active accent, gold-gradient logo.
 */
export default function AdminLayout() {
 const { user, loading, logout } = useAuth();
 const [open, setOpen] = useState(false);
 const nav = useNavigate();
 const location = useLocation();

 useEffect(() => {
 if (loading) return;
 if (!user) nav('/admin/login', { replace: true });
 else if (user.role === 'influencer') nav('/influencer', { replace: true });
 else if (!['admin', 'super_admin', 'operator', 'support'].includes(user.role)) nav('/', { replace: true });
 }, [user, loading, nav]);

 useEffect(() => { document.body.style.overflow = open ? 'hidden' : ''; return () => { document.body.style.overflow = ''; }; }, [open]);

 if (loading || !user || !['admin', 'super_admin', 'operator', 'support'].includes(user.role)) {
 return <div className="min-h-screen flex items-center justify-center text-slate-500" style={{ background: '#071A10' }}>Checking access…</div>;
 }

 const Sidebar = ({ onNav }) => (
 <>
 <Link to="/" className="flex items-center gap-2 p-5 border-b border-white/10" onClick={onNav}>
 <PrizeLeagueLogo size={40} />
 </Link>
 <div className="px-5 pt-4 pb-2 text-[10px] uppercase tracking-widest text-[#FFD54A]/70 font-bold">Admin Panel</div>
 <nav className="flex-1 p-3 space-y-3 overflow-y-auto" onClick={onNav}>
 {LINKS.map((group, index) => ({ ...group, items: group.items.filter(item => (!item.adminOnly || ['admin', 'super_admin'].includes(user.role)) && (!item.superOnly || user.role === 'super_admin')) })).filter(group => group.items.length > 0).map((group, index) => (
   <div key={group.group} className="space-y-1">
     <div className="px-2 pb-1 pt-1 text-[10px] uppercase tracking-[0.18em] text-white/40">{group.group}</div>
     {group.items.map((l) => (
       <NavLink
         key={l.to}
         to={l.to}
         end={l.end}
         className={({ isActive }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-semibold transition-colors ${isActive ? 'bg-gradient-to-r from-[#36E677] to-[#1BD961] text-white shadow-lg shadow-[#1BD961]/30' : 'text-white/70 hover:bg-white/5 hover:text-white'}`}
       >
         <l.icon className="w-4 h-4" /> {l.label}
       </NavLink>
     ))}
     {index < LINKS.length - 1 && <div className="mt-2 border-t border-white/10" />}
   </div>
 ))}
 </nav>
 <div className="p-3 border-t border-white/10 space-y-1" onClick={onNav}>
 <button
 data-testid="admin-logout"
 onClick={async () => { await logout(); window.location.href = '/admin/login'; }}
 className="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-rose-300 hover:bg-rose-500/10"
 ><LogOut className="w-4 h-4" /> Sign out</button>
 </div>
 </>
 );

 return (
 <div className="min-h-screen flex bg-slate-50" data-testid="admin-layout">
 {/* Desktop sidebar */}
 <aside className="w-64 hidden md:flex flex-col shrink-0" style={{ background: 'linear-gradient(180deg, #071A10 0%, #0D2A1A 100%)' }}>
 <Sidebar />
 </aside>

 {/* Mobile drawer */}
 {open && (
 <div className="fixed inset-0 z-50 md:hidden">
 <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
 <aside className="absolute left-0 top-0 h-full w-72 flex flex-col" style={{ background: 'linear-gradient(180deg, #071A10 0%, #0D2A1A 100%)' }}>
 <div className="flex items-center justify-between p-4 border-b border-white/10">
 <PrizeLeagueLogo size={34} />
 <button onClick={() => setOpen(false)} className="p-2 text-white"><X className="w-5 h-5" /></button>
 </div>
 <Sidebar onNav={() => setOpen(false)} />
 </aside>
 </div>
 )}

 <div className="flex-1 flex flex-col min-w-0">
 <header className="h-14 bg-white border-b border-slate-200 px-4 md:px-6 flex items-center justify-between">
 <div className="flex items-center gap-3">
 <button className="md:hidden text-slate-700" onClick={() => setOpen(true)} aria-label="Menu"><Menu className="w-5 h-5" /></button>
 <Link to="/admin" className="font-display font-bold text-slate-900 hover:text-[#1BD961] text-sm">← Admin home</Link>
 </div>
 <div className="flex items-center gap-3">
 <div className="text-sm text-slate-600 hidden sm:block">{user.email}</div>
 <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#36E677] to-[#1BD961] text-white flex items-center justify-center text-xs font-bold">
 {user.name?.slice(0, 2).toUpperCase() || user.email?.slice(0, 2).toUpperCase() || 'AD'}
 </div>
 </div>
 </header>
 <main className="p-4 md:p-6 flex-1"><AdminErrorBoundary key={location.pathname}><Outlet /></AdminErrorBoundary></main>
 </div>

 <MeeraChat theme="light" />
 </div>
 );
}
