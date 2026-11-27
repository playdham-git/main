"""PlayDham Pro skill games: one configurable, server-generated and server-validated engine per family."""
from __future__ import annotations

import random
from collections import deque
from functools import lru_cache

DIFFICULTIES = ["beginner", "intermediate", "advanced", "hard", "expert", "extreme"]
WORLD_RECOMMENDED = {
    "mini": ["beginner", "intermediate", "advanced"],
    "mega": ["intermediate", "advanced", "hard"],
    "ultra": ["advanced", "hard", "expert"],
    "legends": ["hard", "expert", "extreme"],
}

# Field specs drive the admin editor: (key, label, type, options|range, default)
GAMES: dict[str, dict] = {
    "pro_number_sequence": {"label": "Number Sequence Pro", "family": "logic", "fields": [
        ("range_max", "Number range (1 to N)", "select", [20, 25, 30, 40, 50, 60, 70, 80, 90, 100], 25),
        ("mode", "Sequence rule", "select", ["ascending", "descending", "even", "odd", "prime", "multiples", "squares",
                                             "fibonacci", "alternating", "missing", "mixed"], "ascending"),
        ("multiple_of", "Multiples of", "number", [2, 12], 3),
        ("preview_ms", "Numbers disappear after (ms, 0 = never)", "number", [0, 30000], 0),
        ("reshuffle", "Reshuffle grid", "select", ["none", "every", "every_n"], "none"),
        ("reshuffle_n", "Reshuffle after N picks", "number", [2, 20], 5),
        ("distractors", "Wrong numbers count as mistakes", "bool", None, True),
    ]},
    "pro_hanoi": {"label": "Tower of Hanoi Pro", "family": "logic", "fields": [
        ("disks", "Disks", "select", [3, 4, 5, 6, 7, 8, 9], 4),
        ("towers", "Towers", "select", [3, 4], 3),
        ("start", "Starting layout", "select", ["standard", "random"], "standard"),
        ("target", "Destination tower (1-based)", "number", [2, 4], 3),
        ("restricted", "Move rule", "select", ["none", "adjacent"], "none"),
        ("memory_ms", "Memory mode: hide disks after (ms, 0 = off)", "number", [0, 20000], 0),
        ("stages", "Stages (puzzles in a row)", "number", [1, 3], 1),
    ]},
    "pro_ball_sort": {"label": "Ball Sort Pro", "family": "logic", "fields": [
        ("colours", "Colours", "select", [4, 5, 6, 8, 10, 12, 15, 20], 5),
        ("capacity", "Tube capacity", "number", [3, 6], 4),
        ("empty", "Empty tubes", "number", [1, 3], 2),
        ("hidden", "Hidden balls (only top visible)", "bool", None, False),
        ("mixed_capacity", "Empty tubes hold one extra", "bool", None, False),
        ("locked", "Locked tube opens after N moves (0 = none)", "number", [0, 40], 0),
        ("stages", "Puzzles in a row", "number", [1, 3], 1),
    ]},
    "pro_water_sort": {"label": "Water Sort Pro", "family": "logic", "fields": [
        ("colours", "Colours", "number", [4, 20], 5),
        ("capacity", "Bottle capacity", "number", [3, 6], 4),
        ("empty", "Empty bottles", "number", [1, 3], 2),
        ("hidden", "Hidden liquid (only top visible)", "bool", None, False),
        ("mixed_capacity", "Empty bottles hold one extra", "bool", None, False),
        ("locked", "Locked bottle opens after N moves (0 = none)", "number", [0, 40], 0),
        ("stages", "Puzzles in a row", "number", [1, 3], 1),
    ]},
    "pro_slider": {"label": "Sliding Puzzle Pro", "family": "logic", "fields": [
        ("size", "Grid", "select", [3, 4, 5, 6, 7, 8], 3),
        ("variant", "Variation", "select", ["numbers", "reverse", "image", "no_labels"], "numbers"),
    ]},
    "pro_memory_grid": {"label": "Memory Grid Pro", "family": "memory", "fields": [
        ("grid", "Grid size", "number", [3, 10], 4),
        ("cells", "Highlighted cells (round 1)", "number", [2, 40], 4),
        ("step", "Extra cells each round", "number", [0, 5], 1),
        ("rounds", "Rounds", "number", [1, 10], 3),
        ("recall", "Recall", "select", ["any_order", "sequence", "reverse"], "any_order"),
        ("content", "Shown as", "select", ["cells", "numbers", "colours", "symbols"], "cells"),
        ("preview_ms", "Display time (ms)", "number", [500, 10000], 2500),
        ("distractors", "Distractor flashes", "bool", None, False),
    ]},
    "pro_reaction": {"label": "Reaction Pro", "family": "reaction", "fields": [
        ("targets", "Targets", "select", [10, 20, 30, 50, 75, 100], 20),
        ("mode", "Rule", "select", ["tap_all", "go_no_go", "colour", "numbers", "changing"], "tap_all"),
        ("simultaneous", "Targets on screen at once", "number", [1, 4], 1),
        ("lifetime_ms", "Target lifetime (ms)", "number", [300, 3000], 1200),
        ("moving", "Moving targets", "bool", None, False),
        ("shrinking", "Shrinking targets", "bool", None, False),
        ("required_accuracy", "Accuracy to pass (%)", "number", [50, 100], 80),
    ]},
    "pro_maze": {"label": "Maze Pro", "family": "logic", "fields": [
        ("size", "Maze size", "select", [10, 15, 20, 25, 30, 40, 50], 10),
        ("variant", "Variation", "select", ["classic", "fog", "memory", "keys", "checkpoints"], "classic"),
        ("keys", "Keys / checkpoints", "number", [1, 5], 2),
        ("memory_ms", "Memory preview (ms)", "number", [1000, 20000], 5000),
    ]},
}

