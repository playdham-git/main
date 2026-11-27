import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../../../lib/api';
import sliderImage from '../../../world/assets/prize/mega-1-sm.jpg';
import './proGames.css';

const SYMBOLS = ['●', '▲', '■', '★', '◆', '♥', '✚', '☾', '✿', '⬢', '☀', '♣', '♠', '✦', '⬟', '❖', '✱', '⬣', '◉', '☗'];
const PALETTE = ['#ef4444', '#3b82f6', '#22c55e', '#eab308', '#a855f7', '#f97316', '#14b8a6', '#ec4899', '#84cc16', '#6366f1',
  '#0ea5e9', '#78350f', '#f43f5e', '#10b981', '#facc15', '#7c3aed', '#64748b', '#be185d', '#155e75', '#4d7c0f'];

// Official runs get a server puzzle in config.puzzle; practice fetches a fresh unofficial one and is checked by the server.
function useProPuzzle(gameId, config) {
  const [state, setState] = useState(() => (config?.puzzle ? { puzzle: config.puzzle, token: null } : null));
  const [error, setError] = useState('');
  useEffect(() => {
    if (config?.puzzle) return;
    api.post('/pro-games/practice', { game_id: gameId, config: config || {} })
      .then((r) => setState({ puzzle: r.data.puzzle, token: r.data.token }))
      .catch(() => setError('Could not load this game. Please try again.'));
  }, [gameId, config]);
  return { ...(state || {}), error };
}

function ProShell({ gameId, config, onComplete, children }) {
  const { puzzle, token, error } = useProPuzzle(gameId, config);
  const started = useRef(performance.now());
  const [verdict, setVerdict] = useState(null);
  const finish = useCallback(async (taps, clientSolved) => {
    if (!token) { onComplete({ solved: clientSolved, taps }); return; }
    try {
      const r = await api.post('/pro-games/practice/check', { token, taps, duration_ms: Math.round(performance.now() - started.current) });
      setVerdict(r.data);
      onComplete({ solved: r.data.solved, taps, practice: true });
    } catch { onComplete({ solved: false, taps }); }
  }, [token, onComplete]);
  if (error) return <p className="pro-note" data-testid="pro-game-error">{error}</p>;
  if (!puzzle) return <p className="pro-note" data-testid="pro-game-loading">Preparing your puzzle…</p>;
  return (
    <div className="pro-game" data-testid={`pro-game-${gameId}`}>
      {children(puzzle, finish)}
      {verdict && <p className="pro-note" data-testid="pro-practice-verdict">Practice {verdict.solved ? 'solved' : 'not solved'} · score {Math.round(verdict.score_ms / 100) / 10}s</p>}
    </div>
  );
}

function NumberSequence({ puzzle, finish }) {
  const [board, setBoard] = useState(puzzle.board);
  const [step, setStep] = useState(0);
  const [taps, setTaps] = useState([]);
  const [wrong, setWrong] = useState(null);
  const [hidden, setHidden] = useState(false);
  const done = useRef(false);
  useEffect(() => { if (puzzle.preview_ms) { const t = setTimeout(() => setHidden(true), puzzle.preview_ms); return () => clearTimeout(t); } return undefined; }, [puzzle.preview_ms]);
  const pickable = puzzle.pad || board;
  const tap = (n) => {
    if (done.current) return;
    const ok = n === puzzle.expected[step];
    const next = [...taps, ok ? n : -n];
    setTaps(next);
    if (!ok) { setWrong(n); setTimeout(() => setWrong(null), 300); return; }
    const s = step + 1;
    setStep(s);
    if (puzzle.reshuffle === 'every' || (puzzle.reshuffle === 'every_n' && s % puzzle.reshuffle_n === 0)) setBoard((b) => [...b].sort(() => Math.random() - 0.5));
    if (s === puzzle.expected.length) { done.current = true; finish(next, true); }
  };
  const rule = puzzle.switch_at && step >= puzzle.switch_at ? puzzle.rules[1] : puzzle.rules[0];
  return (
    <>
      <p className="pro-rule" data-testid="pro-ns-rule">{rule} · {step}/{puzzle.targets}</p>
      {puzzle.pad && <div className="pro-grid pro-grid-ref" style={{ gridTemplateColumns: `repeat(${puzzle.cols}, 1fr)` }}>{board.map((n) => <span key={n}>{n}</span>)}</div>}
      <div className="pro-grid" style={{ gridTemplateColumns: `repeat(${puzzle.pad ? Math.min(8, puzzle.pad.length) : puzzle.cols}, 1fr)` }}>
        {pickable.map((n) => {
          const used = puzzle.expected.slice(0, step).includes(n);
          return <button key={n} type="button" disabled={used} onClick={() => tap(n)} data-testid={`pro-ns-${n}`}
            className={`pro-cell ${used ? 'is-done' : ''} ${wrong === n ? 'is-wrong' : ''}`}>{hidden && !used ? '' : n}</button>;
        })}
      </div>
    </>
  );
}

