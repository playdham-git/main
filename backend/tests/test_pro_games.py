from collections import deque

from services import pro_games as P


def test_every_game_and_difficulty_generates():
    for game_id in P.GAMES:
        for difficulty in P.DIFFICULTIES:
            cfg, public, secret = P.generate(game_id, {"difficulty": difficulty}, seed=5)
            assert public["game_id"] == game_id and "seed" in secret


def test_number_sequence_modes_and_mistakes():
    for mode in ["ascending", "descending", "even", "odd", "prime", "multiples", "squares", "fibonacci", "alternating", "missing", "mixed"]:
        cfg, pub, sec = P.generate("pro_number_sequence", {"range_max": 100, "mode": mode}, seed=2)
        assert P.validate("pro_number_sequence", cfg, pub, sec, sec["expected"])[0], mode
    cfg, pub, sec = P.generate("pro_number_sequence", {"range_max": 100, "mode": "prime"}, seed=2)
    assert len(pub["board"]) == 100 and sec["expected"][:4] == [2, 3, 5, 7]
    ok, penalty, _ = P.validate("pro_number_sequence", cfg, pub, sec, [-4] + sec["expected"])
    assert ok and penalty == cfg["penalty_ms"]
    assert not P.validate("pro_number_sequence", cfg, pub, sec, sec["expected"][::-1])[0]


def _hanoi_path(start, towers, target):
    goal = tuple([target] * len(start))
    prev, q = {tuple(start): None}, deque([tuple(start)])
    while q:
        s = q.popleft()
        if s == goal:
            break
        tops = {}
        for d, p in enumerate(s):
            tops.setdefault(p, d)
        for src, d in tops.items():
            for dst in range(towers):
                if dst != src and not (dst in tops and tops[dst] < d):
                    n = s[:d] + (dst,) + s[d + 1:]
                    if n not in prev:
                        prev[n] = (s, src * 10 + dst)
                        q.append(n)
    moves, s = [], goal
    while prev[s]:
        s, m = prev[s]
        moves.append(m)
    return moves[::-1]


def test_hanoi_optimal_counts_and_replay():
    for disks, best in [(3, 7), (4, 15), (5, 31), (6, 63), (7, 127), (8, 255), (9, 511)]:
        _, pub, _ = P.generate("pro_hanoi", {"disks": disks}, seed=1)
        assert pub["stages"][0]["optimal"] == best
    cfg, pub, sec = P.generate("pro_hanoi", {"disks": 5, "start": "random", "towers": 4}, seed=9)
    path = _hanoi_path(pub["stages"][0]["start"], 4, pub["target"])
    ok, penalty, detail = P.validate("pro_hanoi", cfg, pub, sec, path)
    assert ok and penalty == 0 and detail["moves"] == [pub["stages"][0]["optimal"]]
    assert not P.validate("pro_hanoi", cfg, pub, sec, [1, 1])[0]


def _sort_path(stage, water):
    caps = stage["caps"]
    start = tuple(tuple(t) for t in stage["tubes"])
    prev, stack = {start: None}, [start]
    while stack:
        s = stack.pop()
        if all(not t or (len(t) == caps[i] and len(set(t)) == 1) for i, t in enumerate(s)):
            moves = []
            while prev[s]:
                s, m = prev[s]
                moves.append(m)
            return moves[::-1]
        lists = [list(t) for t in s]
        for i, j, c in P._sort_moves(lists, caps, water, set()):
            n = [list(t) for t in lists]
            for _ in range(c):
                n[j].append(n[i].pop())
            k = tuple(tuple(t) for t in n)
            if k not in prev:
                prev[k] = (s, i * 100 + j)
                stack.append(k)
    return None


def test_ball_and_water_sort_are_solvable_and_replay():
    for game_id, water in (("pro_ball_sort", False), ("pro_water_sort", True)):
        for colours in (4, 8, 12):
            cfg, pub, sec = P.generate(game_id, {"colours": colours}, seed=3)
            path = _sort_path(pub["stages"][0], water)
            assert path is not None
            assert P.validate(game_id, cfg, pub, sec, path)[0]


def test_memory_maze_slider_reaction_validation():
    cfg, pub, sec = P.generate("pro_memory_grid", {"rounds": 2, "recall": "reverse"}, seed=4)
    taps = [c for r in sec["rounds"] for c in (r["cells"][::-1] + [-1])]
    assert P.validate("pro_memory_grid", cfg, pub, sec, taps)[0]
    cfg, pub, sec = P.generate("pro_maze", {"size": 10}, seed=4)
    assert not P.validate("pro_maze", cfg, pub, sec, [3])[0]  # wall on the left edge
    cfg, pub, sec = P.generate("pro_slider", {"size": 3}, seed=4)
    assert not P.validate("pro_slider", cfg, pub, sec, [])[0]
    cfg, pub, sec = P.generate("pro_reaction", {"targets": 20}, seed=4)
    real = [t for t in sec["targets"] if not t["fake"]]
    human = [t["i"] * 100000 + 250 + (t["i"] * 37) % 120 for t in real]
    assert P.validate("pro_reaction", cfg, pub, sec, human)[0]
    bot = [t["i"] * 100000 + 200 for t in real]
    assert not P.validate("pro_reaction", cfg, pub, sec, bot)[0]  # machine-like identical timings
    too_fast = [t["i"] * 100000 + 60 for t in real]
    assert not P.validate("pro_reaction", cfg, pub, sec, too_fast)[0]
