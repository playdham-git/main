import { PrizeRestrictionNotice } from '../components/CountryAccess';
import PromotionBanner from '../components/home/PromotionBanner';
import WinnersGallery from '../components/home/WinnersGallery';
import Reviews from '../components/home/Reviews';
import TrustBadges from '../components/home/TrustBadges';
import InstallPrompt from '../world/components/InstallPrompt';
import GameArena from './GameArena';

// Playdham home: banner sliders, recent winners, quick navigation and the
// free games grid (in place of the old draws / contests sections).

export default function Home() {
  return (
    <>
      <PrizeRestrictionNotice className="mx-4 mt-3 md:mx-auto md:max-w-6xl" />
      <div className="bg-white" data-testid="home-page">
        <PromotionBanner />

        <WinnersGallery title="Recent Winners" />

        <section data-testid="home-free-games">
          <GameArena />
        </section>

        <Reviews />

        <TrustBadges />
      </div>

      <InstallPrompt />
    </>
  );
}
