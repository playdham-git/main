import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Input } from '../components/ui/input';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '../components/ui/tabs';
import { useToast } from '../hooks/use-toast';
import { Mail, Phone, Shield, Sparkles, Trophy, Zap } from 'lucide-react';
import '../styles/auth.css';
import { useAuth } from '../context/AuthContext';
import { authAPI } from '../lib/api';
import PrizeLeagueLogo from '../components/layout/PrizeLeagueLogo';
import SignupWizard from '../components/auth/SignupWizard';

function GoogleIcon() {
 return (
 <svg viewBox="0 0 48 48" className="w-5 h-5"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>
 );
}

// --- Phone tab (login-only for existing users): send OTP → verify → JWT ---
function PhoneLoginForm({ onLoggedIn }) {
 const [step, setStep] = useState('phone');
 const [phone, setPhone] = useState('');
 const [normalizedPhone, setNormalizedPhone] = useState('');
 const [code, setCode] = useState('');
 const [busy, setBusy] = useState(false);
 const { toast } = useToast();

 const send = async (e) => {
 e.preventDefault();
 setBusy(true);
 try {
 const r = await authAPI.otpSend(phone);
 setNormalizedPhone(r.phone || phone);
 setStep('code');
 toast({ title: 'Code sent', description: `We texted a code to ${r.phone || phone}` });
 } catch (err) {
 toast({ title: 'Could not send code', description: err?.response?.data?.detail || 'Try again.' });
 } finally { setBusy(false); }
 };

 const verify = async (e) => {
 e.preventDefault();
 setBusy(true);
 try {
 const r = await authAPI.otpLoginVerify(normalizedPhone, code);
 onLoggedIn(r);
 } catch (err) {
 toast({ title: 'Sign-in failed', description: err?.response?.data?.detail || 'Invalid code' });
 } finally { setBusy(false); }
 };

 if (step === 'phone') {
 return (
 <form onSubmit={send} className="space-y-3">
 <div><Label className="mb-1 block">Mobile number</Label>
 <Input data-testid="phone-login-input" type="tel" required value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 98765 43210" />
 <p className="text-[11px] text-slate-500 mt-1">Only for accounts that have completed OTP signup.</p>
 </div>
 <Button data-testid="phone-login-send" type="submit" disabled={busy || phone.length < 8} className="w-full h-11 pl-btn-purple text-white font-bold">
 {busy ? 'Sending…' : 'Send OTP'}
 </Button>
 <p className="text-[11px] text-slate-500 text-center"><Shield className="w-3 h-3 inline mr-1" /> Verified numbers only.</p>
 </form>
 );
 }
 return (
 <form onSubmit={verify} className="space-y-3">
 <div><Label className="mb-1 block">6-digit code</Label>
 <Input data-testid="phone-login-code" inputMode="numeric" maxLength={6} required value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="123456" className="text-center text-xl tracking-[0.4em] font-bold h-12" />
 <p className="text-[11px] text-slate-500 mt-1">Sent to {normalizedPhone}</p>
 </div>
 <Button data-testid="phone-login-verify" type="submit" disabled={busy || code.length !== 6} className="w-full h-11 pl-btn-gold text-slate-900 font-extrabold">
 {busy ? 'Verifying…' : 'Verify & sign in →'}
 </Button>
 <button type="button" onClick={() => { setStep('phone'); setCode(''); }} className="text-xs text-slate-500 hover:text-slate-900 block mx-auto">← Use a different number</button>
 </form>
 );
}

// After a successful login the ordinary destination is the World
// home page (/). A legitimate explicit deep link passed as
// ?next=/some/path is preserved (safe same-origin absolute paths only).
function resolvePostAuthDestination() {
 const params = new URLSearchParams(window.location.search);
 const requestedNext = String(params.get('next') || '').trim();
 const isSafeNext =
   requestedNext.startsWith('/') && !requestedNext.startsWith('//');
 return isSafeNext ? requestedNext : '/';
}

