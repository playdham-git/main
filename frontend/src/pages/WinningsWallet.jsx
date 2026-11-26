import { useCallback, useEffect, useState } from 'react';
import { Wallet } from 'lucide-react';
import { winningsAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { useToast } from '../hooks/use-toast';

const rupees = (paise) => `₹${(Number(paise || 0) / 100).toFixed(2)}`;

export default function WinningsWallet() {
  const { toast } = useToast();
  const [wallet, setWallet] = useState(null);
  const [ledger, setLedger] = useState([]);

  // withdrawal
  const [wOpen, setWOpen] = useState(false);
  const [amount, setAmount] = useState('');
  const [holder, setHolder] = useState('');
  const [ifsc, setIfsc] = useState('');
  const [acct, setAcct] = useState('');
  const [wBusy, setWBusy] = useState(false);
  const [myWd, setMyWd] = useState([]);

  const load = useCallback(async () => {
    try {
      const [w, l, wd] = await Promise.all([
        winningsAPI.wallet(), winningsAPI.ledger(), winningsAPI.myWithdrawals(),
      ]);
      setWallet(w); setLedger(l.items || []); setMyWd(wd.items || []);
    } catch (e) { /* not logged in / transient */ }
  }, []);
  useEffect(() => { load(); }, [load]);
  const submitWithdraw = async () => {
    const paise = Math.round(parseFloat(amount || '0') * 100);
    if (!paise || paise <= 0) { toast({ title: 'Enter an amount', variant: 'destructive' }); return; }
    setWBusy(true);
    try {
      await winningsAPI.withdraw({ amount_paise: paise, account_holder: holder, ifsc, account_number: acct });
      toast({ title: 'Withdrawal Processing', description: 'Our team will transfer the funds manually.' });
      setWOpen(false); setAmount(''); setHolder(''); setIfsc(''); setAcct('');
      await load();
    } catch (e) {
      toast({ title: 'Withdrawal failed', description: e?.response?.data?.detail || 'Check your balance.', variant: 'destructive' });
    } finally { setWBusy(false); }
  };

  return (
    <div className="space-y-6" data-testid="winnings-page">
      {/* Winnings Wallet */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="winnings-wallet-card">
        <div className="flex items-center justify-between">
          <h3 className="font-extrabold text-lg flex items-center gap-2"><Wallet className="w-5 h-5 text-[#1BD961]" /> Challenge Winnings</h3>
          <Button variant="outline" onClick={() => setWOpen(true)}
            disabled={!wallet || wallet.available_paise <= 0} data-testid="withdraw-button">Withdraw</Button>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4">
          <Stat label="Available" v={rupees(wallet?.available_paise)} t="wallet-available" />
          <Stat label="Pending withdrawal" v={rupees(wallet?.pending_paise)} t="wallet-pending" />
          <Stat label="Total won" v={rupees(wallet?.total_won_paise)} t="wallet-total-won" />
          <Stat label="Paid out" v={rupees(wallet?.total_paid_paise)} t="wallet-total-paid" />
        </div>
        <div className="mt-4">
          <h4 className="text-xs font-bold uppercase text-slate-400 mb-2">Transaction history</h4>
          <div className="divide-y divide-slate-100" data-testid="winnings-ledger">
            {ledger.length === 0 && <div className="text-sm text-slate-400 py-3">No transactions yet.</div>}
            {ledger.map((x) => (
              <div key={x.transaction_id} className="flex justify-between py-2 text-sm">
                <span className="text-slate-600">{x.type.replace(/_/g, ' ')}</span>
                <span className="font-bold">{rupees(x.amount_paise)} · {x.status}</span>
              </div>
            ))}
          </div>
        </div>
      </div>


      {/* Withdrawal form */}
      {wOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4" data-testid="withdraw-modal"
          onClick={() => !wBusy && setWOpen(false)}>
          <div className="bg-white rounded-2xl p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
            <h3 className="font-extrabold text-lg">Withdraw Winnings</h3>
            <p className="text-xs text-slate-500 mt-1">Available: {rupees(wallet?.available_paise)}. Indian bank transfer, processed manually by our team.</p>
            <div className="space-y-3 mt-4">
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="Amount (₹)" value={amount}
                onChange={(e) => setAmount(e.target.value)} data-testid="wd-amount" />
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="Account holder name" value={holder}
                onChange={(e) => setHolder(e.target.value)} data-testid="wd-holder" />
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="IFSC code" value={ifsc}
                onChange={(e) => setIfsc(e.target.value.toUpperCase())} data-testid="wd-ifsc" />
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="Account number" value={acct}
                onChange={(e) => setAcct(e.target.value)} data-testid="wd-acct" />
            </div>
            <div className="flex gap-2 mt-5">
              <Button variant="outline" className="flex-1" disabled={wBusy} onClick={() => setWOpen(false)} data-testid="wd-cancel">Cancel</Button>
              <Button className="flex-1" disabled={wBusy} onClick={submitWithdraw} data-testid="wd-submit">
                {wBusy ? 'Submitting…' : 'Request withdrawal'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, v, t }) {
  return (
    <div className="rounded-xl border border-slate-200 px-3 py-2">
      <div className="text-[11px] uppercase font-bold text-slate-400">{label}</div>
      <div className="font-extrabold text-slate-900" data-testid={t}>{v}</div>
    </div>
  );
}
