// Playdham — public static content used for pages that do not require
// live server data (nav labels, FAQs, category filters, "how it works" copy).
//
// PRODUCTION LAUNCH STATE: every runtime array (contests, winners, stats,
// admin/production tables) is EMPTY. Real content is populated once contests,
// winners and users start flowing through the platform.

export const IMAGES = {};

// Hero rotator falls back to live contests from the API — this array is kept
// empty so no stale marketing claims appear pre-launch.
export const HERO_SLIDES = [];

// Homepage stats bar is currently NOT rendered on the launch home page. Left
// empty so any accidental import shows a blank strip instead of fake numbers.
export const SITE_STATS = [];

// Real contests come from /api/contests. No local fallbacks — an empty state
// is the correct pre-launch experience.
export const COMPETITIONS = [];

// Populated as real winners come in.
export const WINNERS = [];
export const STORIES = [];
export const REVIEWS = [];

export const HOW_IT_WORKS = [
  { step: 1, title: 'Pick a contest', desc: 'Browse live skill contests and pick one you fancy.' },
  { step: 2, title: 'Solve the skill puzzle', desc: 'Answer a genuine skill question — math, trivia, or word puzzle.' },
  { step: 3, title: 'Buy your ticket', desc: 'Pay the entry fee per ticket via card, Apple Pay or Google Pay.' },
  { step: 4, title: 'Winner confirmed', desc: 'The result is verified according to the competition rules and the winner is contacted after verification.' },
];

export const FAQ_ITEMS = [
  { q: 'Is Playdham gambling?', a: 'No. Playdham is a free skill games platform. There are no deposits, tickets or draws — results depend only on your skill.' },
  { q: 'Do I have to pay to play?', a: 'No. Every game, Free World level and Challenge is free, with unlimited levels and retries.' },
  { q: 'How do I win cash?', a: 'Finish in the top 5 of a Free World Championship, win a Challenge, or refer friends. Winnings go to your wallet.' },
  { q: 'How do winners get paid?', a: 'Withdraw your winnings from My Account → Wallet to your Indian bank account after verification.' },
  { q: 'Who can win prizes?', a: 'You must be 18+ and an Indian resident. Verification may be required before payout.' },
  { q: 'How do I contact support?', a: 'Email support@playdham.com — we typically reply within one business day.' },
];

export const NAV_LINKS = [
  { label: 'Contests', href: '/competitions' },
  { label: 'Leaderboard', href: '/leaderboard' },
  { label: 'Winners', href: '/winners' },
  { label: 'Results', href: '/draw-results' },
  { label: 'How it Works', href: '/#how-it-works' },
  { label: 'FAQs', href: '/faq' },
];

export const CATEGORIES = [
  { slug: 'mega', label: 'Mega Draws' },
  { slug: 'instant', label: 'Instant Wins' },
  { slug: 'daily-draws', label: 'Daily Draw' },
  { slug: 'skill', label: 'Skill Contests' },
];

// Admin dashboards fetch real data from /api/admin/* — these are empty
// fallbacks so any un-migrated import renders a clean empty state.
export const ADMIN_USERS = [];
export const ADMIN_ORDERS = [];
export const REVENUE_SERIES = [];
export const PRODUCTION_TASKS = [];
export const PRIZE_INVENTORY = [];