export default function Login() {
 const [mode, setMode] = useState('login');
 const [busy, setBusy] = useState(false);
 const [googleBusy, setGoogleBusy] = useState(false);

 useEffect(() => {
   const resetGoogle = (e) => { if (e.persisted) setGoogleBusy(false); };
   window.addEventListener('pageshow', resetGoogle);
   if (!document.querySelector('[role="dialog"]')) {
     document.body.removeAttribute('data-scroll-locked');
     document.body.style.removeProperty('pointer-events');
     document.body.style.removeProperty('overflow');
   }
   const params = new URLSearchParams(window.location.search);
   const requestedTab = params.get('tab');
   const referralCode = String(params.get('ref') || '').trim().toUpperCase();
  const hasInfluencerInvite = Boolean(String(params.get('invite') || '').trim());

  if (requestedTab === 'signup' || referralCode || hasInfluencerInvite) {
     setMode('register');
   }

   if (referralCode) {
     localStorage.setItem('pl_referral_code', referralCode);
     localStorage.setItem('pl_referral_code_expires', String(Date.now() + 30 * 86400000));
   }
   return () => window.removeEventListener('pageshow', resetGoogle);
 }, []);
 useEffect(() => {
   const announce = (on) => { window.__plSignupMode = on; window.dispatchEvent(new Event('pl-signup-mode')); };
   announce(mode === 'register');
   return () => announce(false);
 }, [mode]);
 const nav = useNavigate();
 const { toast } = useToast();
 const { login, setGoogleUser } = useAuth();

 const emailSubmit = async (e) => {
 e.preventDefault();
 const fd = new FormData(e.currentTarget);
 setBusy(true);
 try {
 const user = await login({ email: fd.get('email'), password: fd.get('password') });
 toast({ title: 'Welcome back!' });
 nav(user?.role === 'influencer' ? '/influencer' : resolvePostAuthDestination());
 } catch (err) {
 const raw = err?.response?.data?.detail;
 const detail = Array.isArray(raw) ? raw.map(e => e.msg).join('. ') : (raw || 'Please check your details and try again.');
 toast({ title: 'Sign in failed', description: detail });
 } finally { setBusy(false); }
 };

 const google = () => {
  if (googleBusy) return;
  setGoogleBusy(true);
  const params = new URLSearchParams(window.location.search);

  const next = params.get('next');
  const promo = params.get('promo');
  const ref = params.get('ref');

  if (next && next.startsWith('/') && !next.startsWith('//')) {
    sessionStorage.setItem('pl_google_next', next);
  } else {
    sessionStorage.removeItem('pl_google_next');
  }

  if (promo) {
    sessionStorage.setItem('pl_google_promo', promo);
  } else {
    sessionStorage.removeItem('pl_google_promo');
  }

  if (ref) {
    const referralCode = String(ref).trim().toUpperCase();
    sessionStorage.setItem('pl_google_referral_code', referralCode);
    localStorage.setItem('pl_referral_code', referralCode);
    localStorage.setItem('pl_referral_code_expires', String(Date.now() + 30 * 86400000));
  } else if (Number(localStorage.getItem('pl_referral_code_expires') || 0) > Date.now()) {
    // A code captured earlier (affiliate link) must survive the OAuth redirect.
    const saved = String(localStorage.getItem('pl_referral_code') || '').trim().toUpperCase();
    if (saved) sessionStorage.setItem('pl_google_referral_code', saved);
  }

  const redirectUrl = window.location.origin + '/auth-callback';
  window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
 };

 const onPhoneLoggedIn = (r) => {
 if (r?.token) localStorage.setItem('gz_token', r.token);
 if (r?.user) setGoogleUser(r.user);
 toast({ title: `Welcome back, ${r?.user?.name || 'friend'} 👋` });
 nav(r?.user?.role === 'influencer' ? '/influencer' : resolvePostAuthDestination());
 };

 return (
 <div className="pd-auth pd-auth-light min-h-[calc(100vh-8rem)] grid lg:grid-cols-12 relative overflow-x-clip bg-slate-50/60" data-testid="login-page">
 {/* Left panel — brand hero */}
 <div className="relative hidden lg:flex lg:col-span-5 flex-col justify-between p-10 xl:p-14 text-white pl-hero-bg overflow-hidden border-r border-emerald-900/40">
 <div className="absolute inset-0 pd-auth-pattern pointer-events-none" />
 <div className="absolute -top-24 -right-24 w-80 h-80 bg-[#FFD54A]/20 rounded-full blur-3xl pl-float" />
 <div className="absolute -bottom-24 -left-24 w-96 h-96 bg-[#36E677]/25 rounded-full blur-3xl pl-float" style={{ animationDelay: '1s' }} />
 <div className="absolute top-[22%] right-12 w-14 h-14 rounded-full pd-auth-coin flex items-center justify-center text-[#7a5200] font-extrabold text-xl" aria-hidden="true">₹</div>
 <div className="absolute bottom-[26%] right-28 w-8 h-8 rounded-full pd-auth-coin opacity-80" style={{ animationDelay: '1.5s' }} aria-hidden="true" />
 <div className="relative pd-auth-rise">
 <Link to="/" className="inline-flex"><PrizeLeagueLogo size={44} /></Link>
 </div>
 <div className="relative space-y-6">
 <span className="pd-auth-badge pd-auth-rise inline-flex items-center gap-2 rounded-full px-3 py-1 text-[11px] font-bold uppercase tracking-[0.18em]" data-testid="login-hero-badge">
 <Sparkles className="w-3.5 h-3.5" /> 100+ free skill games · 18+
 </span>
 <h2 className="pd-auth-rise pd-auth-rise-1 font-display text-5xl font-extrabold leading-[1.12] tracking-tight">
 Play. Compete.<br />
 <span className="pl-gold-text">Win amazing prizes.</span>
 </h2>
 <p className="pd-auth-rise pd-auth-rise-2 text-white/80 text-lg max-w-md">100+ free skill games with unlimited levels. Climb the Free World and win real cash.</p>
 <div className="pd-auth-rise pd-auth-rise-3 space-y-3 pt-4 max-w-md">
 <div className="pd-auth-glass flex items-center gap-4 rounded-2xl p-4">
 <div className="pd-auth-icon w-11 h-11 rounded-xl flex items-center justify-center"><Trophy className="w-5 h-5 text-[#FFD54A]" /></div>
 <div><div className="font-semibold">Real prizes</div><div className="text-xs text-white/60">Verified winners, delivered per T&amp;Cs</div></div>
 </div>
 <div className="pd-auth-glass flex items-center gap-4 rounded-2xl p-4">
 <div className="pd-auth-icon w-11 h-11 rounded-xl flex items-center justify-center"><Zap className="w-5 h-5 text-[#FFD54A]" /></div>
 <div><div className="font-semibold">Always free</div><div className="text-xs text-white/60">No deposit needed · 18+ only</div></div>
 </div>
 </div>
 </div>
 <p className="relative text-xs text-white/50">18+ only. Please play responsibly. Cash prizes are for eligible Indian residents.</p>
 </div>

 {/* Right form panel */}
 <div className="lg:col-span-7 flex flex-col items-center justify-center px-4 py-8 sm:px-8 sm:py-12">
 <div className="lg:hidden w-full max-w-lg mb-5 pd-auth-mobile-strip relative overflow-hidden rounded-2xl px-4 py-3 flex items-center justify-between" data-testid="login-mobile-brand">
 <div className="absolute inset-0 pd-auth-pattern pointer-events-none" />
 <Link to="/" className="relative inline-flex"><PrizeLeagueLogo size={34} /></Link>
 <span className="relative pd-auth-badge rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider">Play &amp; win free</span>
 </div>
 <div className="pd-auth-card w-full max-w-lg rounded-3xl p-6 sm:p-10">

 <div className="flex gap-1 p-1.5 bg-slate-100 rounded-2xl mb-7" data-testid="auth-mode-tabs">
 <button
 onClick={() => setMode('register')}
 data-testid="mode-signup"
 className={`pd-mode-tab flex-1 py-2.5 rounded-xl text-sm font-bold ${mode === 'register' ? 'pd-mode-tab-active' : 'pd-mode-tab-inactive'}`}
 >Sign up free</button>
 <button
 onClick={() => setMode('login')}
 data-testid="mode-login"
 className={`pd-mode-tab flex-1 py-2.5 rounded-xl text-sm font-bold ${mode === 'login' ? 'pd-mode-tab-active' : 'pd-mode-tab-inactive'}`}
 >Log in</button>
 </div>

 <h1 className="font-display text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
 {mode === 'login' ? 'Welcome back!' : 'Create your free account'}
 </h1>
 <p className="text-sm text-slate-500 mt-1 mb-6">
 {mode === 'login' ? 'Great to see you again.' : 'Create your account — Indian accounts also verify a mobile number.'}
 </p>

 <Button onClick={google} disabled={googleBusy} variant="outline" className="w-full h-12 gap-2 rounded-xl border-slate-200 bg-white hover:bg-slate-50 hover:border-[#1BD961]/60 hover:shadow-sm transition-[background-color,border-color,box-shadow] duration-200 font-semibold" data-testid="google-signin">
 <GoogleIcon /> Continue with Google
 </Button>

 <div className="flex items-center gap-3 my-5">
 <div className="flex-1 h-px bg-slate-200/80" />
 <span className="text-[10px] text-slate-400 uppercase tracking-[0.25em] font-semibold">OR</span>
 <div className="flex-1 h-px bg-slate-200/80" />
 </div>

 {mode === 'register' ? (
 <SignupWizard />
 ) : (
 <Tabs defaultValue="email">
 <TabsList className="grid grid-cols-2 w-full">
 <TabsTrigger value="email" data-testid="tab-email"><Mail className="w-4 h-4 mr-1" /> Email</TabsTrigger>
 <TabsTrigger value="phone" data-testid="tab-phone"><Phone className="w-4 h-4 mr-1" /> Mobile</TabsTrigger>
 </TabsList>
 <TabsContent value="email" className="mt-4">
 <form onSubmit={emailSubmit} className="space-y-3">
 <div><Label className="mb-1 block">Email</Label><Input name="email" type="email" required placeholder="you@email.com" data-testid="login-email" /></div>
 <div>
 <div className="flex items-center justify-between mb-1">
 <Label>Password</Label>
 <Link
 to="/forgot-password"
 className="text-xs font-semibold text-[#1BD961] hover:text-[#23A051]"
 data-testid="login-forgot-password-link"
 >
 Forgot password?
 </Link>
 </div>
 <Input name="password" type="password" required placeholder="Your password" data-testid="login-password" />
 </div>
 <Button
 type="submit"
 disabled={busy}
 data-testid="email-submit"
 className="w-full h-12 pl-btn-gold font-extrabold text-slate-900 hover:brightness-105"
 >
 {busy ? 'Please wait…' : 'Log in →'}
 </Button>
 </form>
 </TabsContent>
 <TabsContent value="phone" className="mt-4">
 <PhoneLoginForm onLoggedIn={onPhoneLoggedIn} />
 </TabsContent>
 </Tabs>
 )}

 <p className="text-[11px] text-slate-400 text-center mt-6 leading-relaxed">
 By continuing you agree to our <Link to="/terms" className="underline hover:text-[#1BD961]">Terms</Link> and <Link to="/privacy" className="underline hover:text-[#1BD961]">Privacy Policy</Link>. You confirm you&apos;re 18 or older.
 </p>
 <p className="text-xs text-slate-400 text-center mt-3">
 Staff? <Link to="/admin/login" className="text-[#1BD961] hover:text-[#23A051] font-semibold">Admin sign-in →</Link>
 </p>
 </div>
 </div>
 </div>
 );
}