function Hanoi({ puzzle, finish }) {
  const [stage, setStage] = useState(0);
  const [pegs, setPegs] = useState(puzzle.stages[0].start);
  const [sel, setSel] = useState(null);
  const [moves, setMoves] = useState([]);
  const [hide, setHide] = useState(false);
  useEffect(() => { if (puzzle.memory_ms) { setHide(false); const t = setTimeout(() => setHide(true), puzzle.memory_ms); return () => clearTimeout(t); } return undefined; }, [puzzle.memory_ms, stage]);
  const top = (t) => pegs.findIndex((p) => p === t);
  const pick = (t) => {
    if (sel === null) { if (top(t) >= 0) setSel(t); return; }
    const d = top(sel); const blocker = top(t);
    const adjOk = puzzle.restricted !== 'adjacent' || Math.abs(t - sel) === 1;
    if (t === sel || !adjOk || (blocker >= 0 && blocker < d)) { setSel(null); return; }
    const next = pegs.map((p, i) => (i === d ? t : p));
    const m = [...moves, sel * 10 + t];
    setPegs(next); setMoves(m); setSel(null);
    if (next.every((p) => p === puzzle.target)) {
      if (stage + 1 < puzzle.stages.length) { setStage(stage + 1); setPegs(puzzle.stages[stage + 1].start); } else finish(m, true);
    }
  };
  const opt = puzzle.stages[stage].optimal;
  return (
    <>
      <p className="pro-rule">Move every disk to tower {puzzle.target + 1}{puzzle.restricted === 'adjacent' ? ' · only between neighbouring towers' : ''} · moves {moves.length}{opt ? ` · best ${opt}` : ''}{puzzle.stages.length > 1 ? ` · stage ${stage + 1}/${puzzle.stages.length}` : ''}</p>
      <div className="pro-hanoi">
        {Array.from({ length: puzzle.towers }, (_, t) => (
          <button key={t} type="button" onClick={() => pick(t)} data-testid={`pro-hanoi-tower-${t}`} className={`pro-tower ${sel === t ? 'is-sel' : ''} ${t === puzzle.target ? 'is-goal' : ''}`}>
            {pegs.map((p, d) => ({ p, d })).filter((x) => x.p === t).sort((a, b) => b.d - a.d).map(({ d }) => (
              <i key={d} style={{ width: `${30 + (70 * (d + 1)) / puzzle.disks}%`, background: hide ? '#94a3b8' : PALETTE[d % 20] }}>{hide ? '' : d + 1}</i>
            ))}
          </button>
        ))}
      </div>
    </>
  );
}