PRESETS = {
    "pro_number_sequence": [
        {"range_max": 20, "mode": "ascending"}, {"range_max": 30, "mode": "even"},
        {"range_max": 50, "mode": "prime"}, {"range_max": 60, "mode": "multiples", "multiple_of": 7, "reshuffle": "every_n"},
        {"range_max": 80, "mode": "alternating", "preview_ms": 8000}, {"range_max": 100, "mode": "mixed", "reshuffle": "every"},
    ],
    "pro_hanoi": [{"disks": 3}, {"disks": 4}, {"disks": 5, "start": "random"}, {"disks": 6, "towers": 4},
                  {"disks": 7, "restricted": "adjacent"}, {"disks": 9, "towers": 4, "start": "random", "memory_ms": 6000}],
    "pro_ball_sort": [{"colours": 4}, {"colours": 6}, {"colours": 8, "empty": 2}, {"colours": 10, "hidden": True},
                      {"colours": 15, "empty": 2, "hidden": True, "locked": 10}, {"colours": 20, "empty": 2, "hidden": True, "locked": 20}],
    "pro_water_sort": [{"colours": 4}, {"colours": 6}, {"colours": 8}, {"colours": 10, "hidden": True},
                       {"colours": 14, "hidden": True, "locked": 10}, {"colours": 20, "hidden": True, "locked": 20}],
    "pro_slider": [{"size": 3}, {"size": 4}, {"size": 5}, {"size": 6, "variant": "reverse"}, {"size": 7, "variant": "image"}, {"size": 8, "variant": "no_labels"}],
    "pro_memory_grid": [{"grid": 3, "cells": 3}, {"grid": 4, "cells": 5}, {"grid": 5, "cells": 7, "recall": "sequence"},
                        {"grid": 6, "cells": 8, "recall": "reverse", "content": "numbers"},
                        {"grid": 8, "cells": 10, "content": "symbols", "distractors": True, "rounds": 4},
                        {"grid": 10, "cells": 14, "recall": "reverse", "content": "colours", "distractors": True, "rounds": 5, "preview_ms": 2000}],
    "pro_reaction": [{"targets": 10}, {"targets": 20, "lifetime_ms": 1000}, {"targets": 30, "mode": "go_no_go"},
                     {"targets": 50, "mode": "colour", "moving": True}, {"targets": 75, "mode": "numbers", "simultaneous": 3, "shrinking": True},
                     {"targets": 100, "mode": "changing", "simultaneous": 4, "moving": True, "shrinking": True, "lifetime_ms": 700}],
    "pro_maze": [{"size": 10}, {"size": 15}, {"size": 20, "variant": "checkpoints"}, {"size": 25, "variant": "keys"},
                 {"size": 30, "variant": "fog"}, {"size": 50, "variant": "memory", "memory_ms": 8000}],
}


