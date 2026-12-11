"""Sudoku Blitz: fast bitmask Sudoku solver.

Reads every puzzle from the single *.in file in the input directory and writes
the solved grids to <id>.out in the output directory.

Algorithm: candidate bitmasks per cell + constraint propagation
(naked singles, hidden singles on dirty units, locked candidates at the root)
+ depth-first search with minimum-remaining-values branching.
"""

import os
import sys

FULL = 511

ROWS = tuple(tuple(range(r * 9, r * 9 + 9)) for r in range(9))
COLS = tuple(tuple(range(c, 81, 9)) for c in range(9))
BOXES = tuple(tuple(3 * (br * 9 + bc) + dr * 9 + dc for dr in range(3) for dc in range(3))
               for br in range(3) for bc in range(3))
UNITS = ROWS + COLS + BOXES

ROW_OF = tuple(i // 9 for i in range(81))
COL_OF = tuple(i % 9 for i in range(81))
BOX_OF = tuple((i // 9 // 3) * 3 + (i % 9) // 3 for i in range(81))

PEERS = []
for _i in range(81):
    _r, _c, _b = ROW_OF[_i], COL_OF[_i], BOX_OF[_i]
    PEERS.append(tuple(_j for _j in range(81)
                       if _j != _i and (ROW_OF[_j] == _r or COL_OF[_j] == _c or BOX_OF[_j] == _b)))
PEERS = tuple(PEERS)

# Bitmask of the 27 units a cell belongs to (row 0-8, column 9-17, box 18-26).
DIRTY = tuple((1 << ROW_OF[i]) | (1 << (9 + COL_OF[i])) | (1 << (18 + BOX_OF[i]))
              for i in range(81))
ALL_DIRTY = (1 << 27) - 1

SINGLE = bytearray(512)
for _d in range(9):
    SINGLE[1 << _d] = 1

DIGS = (1, 2, 4, 8, 16, 32, 64, 128, 256, 0)
TBL = bytes.maketrans(b'123456789.', bytes((0, 1, 2, 3, 4, 5, 6, 7, 8, 9)))
DIGIT_OF = [0] * 512
for _d in range(9):
    DIGIT_OF[1 << _d] = _d + 1

# Search tuning (measured on the example batches and random sets).
HIDDEN_DEPTH = 99      # hidden singles: every depth
LOCKED_DEPTH = 0       # locked candidates: root only


def solve_line(puzzle):
    """Solve one 81-character puzzle; returns the 81-character solution."""
    if '.' not in puzzle:
        return puzzle
    vals = list(map(DIGS.__getitem__, puzzle.encode('ascii').translate(TBL)))
    g = vals
    cand = [FULL] * 81
    for i in range(81):
        if vals[i]:
            cand[i] = 0
    for i in range(81):
        v = vals[i]
        if v:
            for p in PEERS[i]:
                cand[p] &= ~v
    empties = 0
    ecd = []
    queue = []
    for i in range(81):
        if not g[i]:
            empties += 1
            ecd.append(i)
            m = cand[i]
            if m and SINGLE[m]:
                queue.append(i)
    res = _search(g, cand, empties, queue, ecd, ALL_DIRTY, 0)
    return ''.join(map(str, (DIGIT_OF[x] for x in res)))


def _search(g, cand, empties, queue, ecd, dirty, depth):
    P = PEERS
    S = SINGLE
    U = UNITS
    D = DIRTY
    RO = ROW_OF
    CO = COL_OF
    BO = BOX_OF
    while True:
        # ---- naked singles (work queue) ----
        while queue:
            i = queue.pop()
            m = cand[i]
            if not m or m & (m - 1):
                continue
            g[i] = m
            cand[i] = 0
            empties -= 1
            ecd.remove(i)
            dirty |= D[i]
            for p in P[i]:
                pm = cand[p]
                if pm & m:
                    nm = pm ^ m
                    if not nm:
                        return None
                    cand[p] = nm
                    if S[nm]:
                        queue.append(p)
        if not empties:
            return g
        # ---- hidden singles on the first dirty unit ----
        # A unit is dirty when a cell in it was just solved. For that unit,
        # `once` = digits placeable somewhere in it, `twice` = digits placeable
        # in at least two of its cells, so once & ~twice are digits with exactly
        # one home: pin that cell to the digit and let the queue propagate it.
        if dirty and depth <= HIDDEN_DEPTH:
            b = dirty & -dirty
            dirty ^= b
            u = b.bit_length() - 1
            c0, c1, c2, c3, c4, c5, c6, c7, c8 = U[u]
            m = cand[c0]; once = m; twice = 0
            m = cand[c1]; twice |= once & m; once |= m
            m = cand[c2]; twice |= once & m; once |= m
            m = cand[c3]; twice |= once & m; once |= m
            m = cand[c4]; twice |= once & m; once |= m
            m = cand[c5]; twice |= once & m; once |= m
            m = cand[c6]; twice |= once & m; once |= m
            m = cand[c7]; twice |= once & m; once |= m
            m = cand[c8]; twice |= once & m; once |= m
            s = once & ~twice
            if s:
                i = c0
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c1
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c2
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c3
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c4
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c5
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c6
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c7
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
                i = c8
                m = cand[i]
                if m & s:
                    cand[i] = m & s & -(m & s)
                    queue.append(i)
            continue
        # ---- locked candidates (expensive: only when nothing else fired) ----
        if not dirty and depth <= LOCKED_DEPTH:
            changed = False
            for b in range(9):
                r0 = r1 = r2 = c0 = c1 = c2 = 0
                for i in U[18 + b]:
                    m = cand[i]
                    if not m:
                        continue
                    rr = RO[i] % 3
                    cc = CO[i] % 3
                    if rr == 0:
                        r0 |= m
                    elif rr == 1:
                        r1 |= m
                    else:
                        r2 |= m
                    if cc == 0:
                        c0 |= m
                    elif cc == 1:
                        c1 |= m
                    else:
                        c2 |= m
                for k, grp, o1, o2 in ((0, r0, r1, r2), (1, r1, r0, r2), (2, r2, r0, r1)):
                    conf = grp & ~(o1 | o2)
                    if conf:
                        row = (b // 3) * 3 + k
                        for i in ROWS[row]:
                            if BO[i] != b:
                                m = cand[i]
                                if m & conf:
                                    nm = m & ~conf
                                    if not nm:
                                        return None
                                    cand[i] = nm
                                    if S[nm]:
                                        queue.append(i)
                                    changed = True
                for k, grp, o1, o2 in ((0, c0, c1, c2), (1, c1, c0, c2), (2, c2, c0, c1)):
                    conf = grp & ~(o1 | o2)
                    if conf:
                        col = (b % 3) * 3 + k
                        for i in COLS[col]:
                            if BO[i] != b:
                                m = cand[i]
                                if m & conf:
                                    nm = m & ~conf
                                    if not nm:
                                        return None
                                    cand[i] = nm
                                    if S[nm]:
                                        queue.append(i)
                                    changed = True
            for r in range(9):
                g0 = g1 = g2 = 0
                for i in ROWS[r]:
                    m = cand[i]
                    k = CO[i] // 3
                    if k == 0:
                        g0 |= m
                    elif k == 1:
                        g1 |= m
                    else:
                        g2 |= m
                for k, grp, o1, o2 in ((0, g0, g1, g2), (1, g1, g0, g2), (2, g2, g0, g1)):
                    conf = grp & ~(o1 | o2)
                    if conf:
                        box = (r // 3) * 3 + k
                        for i in BOXES[box]:
                            if RO[i] != r:
                                m = cand[i]
                                if m & conf:
                                    nm = m & ~conf
                                    if not nm:
                                        return None
                                    cand[i] = nm
                                    if S[nm]:
                                        queue.append(i)
                                    changed = True
            for c in range(9):
                g0 = g1 = g2 = 0
                for i in COLS[c]:
                    m = cand[i]
                    k = RO[i] // 3
                    if k == 0:
                        g0 |= m
                    elif k == 1:
                        g1 |= m
                    else:
                        g2 |= m
                for k, grp, o1, o2 in ((0, g0, g1, g2), (1, g1, g0, g2), (2, g2, g0, g1)):
                    conf = grp & ~(o1 | o2)
                    if conf:
                        box = k * 3 + (c // 3)
                        for i in BOXES[box]:
                            if CO[i] != c:
                                m = cand[i]
                                if m & conf:
                                    nm = m & ~conf
                                    if not nm:
                                        return None
                                    cand[i] = nm
                                    if S[nm]:
                                        queue.append(i)
                                    changed = True
            if changed:
                dirty |= ALL_DIRTY
                continue
        # ---- branch on the minimum-remaining-values cell ----
        bi = -1
        best = 10
        for i in ecd:
            m = cand[i]
            n = m.bit_count()
            if n < best:
                best = n
                bi = i
                if n == 2:
                    break
        bits = []
        m = cand[bi]
        while m:
            bit = m & -m
            m ^= bit
            bits.append(bit)
        if len(bits) > 1:
            # least-constraining digit first (measured fastest on hard batches)
            branch_peers = P[bi]
            bits.sort(key=lambda bit: sum(1 for p in branch_peers if cand[p] & bit))
        for bit in bits:
            c2 = cand.copy()
            g2 = g.copy()
            e2 = ecd.copy()
            c2[bi] = bit
            r = _search(g2, c2, empties, [bi], e2, dirty, depth + 1)
            if r:
                return r
        return None


def main():
    ind = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    outd = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = None
    for entry in os.listdir(ind):
        if entry.endswith('.in'):
            name = entry
            break
    with open(os.path.join(ind, name), 'rb') as f:
        data = f.read()
    toks = data.split()
    n = int(toks[0])
    cache = {}
    out = []
    for k in range(n):
        line = toks[1 + k].decode('ascii')
        sol = cache.get(line)
        if sol is None:
            sol = solve_line(line)
            cache[line] = sol
        out.append(sol)
    with open(os.path.join(outd, name[:-3] + '.out'), 'w', newline='\n') as f:
        f.write('\n'.join(out) + '\n')
    return len(out)


if __name__ == '__main__':
    main()
