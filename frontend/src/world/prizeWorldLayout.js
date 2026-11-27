// Layout, names and maps for championship sections of any level count (10, 15, 30...).
const mapContext = require.context('./assets/prize', false, /\.jpg$/);

const SLOT_X = [57, 22, 45, 23, 59, 43, 78, 52, 74, 36];
const ROAD_X = [43, 36, 31, 37, 45, 57, 64, 66, 60, 50, 50];
const ROAD_SEGS = [
  [50, 975, 43, 950, 39, 920], [34, 890, 30, 850, 31, 800], [32, 750, 37, 715, 40, 670],
  [47, 625, 55, 590, 58, 550], [64, 510, 68, 470, 68, 430], [67, 390, 63, 350, 59, 310],
  [54, 270, 48, 225, 43, 185],
];
const ROAD_TOP = [[38, 145, 34, 120, 34, 100], [34, 78, 40, 62, 46, 52], [48, 40, 49, 26, 50, -20]];
const ROAD_JOIN = [42, 165, 40, 140, 39, 120];

const seg = ([a, b, c, d, e, f], base) => `C ${a} ${b + base}, ${c} ${d + base}, ${e} ${f + base}`;

function roadXAt(index) {
  const low = Math.floor(index);
  const high = Math.min(ROAD_X.length - 1, low + 1);
  return ROAD_X[low] + (ROAD_X[high] - ROAD_X[low]) * (index - low);
}

// Every level keeps the same 8%-of-a-10-level-map spacing; longer worlds get taller sections.
export function sectionLayout(levelCount, baseHeight) {
  const n = Math.max(1, Number(levelCount) || 10);
  const blocks = Math.ceil(n / 10);
  const lastBlock = (blocks - 1) * 0.8;
  const slots = Array.from({ length: n }, (_, i) => {
    const w = i % 10;
    return { f: Math.floor(i / 10) * 0.8 + (4 + 8 * w) / 100, x: SLOT_X[w], roadX: ROAD_X[w] };
  });
  const rest = n % 10;
  const champion = rest === 0
    ? { f: lastBlock + 0.9, x: 50, roadX: 50 }
    : (() => { const x = roadXAt(rest + 0.75); return { f: lastBlock + (4 + 8 * (rest - 1) + 14) / 100, x, roadX: x }; })();
  const heightF = champion.f + 0.1;
  const viewBoxHeight = Math.round(1000 * heightF);
  let road = `M 50 ${1020 + viewBoxHeight - 1000}`;
  for (let k = 0; k < blocks; k += 1) {
    const base = viewBoxHeight - 1000 - k * 800;
    road += k === 0
      ? ` ${ROAD_SEGS.map((s) => seg(s, base)).join(' ')}`
      : ` ${seg(ROAD_JOIN, base + 800)} ${ROAD_SEGS.slice(1).map((s) => seg(s, base)).join(' ')}`;
    if (k === blocks - 1) road += ` ${ROAD_TOP.map((s) => seg(s, base)).join(' ')}`;
  }
  const toPct = ({ f, x, roadX }) => ({ x, roadX, bottom: (f / heightF) * 100 });
  return {
    height: Math.round(baseHeight * heightF),
    viewBoxHeight,
    road,
    slots: [...slots, champion].map(toPct),
    layers: Math.ceil(heightF),
  };
}

const WORLD_NAMES = {
  mega: [
    ['Maharaja', 'Mughal', 'Imperial', 'Rajput', 'Peacock', 'Diamond', 'Sapphire', 'Ruby', 'Royal Lotus', 'Sovereign'],
    ['Durbar', 'Palace', 'Grand Arena', 'Throne Room', 'Fort', 'Crown Court', 'Citadel', 'Majestic Hall', 'Victory Gate', 'Empire Finale'],
  ],
  ultra: [
    ['Monsoon', 'Himalayan', 'Coral', 'Saffron Sunset', 'Tiger', 'Lotus', 'Desert Moon', 'Tea Valley', 'Cloud Forest', 'Ocean'],
    ['Rush', 'Peak', 'Lagoon', 'Trail', 'Roar', 'Cascade', 'Mirage', 'Summit', 'Canopy', 'Storm'],
  ],
  legends: [
    ['Arjuna', 'Ashoka', 'Shivaji', 'Rani Lakshmi', 'Prithviraj', 'Chola', 'Vikramaditya', 'Akbar', 'Krishnadevaraya', 'Chanakya'],
    ['Legend', 'Saga', 'Conquest', 'Valour', 'Glory', 'Odyssey', 'Triumph', 'Epic', 'Destiny', 'Immortal'],
  ],
};

