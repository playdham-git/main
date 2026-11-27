import { useEffect, useState } from 'react';
import { MapPin } from 'lucide-react';
import { landmarkAt } from '../prizeWorldLayout';

// "You are at …" badge for the map the player is looking at; updates as they scroll.
export function LandmarkBadge({ viewportRef, worldId, mapTheme, layers, baseHeight }) {
  const [name, setName] = useState(null);

  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) return undefined;
    let frame = 0;
    const update = () => {
      frame = 0;
      const box = viewport.getBoundingClientRect();
      const centre = box.top + box.height / 2;
      const section = [...viewport.querySelectorAll('.pl1000-section[data-championship]:not(.pl1000-section-placeholder)')]
        .find((el) => { const r = el.getBoundingClientRect(); return r.top <= centre && r.bottom >= centre; });
      if (!section) { setName(null); return; }
      const layer = Math.min(layers - 1, Math.max(0, Math.floor((section.getBoundingClientRect().bottom - centre) / baseHeight)));
      setName(landmarkAt(worldId, mapTheme, section.getAttribute('data-championship'), layer, layers));
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    viewport.addEventListener('scroll', onScroll, { passive: true });
    return () => { viewport.removeEventListener('scroll', onScroll); if (frame) cancelAnimationFrame(frame); };
  }, [viewportRef, worldId, mapTheme, layers, baseHeight]);

  if (!name) return null;
  return (
    <div key={name} className="pd-landmark-badge" role="status" data-testid="landmark-badge">
      <MapPin className="h-4 w-4" aria-hidden="true" />
      <span>You are at <strong data-testid="landmark-badge-name">{name}</strong></span>
    </div>
  );
}
