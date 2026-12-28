"""Exact stock propagation through a disjoint flexible charging window."""

from fractions import Fraction as Q
from itertools import combinations
from typing import NamedTuple


ZERO = Q(0)


class Piece(NamedTuple):
    lo: Q
    hi: Q
    slope: Q
    offset: Q

    def at(self, energy):
        return self.slope * energy + self.offset


def increment(net, cap, rate, eta):
    return eta * min(rate, max(ZERO, -net)) - max(ZERO, net - cap) / eta


def options(background, ev_rate, cap, rate, eta):
    high = min(ev_rate, cap + rate - background)
    if high < 0:
        return []
    knots = sorted({ZERO, high} | {
        x for x in (-rate - background, -background, cap - background) if 0 < x < high
    })
    if len(knots) == 1:
        return [Piece(ZERO, ZERO, ZERO, increment(background, cap, rate, eta))]
    values = [increment(background + e, cap, rate, eta) for e in knots]
    pieces = []
    for a, b, u, v in zip(knots, knots[1:], values, values[1:]):
        m = (v - u) / (b - a)
        pieces.append(Piece(a, b, m, u - m * a))
    return pieces


def admissible(piece, capacity, maximum):
    lo, hi, m, b = piece
    hi = min(hi, maximum)
    if lo > hi or piece.at(lo) < 0:
        return []
    if m > 0:
        raise ValueError("nonincreasing stock frontier")
    if m == 0:
        return [Piece(lo, hi, ZERO, min(b, capacity))]
    hi = min(hi, -b / m)
    bound = (capacity - b) / m
    if hi <= bound:
        return [Piece(lo, hi, ZERO, capacity)]
    if bound <= lo:
        return [Piece(lo, hi, m, b)]
    return [Piece(lo, bound, ZERO, capacity), Piece(bound, hi, m, b)]


def at(pieces, x):
    return max((p.at(x) for p in pieces if p.lo <= x <= p.hi), default=None)


def upper_envelope(pieces):
    pieces = sorted(set(pieces))
    cuts = {x for p in pieces for x in (p.lo, p.hi)}
    for a, b in combinations(pieces, 2):
        if a.slope != b.slope:
            cross = (b.offset - a.offset) / (a.slope - b.slope)
            if max(a.lo, b.lo) < cross < min(a.hi, b.hi):
                cuts.add(cross)
    grid = sorted(cuts)
    frontier = []
    for a, b in zip(grid, grid[1:]):
        middle = (a + b) / 2
        viable = [p for p in pieces if p.lo <= middle <= p.hi]
        if not viable:
            continue
        win = max(viable, key=lambda p: p.at(middle))
        line = Piece(a, b, win.slope, win.offset)
        if frontier and frontier[-1].hi == a and frontier[-1][2:] == line[2:]:
            line = Piece(frontier.pop().lo, b, win.slope, win.offset)
        frontier.append(line)
    for x in grid:
        y, interpolated = at(pieces, x), at(frontier, x)
        if y is not None and (interpolated is None or interpolated < y):
            frontier.append(Piece(x, x, ZERO, y))
    return frontier


def advance(front, delta, capacity, maximum):
    pieces = []
    for a in front:
        for b in delta:
            for w in {a.lo, a.hi}:
                edge = Piece(w + b.lo, w + b.hi, b.slope, a.at(w) + b.offset - b.slope * w)
                pieces.extend(admissible(edge, capacity, maximum))
            for e in {b.lo, b.hi}:
                edge = Piece(e + a.lo, e + a.hi, a.slope, b.at(e) + a.offset - a.slope * e)
                pieces.extend(admissible(edge, capacity, maximum))
    return upper_envelope(pieces)


def back_substitute(front, delta, spent, stock, capacity):
    # Solving the one-dimensional intersection independently recovers a real edge.
    choices = []
    for a in front:
        for b in delta:
            lo, hi = max(b.lo, spent - a.hi), min(b.hi, spent - a.lo)
            if lo <= hi:
                e = hi if b.slope > a.slope else lo
                old = a.at(spent - e)
                raw = old + b.at(e)
                if raw >= 0 and min(capacity, raw) == stock:
                    choices.append(e)
    if not choices:
        raise ValueError("attaining EV action absent")
    return min(choices)


def session(background, energy, ev_rate, initial, cap, capacity, rate, eta, witness):
    layers = [([Piece(ZERO, ZERO, ZERO, initial)], None)]
    for net in background:
        delta = options(net, ev_rate, cap, rate, eta)
        layers.append((advance(layers[-1][0], delta, capacity, energy), delta))
        if not layers[-1][0]:
            return None, None
    stock = at(layers[-1][0], energy)
    if stock is None or not witness:
        return stock, None
    result, spent, goal = [], energy, stock
    for i in range(len(layers) - 1, 0, -1):
        previous = layers[i - 1][0]
        e = back_substitute(previous, layers[i][1], spent, goal, capacity)
        result.append(e)
        spent -= e
        goal = at(previous, spent)
    if spent != 0 or goal != initial:
        raise ValueError("session witness reaches its start state")
    return stock, result[::-1]
