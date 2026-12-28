"""Exact causal stock bands with known block energies and online PV observations."""

from fractions import Fraction as Q
from typing import NamedTuple


class Block(NamedTuple):
    count: int
    total: int
    low: int
    high: int
    target: int


class Future(NamedTuple):
    total: int
    prefix: int
    depletion: int


EMPTY = Future(0,0,0)


def increment(power,target,cap,grid):
    difference = power-target
    return difference*grid.efficiency_den if difference<0 else min(difference,cap)*grid.efficiency_num


def extreme(total,lo,hi,count):
    # Store at most three distinct powers instead of materializing a tape.
    if lo==hi:
        return ((lo,count),)
    full,left = divmod(total-count*lo,hi-lo)
    return ((lo,count-full-bool(left)),(lo+left,int(bool(left))),(hi,full))


def remaining(block,n,total,later,cap,grid):
    if not n:
        return later
    change = prefix = 0
    for power,qty in extreme(total,block.low,block.high,n):
        a = increment(power,block.target,cap,grid)*qty
        change += a
        prefix += min(0,a)
    depletion = max(0,n*block.target-total)*grid.efficiency_den
    return Future(change+later.total,max(-prefix,later.prefix-change),depletion+later.depletion)


def suffixes(blocks,cap,grid):
    out = [EMPTY]
    for b in reversed(blocks):
        out.append(remaining(b,b.count,b.total,out[-1],cap,grid))
    return list(reversed(out))


def critical_states(blocks,tails,cap,grid):
    """Max over remaining sum at each slot of each block."""
    for i,b in enumerate(blocks):
        later = tails[i+1]
        for n in range(b.count,0,-1):
            seen = b.count-n
            left = max(n*b.low,b.total-seen*b.high)
            right = min(n*b.high,b.total-seen*b.low)
            total = min(right,max(left,n*b.target))
            future = remaining(b,n,total,later,cap,grid)
            yield (i,n,total,left,right),future


def certificate(blocks,cap,capacity,old_band,grid):
    tails = suffixes(blocks,cap,grid)
    weakest = highest = None
    for state,f in critical_states(blocks,tails,cap,grid):
        gain = f.total+f.depletion
        opening = f.prefix-f.depletion
        if weakest is None or gain<weakest[0]:
            weakest = gain,state,f
        if highest is None or opening>highest[0]:
            highest = opening,state,f
    gain,worst_state,worst_future = weakest
    edge,tight_state,tight_future = highest
    lo,hi = max(old_band[0],edge),old_band[1]
    flags = (["conflicting_continuations"] if gain<0 else [])+(
             ["causal_opening_band_empty"] if lo>hi else [])
    if not 0<=old_band[0]<=old_band[1]<=capacity:
        raise ValueError("The inherited noncausal band must be feasible")
    return tails,(lo,hi),flags,(gain,worst_state,worst_future),(edge,tight_state,tight_future)


def replay(blocks,powers,tails,opening,capacity,cap,grid):
    """Choose minimum charge from the remaining summary after each observation."""
    stock = low = high = opening
    withdrawn = added = curtailment = 0
    tape = iter(powers)
    for i,b in enumerate(blocks):
        total = b.total
        for n in range(b.count-1,-1,-1):
            p = next(tape)
            total -= p
            if not b.low<=p<=b.high or not n*b.low<=total<=n*b.high:
                raise ValueError("Observed power does not match the pinned summary")
            mismatch = p-b.target
            a = increment(p,b.target,cap,grid)
            f = remaining(b,n,total,tails[i+1],cap,grid)
            minimum = max(f.prefix,opening-f.total)
            maximum = min(capacity,opening+f.depletion)
            new = stock+a if a<0 else max(stock,minimum)
            if -mismatch>cap or not minimum<=new<=maximum or new>stock+a:
                raise ValueError("Causal policy left its certified interval")
            withdrawn += max(0,-a)
            added += max(0,new-stock)
            curtailment += max(0,mismatch)*grid.efficiency_num-max(0,new-stock)
            stock = new
            low,high = min(low,stock),max(high,stock)
    if next(tape,None) is not None or stock!=opening or added!=withdrawn:
        raise ValueError("Exact causal replay must close at its opening stock")
    u = grid.energy_units_per_Wh
    return {"opening_Wh":Q(opening,u),"closing_Wh":Q(stock,u),"least_stock_Wh":Q(low,u),"peak_stock_Wh":Q(high,u),
            "total_withdrawn_Wh":Q(withdrawn,u),
            "curtailed_ac_Wh":Q(curtailment*grid.efficiency_den,u*grid.efficiency_num)}