function Sorter({ puzzle, finish }) {
  const [stage, setStage] = useState(0);
  const s = puzzle.stages[stage];
  const [tubes, setTubes] = useState(s.tubes);
  const [seen, setSeen] = useState(() => new Set(s.tubes.map((t, i) => `${i}:${t.length - 1}`)));
  const [sel, setSel] = useState(null);
  const [moves, setMoves] = useState([]);
  const [stageMoves, setStageMoves] = useState(0);
  const locked = s.locked !== null && s.locked !== undefined && stageMoves < s.unlock_after ? s.locked : -1;
  const solved = (ts) => ts.every((t, i) => !t.length || (t.length === s.caps[i] && new Set(t).size === 1));
  const pick = (j) => {
    if (j === locked) return;
    if (sel === null) { if (tubes[j].length) setSel(j); return; }
    const src = tubes[sel]; const dst = tubes[j]; const colour = src[src.length - 1];
    if (j === sel || dst.length >= s.caps[j] || (dst.length && dst[dst.length - 1] !== colour)) { setSel(null); return; }
    let run = 1;
    while (puzzle.water && run < src.length && src[src.length - 1 - run] === colour) run += 1;
    const count = puzzle.water ? Math.min(run, s.caps[j] - dst.length) : 1;
    const next = tubes.map((t) => [...t]);
    for (let k = 0; k < count; k += 1) next[j].push(next[sel].pop());
    const m = [...moves, sel * 100 + j];
    setSeen((old) => new Set([...old, ...next.map((t, i) => `${i}:${t.length - 1}`)]));
    setTubes(next); setMoves(m); setSel(null); setStageMoves((n) => n + 1);
    if (solved(next)) {
      if (stage + 1 < puzzle.stages.length) { const ns = puzzle.stages[stage + 1]; setStage(stage + 1); setTubes(ns.tubes); setStageMoves(0); setSeen(new Set(ns.tubes.map((t, i) => `${i}:${t.length - 1}`))); } else finish(m, true);
    }
  };
  return (
    <>
      <p className="pro-rule">Sort each colour into its own {puzzle.water ? 'bottle' : 'tube'} · moves {moves.length}{puzzle.stages.length > 1 ? ` · puzzle ${stage + 1}/${puzzle.stages.length}` : ''}</p>
      <div className="pro-tubes">
        {tubes.map((t, i) => (
          <button key={i} type="button" onClick={() => pick(i)} data-testid={`pro-tube-${i}`} className={`pro-tube ${puzzle.water ? 'is-water' : ''} ${sel === i ? 'is-sel' : ''} ${i === locked ? 'is-locked' : ''}`} style={{ height: `${s.caps[i] * 30 + 10}px` }}>
            {i === locked && <b className="pro-lock">🔒 {s.unlock_after - stageMoves}</b>}
            {t.map((c, k) => {
              const show = !puzzle.hidden || seen.has(`${i}:${k}`) || k === t.length - 1;
              return <i key={k} style={{ background: show ? PALETTE[c % 20] : '#334155' }}>{show ? SYMBOLS[c % 20] : '?'}</i>;
            })}
          </button>
        ))}
      </div>
    </>
  );
}

function Slider({ puzzle, finish }) {
  const n = puzzle.size;
  const [board, setBoard] = useState(puzzle.board);
  const [moves, setMoves] = useState([]);
  const tap = (i) => {
    const b = board.indexOf(0);
    if (Math.abs(Math.floor(i / n) - Math.floor(b / n)) + Math.abs((i % n) - (b % n)) !== 1) return;
    const next = [...board]; next[b] = next[i]; next[i] = 0;
    const m = [...moves, i];
    setBoard(next); setMoves(m);
    if (next.every((v, k) => v === puzzle.goal[k])) finish(m, true);
  };
  const image = puzzle.variant === 'image';
  return (
    <>
      <p className="pro-rule">{puzzle.variant === 'reverse' ? 'Arrange highest to lowest' : image ? 'Rebuild the picture (numbers help)' : 'Arrange 1 upward'} · moves {moves.length}</p>
      <div className="pro-slider" style={{ gridTemplateColumns: `repeat(${n}, 1fr)` }}>
        {board.map((v, i) => {
          const home = puzzle.goal.indexOf(v);
          const style = image && v ? { backgroundImage: `url(${sliderImage})`, backgroundSize: `${n * 100}% ${n * 100}%`, backgroundPosition: `${((home % n) / (n - 1)) * 100}% ${(Math.floor(home / n) / (n - 1)) * 100}%` } : undefined;
          return <button key={i} type="button" onClick={() => tap(i)} data-testid={`pro-slider-${i}`} className={`pro-tile ${v ? '' : 'is-blank'}`} style={style}>{v && puzzle.variant !== 'no_labels' ? <span>{v}</span> : ''}</button>;
        })}
      </div>
    </>
  );
}

