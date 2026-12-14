"""Independent hinge-function certificate and replay ledger."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate
import json

from run_causal import ARMS, HERE, bind, digest, encode, need, read


def hinge_mass(n,total,lower,upper,threshold):
    """Largest aggregate exceedance at one threshold for a bounded sum."""
    if lower==upper:
        return n*max(0,lower-threshold)
    high,remainder = divmod(total-n*lower,upper-lower)
    low = n-high-(remainder!=0)
    return high*max(0,upper-threshold)+low*max(0,lower-threshold)+(
        max(0,lower+remainder-threshold) if remainder else 0)


def local(n,total,lo,hi,target,cap,grid):
    if not n:
        return 0,0,0
    positive = hinge_mass(n,total,lo,hi,target)
    clipped = hinge_mass(n,total,lo,hi,target+cap)
    negative = grid.efficiency_den*(positive+n*target-total)
    return (grid.efficiency_num*(positive-clipped)-negative,negative,
            grid.efficiency_den*max(0,n*target-total))


def suffix(account):
    out = [(0,0,0)]
    for net,prefix,draw in reversed(account):
        after,need,minimum = out[-1]
        out.append((net+after,max(prefix,need-net),draw+minimum))
    return out[::-1]


def account_for(blocks,n,cap,grid):
    return [local(n,*card,cap,grid) for card in blocks]


def observed_band(tape,cap,capacity,grid):
    groups = account_for(tape,grid.bins,cap,grid)
    tail = suffix(groups)
    # Negatives precede positives for prefix loss, and follow them for suffix.
    reverse_steps = [z for total,loss,_ in reversed(groups) for z in (-loss,total+loss)]
    min_suffix = -min(accumulate(reverse_steps,initial=0))
    return (tail[0][1],capacity-min_suffix),tail


def card_minmax(tape,tail,cap,grid):
    n=grid.bins
    min_net,max_open=None,None
    for i,(total,lo,hi,target) in enumerate(tape):
        for observed in range(n):
            left=n-observed
            limits = max(lo*left,total-hi*observed),min(hi*left,total-lo*observed)
            center = sorted((left*target,*limits))[1]
            stock,loss,draw = local(left,center,lo,hi,target,cap,grid)
            t,p,d = tail[i+1]
            total_future,prefix,minimum = stock+t,max(loss,p-stock),draw+d
            w = (i,left,center,*limits,total_future,prefix,minimum)
            metric,opening = total_future+minimum,prefix-minimum
            if min_net is None or metric<min_net[0]:
                min_net=metric,w
            if max_open is None or opening>max_open[0]:
                max_open=opening,w
    return min_net,max_open


def witness(m,grid):
    value,(i,n,s,lo,hi,mass,prefix,discharge) = m
    u=grid.energy_units_per_Wh
    watts=grid.efficiency_den
    return {"value_Wh":Q(value,u),"block_index":i,"remaining_slots":n,
            "remaining_PV_Wh":Q(s*watts,u),"feasible_remaining_PV_Wh":[Q(x*watts,u) for x in (lo,hi)],
            "minimum_potential_increment_Wh":Q(mass,u),"maximum_prefix_loss_Wh":Q(prefix,u),
            "minimum_mandatory_discharge_Wh":Q(discharge,u)}


def explicit_tape(tape,n,reverse):
    for total,lo,hi,_ in tape:
        budget=total
        values=[]
        for k in range(n-1,-1,-1):
            power=min(hi,budget-lo*k)
            values.append(power)
            budget-=power
        yield from values if reverse else reversed(values)


def ledger(tape,sequence,tail,start,capacity,cap,g):
    x=start
    low=peak=x
    used=discarded=0
    values=iter(sequence)
    for i,(total,lo,hi,target) in enumerate(tape):
        m,p,d=tail[i+1]
        for left in range(g.bins-1,-1,-1):
            y=next(values)
            total-=y
            need(lo<=y<=hi and left*lo<=total<=left*hi,"admissible step and unseen remainder")
            a,b,c=local(left,total,lo,hi,target,cap,g)
            required=max(b,p-a,start-m-a)
            ceiling=min(capacity,start+c+d)
            negative=max(target-y,0)
            need(negative<=cap,"depth of discharge is within the converter gate")
            discharge=negative*g.efficiency_den
            power=max(0,y-target)
            charge=min(cap,power)*g.efficiency_num
            successor=x-discharge if discharge else max(required,x)
            need(required<=successor<=ceiling and successor<=x-discharge+charge,
                 "replayed observations admit exact closure")
            used+=discharge
            discarded+=power*g.efficiency_num-(0 if discharge else successor-x)
            x=successor
            low,peak=min(low,x),max(peak,x)
    need(next(values,None) is None and x==start,"same opening and closing stock")
    u=g.energy_units_per_Wh
    return {"opening_Wh":Q(start,u),"closing_Wh":Q(x,u),"least_stock_Wh":Q(low,u),"peak_stock_Wh":Q(peak,u),
            "total_withdrawn_Wh":Q(used,u),"curtailed_ac_Wh":Q(discarded*g.efficiency_den,u*g.efficiency_num)}


def main():
    plan=read(HERE/"protocol.json")
    result=read(HERE/"results/study.json")
    need(result["freeze_sha256"]==digest(HERE/"freeze.json"),"same causal study")
    _,(parent,_,source,_),previous=bind(plan)
    spec,grid,projection,read_days,_=source
    dates,days=read_days(projection,spec)
    inherited_exclusions=previous["excluded"]
    u=grid.energy_units_per_Wh
    unit=grid.fraction_steps*grid.bins
    size=int(Q(spec["usable_stock_Wh"])*u)
    observed={}
    rejected=[]
    for old,new in zip(dates,dates[1:]):
        blocks=days[new]
        history=days[old][-grid.bins:]
        if None in blocks or None in history:
            rejected.append({"date":new,"missing_day_bins":blocks.count(None),"missing_midnight_history_bins":history.count(None)})
        else:
            observed[new]=[tuple(unit*x for x in blocks[i:i+grid.bins]) for i in range(0,len(blocks),grid.bins)],sum(history)
    need(rejected==inherited_exclusions==result["excluded"],"same all-day inclusion")
    trials=checks=witnesses=0
    for cap_label,arms in result["by_gate"].items():
        cap=int(cap_label)*grid.power_units_per_W
        for a in ARMS:
            reports=arms[a]
            summaries={label:{"passed":0,"blocked_by":Counter(),"narrower_opening_band":0}
                       for label in plan["level_multipliers"]}
            for row,old in zip(reports["rows"],previous["by_power_W"][cap_label][a]["rows"],strict=True):
                date=row["date"]
                need(date==old["date"],"same date ids")
                blocks,preceding=observed[date]
                budgets=[sum(b) for b in blocks]
                targets=[preceding]+[s//unit for s in budgets[:-1]]
                bounds=[(min(b),max(b)) if a=="mean_and_extrema" else (0,parent["generation_ceiling_W"]*grid.power_units_per_W)
                        for b in blocks]
                for label,arm in row["levels"].items():
                    level=int(Q(label)*old["common_per_day"]["basis_points"])
                    need(level==arm["basis_points"],"registered fraction")
                    tape=[(s,*limits,t*level) for s,limits,t in zip(budgets,bounds,targets,strict=True)]
                    old_band,tail=observed_band(tape,cap,size,grid)
                    need(list(map(Q,arm["inherited_band_Wh"]))==[Q(v,u) for v in old_band],"independent old stock band")
                    weakest,edge=card_minmax(tape,tail,cap,grid)
                    need(json.loads(encode(witness(weakest,grid)))==arm["lowest_continuation_slack"] and
                         json.loads(encode(witness(edge,grid)))==arm["greatest_extra_opening_requirement"],"same quantified extrema")
                    lo,hi=max(old_band[0],edge[0]),old_band[1]
                    flags=(["conflicting_continuations"] if weakest[0]<0 else [])+(["causal_opening_band_empty"] if lo>hi else [])
                    need(flags==arm["blocked_by"] and (Q(lo,u),Q(hi,u))==tuple(map(Q,arm["candidate_causal_band_Wh"])),
                         "same causal decision")
                    summaries[label]["blocked_by"].update(flags)
                    summaries[label]["passed"]+=not flags
                    summaries[label]["narrower_opening_band"]+=not flags and lo>old_band[0]
                    trials+=1
                    checks+=len(tape)*grid.bins
                    if label=="1" and not flags:
                        estimates={"measured":(x for block in blocks for x in block),
                                   "early_low":explicit_tape(tape,grid.bins,False),
                                   "early_high":explicit_tape(tape,grid.bins,True)}
                        for name,powers in estimates.items():
                            actual=ledger(tape,powers,tail,lo,size,cap,grid)
                            need(json.loads(encode(actual))==arm["causal_witnesses"][name],"exact online charge and curtailment ledger")
                            witnesses+=1
            need(summaries==reports["summary"],"aggregate coverage and blockers")
    need(trials==1120,"full day, gate, summary and level roster")
    print(json.dumps({"status":"PASS","level_trials":trials,"critical_information_states":checks,
                      "independent_causal_witnesses":witnesses}))


if __name__=="__main__":
    main()