def check_config(game_id: str, config: dict) -> None:
    """Reject admin values players would never actually get."""
    for key, label, kind, allowed, _ in GAMES[game_id]["fields"]:
        value = config.get(key)
        if value in (None, "") or kind == "bool":
            continue
        if kind == "select" and str(value) not in map(str, allowed):
            raise ValueError(f"{label}: {value} is not allowed (choose {', '.join(map(str, allowed))})")
        if kind != "select" and not allowed[0] <= int(value) <= allowed[1]:
            raise ValueError(f"{label} must be between {allowed[0]} and {allowed[1]}")
    if config.get("difficulty") not in (None, "", *DIFFICULTIES):
        raise ValueError(f"Difficulty must be one of {', '.join(DIFFICULTIES)}")


def resolve_config(game_id: str, config: dict | None) -> dict:
    """Defaults <- difficulty preset <- explicit admin values, clamped to each field's allowed range."""
    if game_id not in GAMES:
        raise ValueError("Unknown Pro game")
    config = dict(config or {})
    out = {key: default for key, _, _, _, default in GAMES[game_id]["fields"]}
    difficulty = config.get("difficulty")
    if difficulty in DIFFICULTIES:
        out.update(PRESETS[game_id][DIFFICULTIES.index(difficulty)])
    for key, _, kind, allowed, _ in GAMES[game_id]["fields"]:
        if key not in config or config[key] in (None, ""):
            continue
        value = config[key]
        if kind == "bool":
            out[key] = bool(value)
        elif kind == "select":
            out[key] = value if value in allowed else type(allowed[0])(value) if str(value) in map(str, allowed) else out[key]
        else:
            out[key] = max(allowed[0], min(allowed[1], int(value)))
    for key in ("time_limit_s", "move_limit", "penalty_ms", "max_errors", "difficulty"):
        if config.get(key) not in (None, ""):
            out[key] = config[key] if key == "difficulty" else int(config[key])
    out.setdefault("penalty_ms", 2000)
    out.setdefault("max_errors", 5)
    return out


# ---------- Number sequence ----------
def _is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))


def _rule_numbers(mode: str, n: int, k: int) -> list[int]:
    nums = range(1, n + 1)
    picks = {
        "ascending": list(nums), "descending": list(nums)[::-1],
        "even": [x for x in nums if x % 2 == 0], "odd": [x for x in nums if x % 2],
        "prime": [x for x in nums if _is_prime(x)], "multiples": [x for x in nums if x % k == 0],
        "squares": [x * x for x in range(1, int(n ** 0.5) + 1)],
    }
    if mode == "fibonacci":
        seq, a, b = [], 1, 2
        while a <= n:
            seq.append(a)
            a, b = b, a + b
        return seq
    if mode == "alternating":
        lo, hi, seq = 1, n, []
        while lo <= hi:
            seq.append(lo)
            if hi != lo:
                seq.append(hi)
            lo, hi = lo + 1, hi - 1
        return seq
    return picks[mode]