function MemoryGrid({ puzzle, finish }) {
  const [round, setRound] = useState(0);
  const [phase, setPhase] = useState('show');
  const [picks, setPicks] = useState([]);
  const [all, setAll] = useState([]);
  const r = puzzle.rounds[round];
  useEffect(() => { setPhase('show'); setPicks([]); const t = setTimeout(() => setPhase('recall'), puzzle.preview_ms); return () => clearTimeout(t); }, [round, puzzle.preview_ms]);
  const label = (k) => (puzzle.content === 'numbers' ? r.labels[k] : puzzle.content === 'symbols' ? SYMBOLS[k % 20] : puzzle.recall !== 'any_order' ? k + 1 : '');
  const tap = (c) => {
    if (phase !== 'recall' || picks.includes(c)) return;
    const p = [...picks, c];
    setPicks(p);
    if (p.filter((x) => r.cells.includes(x)).length === r.cells.length || p.length >= r.cells.length + 5) {
      const total = [...all, ...p, -1];
      setAll(total);
      if (round + 1 < puzzle.rounds.length) setRound(round + 1); else finish(total, true);
    }
  };
  const g = puzzle.grid;
  return (
    <>
      <p className="pro-rule">Round {round + 1}/{puzzle.rounds.length} · {phase === 'show' ? 'Remember the highlighted cells' : `Tap them${puzzle.recall === 'sequence' ? ' in the same order' : puzzle.recall === 'reverse' ? ' in reverse order' : ''}`}</p>
      <div className="pro-grid" style={{ gridTemplateColumns: `repeat(${g}, 1fr)` }}>
        {Array.from({ length: g * g }, (_, c) => {
          const k = r.cells.indexOf(c);
          const lit = phase === 'show' && k >= 0;
          const decoy = phase === 'show' && r.decoys.includes(c);
          return <button key={c} type="button" onClick={() => tap(c)} data-testid={`pro-mem-${c}`} className={`pro-cell ${lit ? 'is-lit' : ''} ${decoy ? 'is-decoy' : ''} ${picks.includes(c) ? (k >= 0 ? 'is-done' : 'is-wrong') : ''}`}
            style={lit && puzzle.content === 'colours' ? { background: PALETTE[k % 20] } : undefined}>{lit ? label(k) : ''}</button>;
        })}
      </div>
    </>
  );
}

