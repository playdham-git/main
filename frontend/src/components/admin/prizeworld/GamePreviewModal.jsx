import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../../ui/dialog';
import { ProGame, PRO_GAME_IDS } from '../../games/pro/ProGames';
import { GamePreviewDialog } from '../../games/GamePreviewDialog';

export function GamePreviewModal({ preview, onClose }) {
  if (!preview) return null;
  const { row, label } = preview;
  if (!PRO_GAME_IDS.includes(row.game_id)) {
    return <GamePreviewDialog gameId={row.game_id} difficulty={row.game_config?.difficulty || 3} context={label} onClose={onClose} />;
  }
  return (
    <Dialog open onOpenChange={(open) => { if (!open) onClose(); }}>
      <DialogContent className="max-h-[92vh] max-w-3xl overflow-y-auto" data-testid="pw-preview-dialog">
        <DialogHeader><DialogTitle>{label} — practice preview</DialogTitle></DialogHeader>
        <p className="text-xs text-slate-500">A fresh puzzle with these exact settings. Official players each get a different puzzle of equal difficulty.</p>
        <ProGame gameId={row.game_id} config={row.game_config || {}} onComplete={() => {}} />
      </DialogContent>
    </Dialog>
  );
}