def _gen_number_sequence(cfg: dict, rng: random.Random) -> tuple[dict, dict]:
    n = int(cfg["range_max"])
    mode = cfg["mode"]
    if mode == "mixed":
        first = [x for x in range(1, n + 1) if x % 2 == 0]
        second = [x for x in range(n, 0, -1) if x % 2]
        expected, rules = first + second, ["Even numbers, lowest to highest", "Then odd numbers, highest to lowest"]
        board = list(range(1, n + 1))
    elif mode == "missing":
        missing = sorted(rng.sample(range(2, n), max(3, n // 10)))
        board = [x for x in range(1, n + 1) if x not in missing]
        pad = sorted(set(missing) | set(rng.sample(board, len(missing))))
        expected, rules = missing, ["Tap the numbers missing from the grid, lowest first"]
        rng.shuffle(board)
        return ({"board": board, "pad": pad, "expected": expected, "cols": _cols(len(board)), "rules": rules, "mode": mode,
                 "preview_ms": cfg["preview_ms"], "reshuffle": "none", "reshuffle_n": 0, "targets": len(expected)},
                {"expected": expected, "distractors": True})
    else:
        expected = _rule_numbers(mode, n, int(cfg["multiple_of"]))
        board = list(range(1, n + 1)) if mode != "squares" else list(range(1, n + 1))
        rules = [{"ascending": "Tap 1 upward in order", "descending": f"Tap {n} downward in order",
                  "even": "Even numbers only, lowest first", "odd": "Odd numbers only, lowest first",
                  "prime": "Prime numbers only, lowest first", "multiples": f"Multiples of {cfg['multiple_of']}, lowest first",
                  "squares": "Perfect squares only, lowest first", "fibonacci": "Fibonacci numbers (1, 2, 3, 5, 8…), lowest first",
                  "alternating": "Alternate lowest and highest: 1, N, 2, N-1…"}[mode]]
    rng.shuffle(board)
    return ({"board": board, "expected": expected, "cols": _cols(len(board)), "rules": rules, "mode": mode, "preview_ms": cfg["preview_ms"],
             "reshuffle": cfg["reshuffle"], "reshuffle_n": cfg["reshuffle_n"], "targets": len(expected),
             "switch_at": len([x for x in range(1, n + 1) if x % 2 == 0]) if mode == "mixed" else None},
            {"expected": expected, "distractors": bool(cfg["distractors"])})


def _cols(count: int) -> int:
    return max(4, min(10, round(count ** 0.5)))


def _check_number_sequence(secret: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    expected = secret["expected"]
    correct = [t for t in taps if t >= 0]
    errors = sum(1 for t in taps if t < 0)
    ok = correct == expected and errors <= cfg["max_errors"]
    return ok, errors * cfg["penalty_ms"], {"errors": errors, "targets": len(expected)}


# ---------- Tower of Hanoi ----------
@lru_cache(maxsize=256)
def _hanoi_optimal(start: tuple, towers: int, target: int, adjacent: bool) -> int:
    goal = tuple([target] * len(start))
    seen, queue = {start: 0}, deque([start])
    while queue:
        state = queue.popleft()
        if state == goal:
            return seen[state]
        tops = {}
        for disk in range(len(state)):  # disk 0 is the smallest
            tops.setdefault(state[disk], disk)
        for src, disk in tops.items():
            for dst in range(towers):
                if dst == src or (adjacent and abs(dst - src) != 1):
                    continue
                if dst in tops and tops[dst] < disk:
                    continue
                nxt = state[:disk] + (dst,) + state[disk + 1:]
                if nxt not in seen:
                    seen[nxt] = seen[state] + 1
                    queue.append(nxt)
    return -1


def _gen_hanoi(cfg: dict, rng: random.Random) -> tuple[dict, dict]:
    towers, disks = int(cfg["towers"]), int(cfg["disks"])
    target = max(1, min(towers - 1, int(cfg["target"]) - 1))
    stages = []
    for _ in range(int(cfg["stages"])):
        if cfg["start"] == "random":
            start = tuple(rng.randrange(towers) for _ in range(disks))
            if all(p == target for p in start):
                start = (0,) * disks
        else:
            start = (0,) * disks
        bfs_ok = towers == 3 or disks <= 8
        optimal = _hanoi_optimal(start, towers, target, cfg["restricted"] == "adjacent") if bfs_ok else None
        stages.append({"start": list(start), "optimal": optimal})
    public = {"towers": towers, "disks": disks, "target": target, "restricted": cfg["restricted"],
              "memory_ms": cfg["memory_ms"], "stages": stages}
    return public, {"stages": stages}


def _check_hanoi(secret: dict, public: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    towers, target, adjacent = public["towers"], public["target"], public["restricted"] == "adjacent"
    moves = 0
    extra = 0
    stage_moves = []
    current = [list(s["start"]) for s in secret["stages"]]
    idx = 0
    for tap in taps:
        if tap == -1:
            continue
        if idx >= len(current):
            return False, 0, {"reason": "extra moves"}
        src, dst = divmod(tap, 10)
        state = current[idx]
        if not (0 <= src < towers and 0 <= dst < towers) or src == dst or (adjacent and abs(src - dst) != 1):
            return False, 0, {"reason": "illegal move"}
        on_src = [d for d in range(len(state)) if state[d] == src]
        on_dst = [d for d in range(len(state)) if state[d] == dst]
        if not on_src or (on_dst and min(on_dst) < min(on_src)):
            return False, 0, {"reason": "illegal move"}
        state[min(on_src)] = dst
        moves += 1
        if all(p == target for p in state):
            optimal = secret["stages"][idx]["optimal"] or moves
            stage_moves.append(moves)
            extra += max(0, moves - optimal)
            moves = 0
            idx += 1
    ok = idx == len(current)
    limit = cfg.get("move_limit")
    if ok and limit and sum(stage_moves) > limit:
        ok = False
    return ok, extra * 500, {"moves": stage_moves, "optimal": [s["optimal"] for s in secret["stages"]]}


# ---------- Ball / water sorting ----------
def _sort_moves(tubes: list[list[int]], caps: list[int], water: bool, locked: set[int]):
    for i, src in enumerate(tubes):
        if not src or i in locked:
            continue
        if len(src) == caps[i] and len(set(src)) == 1:
            continue
        top = src[-1]
        run = 1
        while water and run < len(src) and src[-1 - run] == top:
            run += 1
        for j, dst in enumerate(tubes):
            if i == j or j in locked or len(dst) >= caps[j] or (dst and dst[-1] != top):
                continue
            if not dst and len(set(src)) == 1:
                continue
            yield i, j, (min(run, caps[j] - len(dst)) if water else 1)


def _solvable(tubes, caps, water, limit=120_000) -> bool:
    start = tuple(tuple(t) for t in tubes)
    seen = {start}
    stack = [start]
    while stack and len(seen) < limit:
        state = stack.pop()
        if all(not t or (len(t) == caps[i] and len(set(t)) == 1) for i, t in enumerate(state)):
            return True
        lists = [list(t) for t in state]
        for i, j, count in _sort_moves(lists, caps, water, set()):
            nxt = [list(t) for t in lists]
            for _ in range(count):
                nxt[j].append(nxt[i].pop())
            key = tuple(tuple(t) for t in nxt)
            if key not in seen:
                seen.add(key)
                stack.append(key)
    return False


def _gen_sort(cfg: dict, rng: random.Random, water: bool) -> tuple[dict, dict]:
    stages = []
    for _ in range(int(cfg["stages"])):
        colours, cap, empty = int(cfg["colours"]), int(cfg["capacity"]), int(cfg["empty"])
        for _attempt in range(40):
            pool = [c for c in range(colours) for _ in range(cap)]
            rng.shuffle(pool)
            tubes = [pool[i * cap:(i + 1) * cap] for i in range(colours)] + [[] for _ in range(empty)]
            caps = [cap] * colours + [cap + (1 if cfg["mixed_capacity"] else 0)] * empty
            if any(len(set(t)) == 1 and t for t in tubes[:colours]):
                continue
            if _solvable(tubes, caps, water):
                break
        locked = colours + empty - 1 if cfg["locked"] else None
        stages.append({"tubes": tubes, "caps": caps, "locked": locked, "unlock_after": int(cfg["locked"])})
    public = {"water": water, "hidden": bool(cfg["hidden"]), "stages": stages, "colours": int(cfg["colours"])}
    return public, {"stages": stages}


def _check_sort(secret: dict, public: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    water = public["water"]
    idx, moves, total = 0, 0, 0
    stages = [{"tubes": [list(t) for t in s["tubes"]], "caps": s["caps"], "locked": s["locked"], "unlock": s["unlock_after"]} for s in secret["stages"]]
    for tap in taps:
        if tap == -1:
            continue
        if idx >= len(stages):
            return False, 0, {"reason": "extra moves"}
        st = stages[idx]
        src, dst = divmod(tap, 100)
        locked = {st["locked"]} if st["locked"] is not None and moves < st["unlock"] else set()
        legal = {(i, j): c for i, j, c in _sort_moves(st["tubes"], st["caps"], water, locked)}
        if (src, dst) not in legal:
            return False, 0, {"reason": "illegal move"}
        for _ in range(legal[(src, dst)]):
            st["tubes"][dst].append(st["tubes"][src].pop())
        moves += 1
        total += 1
        if all(not t or (len(t) == st["caps"][i] and len(set(t)) == 1) for i, t in enumerate(st["tubes"])):
            idx += 1
            moves = 0
    ok = idx == len(stages) and (not cfg.get("move_limit") or total <= cfg["move_limit"])
    return ok, 0, {"moves": total}


# ---------- Sliding puzzle ----------
def _gen_slider(cfg: dict, rng: random.Random) -> tuple[dict, dict]:
    n = int(cfg["size"])
    board = list(range(1, n * n)) + [0]
    blank = n * n - 1
    prev = -1
    for _ in range(n * n * 30):
        r, c = divmod(blank, n)
        options = [p for p, ok in ((blank - n, r > 0), (blank + n, r < n - 1), (blank - 1, c > 0), (blank + 1, c < n - 1)) if ok and p != prev]
        nxt = rng.choice(options)
        board[blank], board[nxt] = board[nxt], 0
        prev, blank = blank, nxt
    goal = list(range(1, n * n)) + [0]
    if cfg["variant"] == "reverse":
        goal = list(range(n * n - 1, 0, -1)) + [0]
        mapping = {v: (n * n - v if v else 0) for v in range(n * n)}
        board = [mapping[v] for v in board]
    return {"size": n, "board": board, "goal": goal, "variant": cfg["variant"]}, {"board": board, "goal": goal}


def _check_slider(secret: dict, public: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    n = public["size"]
    board = list(secret["board"])
    for tap in taps:
        blank = board.index(0)
        if not 0 <= tap < n * n or abs(tap // n - blank // n) + abs(tap % n - blank % n) != 1:
            return False, 0, {"reason": "illegal move"}
        board[blank], board[tap] = board[tap], 0
    ok = board == secret["goal"] and (not cfg.get("move_limit") or len(taps) <= cfg["move_limit"])
    return ok, 0, {"moves": len(taps)}


# ---------- Memory grid ----------
def _gen_memory(cfg: dict, rng: random.Random) -> tuple[dict, dict]:
    g = int(cfg["grid"])
    rounds = []
    for r in range(int(cfg["rounds"])):
        count = max(1, min(g * g - 1, int(cfg["cells"]) + r * int(cfg["step"])))
        cells = rng.sample(range(g * g), count)
        decoys = rng.sample([c for c in range(g * g) if c not in cells], min(3, g * g - count)) if cfg["distractors"] else []
        rounds.append({"cells": cells, "decoys": decoys, "labels": [rng.randrange(1, 10) for _ in cells]})
    return ({"grid": g, "recall": cfg["recall"], "content": cfg["content"], "preview_ms": cfg["preview_ms"], "rounds": rounds},
            {"rounds": rounds, "recall": cfg["recall"]})


def _check_memory(secret: dict, public: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    groups, cur = [], []
    for t in taps:
        if t == -1:
            groups.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        groups.append(cur)
    if len(groups) != len(secret["rounds"]):
        return False, 0, {"reason": "rounds"}
    errors = 0
    for rnd, picks in zip(secret["rounds"], groups):
        cells = rnd["cells"]
        target = cells if secret["recall"] == "sequence" else cells[::-1] if secret["recall"] == "reverse" else None
        right = [p for p in picks if p in cells]
        errors += len(picks) - len(right)
        if target is not None and right != target:
            return False, 0, {"reason": "order"}
        if target is None and sorted(right) != sorted(cells):
            return False, 0, {"reason": "missed cells"}
    return errors <= cfg["max_errors"], errors * cfg["penalty_ms"], {"errors": errors}


# ---------- Reaction ----------
COLOURS = ["#ef4444", "#22c55e", "#3b82f6", "#eab308"]


def _gen_reaction(cfg: dict, rng: random.Random) -> tuple[dict, dict]:
    n, mode = int(cfg["targets"]), cfg["mode"]
    targets, t = [], 600
    rule_colour = rng.randrange(4)
    for i in range(n):
        if mode == "changing":
            rule = "colour" if (i // max(1, n // 4)) % 2 else "go_no_go"
        else:
            rule = mode
        colour = rng.randrange(4)
        fake = (rule == "go_no_go" and rng.random() < 0.25) or (rule == "colour" and colour != rule_colour)
        targets.append({"i": i, "x": rng.randint(8, 92), "y": rng.randint(10, 90), "at": t, "colour": colour,
                        "fake": fake, "rule": rule, "number": i + 1, "dx": rng.choice([-1, 1]) * rng.randint(5, 20) if cfg["moving"] else 0})
        t += int(cfg["lifetime_ms"] * 0.9 / max(1, int(cfg["simultaneous"]))) + rng.randint(150, 600)
    return ({"targets": targets, "lifetime_ms": cfg["lifetime_ms"], "shrinking": bool(cfg["shrinking"]),
             "rule_colour": rule_colour, "colours": COLOURS, "mode": mode, "duration_ms": t + cfg["lifetime_ms"]},
            {"targets": targets, "lifetime": cfg["lifetime_ms"]})


def _check_reaction(secret: dict, public: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    targets = secret["targets"]
    hits, wrong, times = set(), 0, []
    for tap in taps:
        if tap < 0:
            wrong += 1
            continue
        i, ms = divmod(tap, 100000)
        if i >= len(targets) or i in hits:
            return False, 0, {"reason": "duplicate"}
        if targets[i]["fake"]:
            wrong += 1
            continue
        if ms < 120 or ms > secret["lifetime"] + 50:
            return False, 0, {"reason": "impossible reaction time", "flag": True}
        hits.add(i)
        times.append(ms)
    real = [t for t in targets if not t["fake"]]
    accuracy = round(100 * max(0, len(hits) - wrong) / max(1, len(real)))
    if len(times) >= 10:
        mean = sum(times) / len(times)
        spread = (sum((x - mean) ** 2 for x in times) / len(times)) ** 0.5
        if spread < 8:
            return False, 0, {"reason": "machine-like timing", "flag": True}
    avg = round(sum(times) / len(times)) if times else 0
    ok = accuracy >= int(cfg["required_accuracy"])
    return ok, (len(real) - len(hits)) * 300 + wrong * cfg["penalty_ms"], {"accuracy": accuracy, "avg_ms": avg,
                                                                        "missed": len(real) - len(hits), "wrong": wrong}


# ---------- Maze ----------
def _gen_maze(cfg: dict, rng: random.Random) -> tuple[dict, dict]:
    n = int(cfg["size"])
    walls = [15] * (n * n)  # bits: 1 up, 2 right, 4 down, 8 left
    seen, stack = {0}, [0]
    while stack:
        cell = stack[-1]
        r, c = divmod(cell, n)
        options = [(nb, b, ob) for nb, ok, b, ob in ((cell - n, r > 0, 1, 4), (cell + 1, c < n - 1, 2, 8),
                                                    (cell + n, r < n - 1, 4, 1), (cell - 1, c > 0, 8, 2)) if ok and nb not in seen]
        if not options:
            stack.pop()
            continue
        nb, b, ob = rng.choice(options)
        walls[cell] &= ~b
        walls[nb] &= ~ob
        seen.add(nb)
        stack.append(nb)
    special = rng.sample(range(1, n * n - 1), int(cfg["keys"])) if cfg["variant"] in ("keys", "checkpoints") else []
    doors = []
    if cfg["variant"] == "keys":
        doors = [n * n - 1]  # the exit is locked until every key is collected
    public = {"size": n, "walls": walls, "variant": cfg["variant"], "items": special, "doors": doors,
              "exit": n * n - 1, "memory_ms": cfg["memory_ms"]}
    return public, {"walls": walls, "items": special}


def _check_maze(secret: dict, public: dict, taps: list[int], cfg: dict) -> tuple[bool, int, dict]:
    n, walls = public["size"], secret["walls"]
    pos, got = 0, set()
    step = {0: (-n, 1), 1: (1, 2), 2: (n, 4), 3: (-1, 8)}
    for d in taps:
        if d not in step or walls[pos] & step[d][1]:
            return False, 0, {"reason": "walked through a wall"}
        pos += step[d][0]
        if pos in secret["items"]:
            got.add(pos)
    ok = pos == n * n - 1 and len(got) == len(secret["items"]) and (not cfg.get("move_limit") or len(taps) <= cfg["move_limit"])
    return ok, 0, {"moves": len(taps)}


GENERATORS = {
    "pro_number_sequence": _gen_number_sequence, "pro_hanoi": _gen_hanoi,
    "pro_ball_sort": lambda c, r: _gen_sort(c, r, False), "pro_water_sort": lambda c, r: _gen_sort(c, r, True),
    "pro_slider": _gen_slider, "pro_memory_grid": _gen_memory, "pro_reaction": _gen_reaction, "pro_maze": _gen_maze,
}
CHECKERS = {
    "pro_number_sequence": lambda s, p, t, c: _check_number_sequence(s, t, c), "pro_hanoi": _check_hanoi,
    "pro_ball_sort": _check_sort, "pro_water_sort": _check_sort, "pro_slider": _check_slider,
    "pro_memory_grid": _check_memory, "pro_reaction": _check_reaction, "pro_maze": _check_maze,
}


def generate(game_id: str, config: dict | None, seed: int | None = None) -> tuple[dict, dict, dict]:
    """Return (resolved config, public puzzle, server-only secret). Each seed is a different but equal puzzle."""
    cfg = resolve_config(game_id, config)
    seed = seed if seed is not None else random.SystemRandom().randrange(1 << 30)
    public, secret = GENERATORS[game_id](cfg, random.Random(seed))
    public.update({"game_id": game_id, "time_limit_s": cfg.get("time_limit_s")})
    return cfg, public, {**secret, "seed": seed}


def validate(game_id: str, cfg: dict, public: dict, secret: dict, taps: list[int]) -> tuple[bool, int, dict]:
    if len(taps) > 20000:
        return False, 0, {"reason": "too many actions"}
    return CHECKERS[game_id](secret, public, list(taps), cfg)


def catalog() -> dict:
    return {
        "difficulties": DIFFICULTIES, "world_recommended": WORLD_RECOMMENDED, "presets": PRESETS,
        "games": [{"id": gid, "label": g["label"], "family": g["family"],
                   "fields": [{"key": k, "label": lab, "type": kind, "options": opts if kind == "select" else None,
                               "range": opts if kind == "number" else None, "default": d} for k, lab, kind, opts, d in g["fields"]]}
                  for gid, g in GAMES.items()],
        "common_fields": [
            {"key": "time_limit_s", "label": "Game time limit (s, blank = none)", "type": "number", "range": [10, 3600]},
            {"key": "move_limit", "label": "Move limit (blank = none)", "type": "number", "range": [1, 5000]},
            {"key": "penalty_ms", "label": "Penalty per mistake (ms)", "type": "number", "range": [0, 30000]},
            {"key": "max_errors", "label": "Mistakes allowed", "type": "number", "range": [0, 100]},
        ],
    }