function Reaction({ puzzle, finish }) {
  const [now, setNow] = useState(-1);
  const t0 = useRef(0);
  const taps = useRef([]);
  const hit = useRef(new Set());
  useEffect(() => {
    if (now < 0) return undefined;
    let raf;
    const loop = () => { const t = performance.now() - t0.current; setNow(t); if (t < puzzle.duration_ms) raf = requestAnimationFrame(loop); else finish(taps.current, true); };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [now < 0]); // eslint-disable-line react-hooks/exhaustive-deps
  if (now < 0) return <button type="button" className="pro-start" data-testid="pro-reaction-start" onClick={() => { t0.current = performance.now(); setNow(0); }}>Start</button>;
  const live = puzzle.targets.filter((t) => now >= t.at && now <= t.at + puzzle.lifetime_ms && !hit.current.has(t.i));
  const ruleText = (t) => (t.rule === 'go_no_go' ? 'Tap green circles, never red crosses' : t.rule === 'colour' ? `Tap only ${['red', 'green', 'blue', 'yellow'][puzzle.rule_colour]} targets` : t.rule === 'numbers' ? 'Tap every target' : 'Tap every target');
  const tap = (t, e) => {
    e.stopPropagation();
    hit.current.add(t.i);
    if (t.fake) taps.current.push(-(t.i + 1)); else taps.current.push(t.i * 100000 + Math.round(now - t.at));
  };
  return (
    <>
      <p className="pro-rule" data-testid="pro-reaction-rule">{live[0] ? ruleText(live[0]) : 'Get ready…'} · {hit.current.size}/{puzzle.targets.length}</p>
      <div className="pro-arena">
        {live.map((t) => {
          const age = (now - t.at) / puzzle.lifetime_ms;
          const size = puzzle.shrinking ? 64 - age * 34 : 56;
          const fakeGo = t.rule === 'go_no_go' && t.fake;
          return <button key={t.i} type="button" onPointerDown={(e) => tap(t, e)} data-testid={`pro-target-${t.i}`} className={`pro-target ${fakeGo ? 'is-fake' : ''}`}
            style={{ left: `${Math.min(92, Math.max(4, t.x + t.dx * age))}%`, top: `${t.y}%`, width: size, height: size, background: t.rule === 'go_no_go' ? (t.fake ? '#ef4444' : '#22c55e') : puzzle.colours[t.colour] }}>
            {fakeGo ? '✕' : t.rule === 'numbers' ? t.number : ''}</button>;
        })}
      </div>
    </>
  );
}

function Maze({ puzzle, finish }) {
  const n = puzzle.size;
  const [pos, setPos] = useState(0);
  const [moves, setMoves] = useState([]);
  const [got, setGot] = useState(new Set());
  const [hideWalls, setHideWalls] = useState(false);
  useEffect(() => { if (puzzle.variant === 'memory') { const t = setTimeout(() => setHideWalls(true), puzzle.memory_ms); return () => clearTimeout(t); } return undefined; }, [puzzle]);
  const step = useMemo(() => ({ 0: [-n, 1], 1: [1, 2], 2: [n, 4], 3: [-1, 8] }), [n]);
  const move = useCallback((d) => {
    if (puzzle.walls[pos] & step[d][1]) return;
    const q = pos + step[d][0];
    if (q === puzzle.exit && puzzle.variant === 'keys' && got.size < puzzle.items.length) return;
    const m = [...moves, d];
    const g = puzzle.items.includes(q) ? new Set([...got, q]) : got;
    setMoves(m); setGot(g);
    if (q === puzzle.exit && g.size === puzzle.items.length) { setPos(q); finish(m, true); return; }
    setPos(q);
  }, [puzzle, step, moves, got, finish, pos]);
  useEffect(() => {
    const key = (e) => { const d = { ArrowUp: 0, ArrowRight: 1, ArrowDown: 2, ArrowLeft: 3 }[e.key]; if (d !== undefined) { e.preventDefault(); move(d); } };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, [move]);
  const cell = Math.max(6, Math.min(28, Math.floor(340 / n)));
  const pr = Math.floor(pos / n); const pc = pos % n;
  return (
    <>
      <p className="pro-rule">Reach the flag{puzzle.items.length ? ` · ${puzzle.variant === 'keys' ? 'collect every key first' : 'visit every checkpoint'} (${got.size}/${puzzle.items.length})` : ''} · moves {moves.length}</p>
      <div className="pro-maze" style={{ gridTemplateColumns: `repeat(${n}, ${cell}px)` }} data-testid="pro-maze-board">
        {puzzle.walls.map((w, i) => {
          const r = Math.floor(i / n); const c = i % n;
          const fog = puzzle.variant === 'fog' && Math.abs(r - pr) + Math.abs(c - pc) > 3;
          const showWalls = !hideWalls && !fog;
          const b = (bit) => (showWalls && w & bit ? '2px solid #e2e8f0' : '2px solid transparent');
          return <span key={i} style={{ width: cell, height: cell, borderTop: b(1), borderRight: b(2), borderBottom: b(4), borderLeft: b(8), background: fog ? '#020617' : undefined }}>
            {i === pos ? '●' : i === puzzle.exit ? '⚑' : puzzle.items.includes(i) && !got.has(i) && !fog ? (puzzle.variant === 'keys' ? '⚷' : '◎') : ''}</span>;
        })}
      </div>
      <div className="pro-pad">{['↑', '→', '↓', '←'].map((a, d) => <button key={a} type="button" onClick={() => move(d)} data-testid={`pro-maze-${d}`} className={`pro-pad-${d}`}>{a}</button>)}</div>
    </>
  );
}

const BOARDS = { pro_number_sequence: NumberSequence, pro_hanoi: Hanoi, pro_ball_sort: Sorter, pro_water_sort: Sorter, pro_slider: Slider, pro_memory_grid: MemoryGrid, pro_reaction: Reaction, pro_maze: Maze };

export function ProGame({ gameId, config, onComplete }) {
  const Board = BOARDS[gameId];
  return <ProShell gameId={gameId} config={config} onComplete={onComplete}>{(puzzle, finish) => <Board puzzle={puzzle} finish={finish} />}</ProShell>;
}

export const PRO_GAME_IDS = Object.keys(BOARDS);