export function worldChampionName(worldId, championshipNumber) {
  const lists = WORLD_NAMES[worldId];
  if (!lists) return null;
  const index = Math.max(0, Number(championshipNumber) - 1);
  return `${lists[0][index % 10]} ${lists[1][Math.floor(index / 10) % 10]}`;
}

// Stacked map layers for a section: each world cycles through its own 10 maps.
export function worldMapStyle(worldId, championshipNumber, layout, baseHeight) {
  if (!WORLD_NAMES[worldId]) return null;
  const start = (Math.max(1, Number(championshipNumber)) - 1) * layout.layers;
  const file = (j, suffix) => `url(${mapContext(`./${worldId}-${((start + j) % 10) + 1}${suffix}.jpg`)})`;
  const urls = Array.from({ length: layout.layers }, (_, j) => file(j, ''));
  return {
    '--pd-map-bg': urls.join(', '),
    '--pd-map-bg-sm': urls.map((_, j) => file(j, '-sm')).join(', '),
    '--pd-map-size': urls.map(() => `auto ${baseHeight}px`).join(', '),
    '--pd-map-pos': urls.map((_, j) => `center bottom ${j * baseHeight}px`).join(', '),
  };
}

const LANDMARKS = {
  india: ['Taj Mahal', 'India Gate', 'Gateway of India', 'Amer Fort', 'Kerala Backwaters', 'Meenakshi Temple', 'Golden Temple', 'City Palace, Udaipur', 'Thiksey Monastery, Ladakh', 'Hampi'],
  mega: ['Taj Mahal', 'Mysore Palace', 'Golden Temple', 'Hawa Mahal', 'Gateway of India', 'Qutub Minar', 'Meenakshi Temple', 'Victoria Memorial', 'Charminar', 'India Gate'],
  ultra: ['Kerala Backwaters', 'Pangong Lake', 'Valley of Flowers', 'Radhanagar Beach', 'Rann of Kutch', 'Munnar Tea Gardens', 'Sundarbans', 'Living Root Bridges', 'Jaisalmer Desert', 'Goa Coast'],
  legends: ['Hampi', 'Konark Sun Temple', 'Khajuraho', 'Ellora Caves', 'Varanasi Ghats', 'Sanchi Stupa', 'Rameswaram', 'Mahabalipuram', 'Chittorgarh Fort', 'Kedarnath'],
};

// Landmark painted on the map layer the player is looking at (null when the map has no landmark).
export function landmarkAt(worldId, mapTheme, championshipNumber, layerIndex, layers) {
  const c = Math.max(1, Number(championshipNumber));
  if (LANDMARKS[worldId]) return LANDMARKS[worldId][((c - 1) * layers + layerIndex) % 10];
  if (!worldId && mapTheme === 'india' && c <= 10) return LANDMARKS.india[c - 1];
  return null;
}

const entryContext = require.context('./assets/entry', false, /\.jpg$/);
const ENTRY_TAGLINES = { mini: 'Festival of Skill', mega: 'Royal Riches Await', ultra: 'Into the Wild', legends: 'Rise of the Legends' };

export function worldEntry(worldId) {
  const key = ENTRY_TAGLINES[worldId] ? worldId : 'mini';
  return {
    key,
    name: `${key.toUpperCase()} WORLD`,
    tagline: ENTRY_TAGLINES[key],
    style: {
      '--pd-entry-bg': `url(${entryContext(`./${key}.jpg`)})`,
      '--pd-entry-bg-sm': `url(${entryContext(`./${key}-sm.jpg`)})`,
    },
  };
}
