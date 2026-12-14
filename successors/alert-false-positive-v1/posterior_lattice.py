"""Propagate exact posterior value and project the entire savings boundary."""

from fractions import Fraction as Q

from false_positive_source import hull, need, price

HALF = Q(1,2)


def posterior_layers(data):
    value = data['domain']
    n = len(data['blocks'])
    future = [[() if c is None or w is None else ((Q(0),Q(1),c-w,w),)
               for c,w in zip(a,b,strict=True)] for a,b in zip(data['cold'][n][1],data['warm'][n][1],strict=True)]
    layers = [future]
    for block in reversed(data['blocks']):
        offers = [[[] for _ in value.GRID] for _ in future]
        for item in block:
            edge = item['edge']
            move = future[edge['target_state']]
            for frame in reversed(item['frames']):
                matrix = value.lattice_costs(tuple(frame))
                move = [hull((m,b+cost) for cost,segments in zip(row,move,strict=True) if cost is not None
                             for _,_,m,b in segments) for row in matrix]
            for target,segments in zip(offers[edge['source_state']],move,strict=True):
                target.extend((m,b) for _,_,m,b in segments)
        future = [[hull(row) for row in thermal] for thermal in offers]
        layers.append(future)
    return layers[::-1]


def hour_state(data,posterior,hour):
    return {'hour':hour,'inventory_grid_kwh':data['domain'].GRID,'posterior':posterior,
            'prefix':data['forward'][hour][1],'cold':data['cold'][hour][1],'warm':data['warm'][hour][1]}


def states(layer):
    rows = zip(layer['prefix'],layer['cold'],layer['warm'],layer['posterior'],strict=True)
    for t,thermal in enumerate(rows):
        for i,(f,c,w,curve) in enumerate(zip(*thermal,strict=True)):
            if f is not None and c is not None and w is not None:
                yield t,i,f,c,w,curve


def planes(layer,baseline):
    below,above = [],[]
    cutoff = []
    perfect = []
    for _,_,prefix,c,w,curve in states(layer):
        perfect.append(prefix+(c+w)/2)
        high = [(m+b,b) for _,hi,m,b in curve if hi>=HALF]
        low = [(m+b,b) for lo,_,m,b in curve if lo<=HALF]
        for ca,wa in high:
            above.append(((wa-w)/2,prefix+(ca+w)/2))
        for cs,ws in low:
            idle = prefix+(cs+ws)/2
            below.append(((c-cs)/2,idle))
            for ca,wa in high:
                da,db = (ca-cs)/2,(wa-ws)/2
                need(idle>=baseline and idle+da+db>=baseline,'every diagonal policy is above the no-alert optimum')
                if da<0:
                    cutoff.append((db/-da,(idle-baseline)/-da))
    need(perfect and below and above,'complete timing and support')
    return below,above,cutoff,min(perfect)


def continuation(c,w,both,oracle_cold,oracle_warm):
    if not w:
        return c*oracle_cold
    if not c:
        return w*oracle_warm
    if both:
        return (c+w)*price(both,c/(c+w))
    return None


def query_lattice(layer,alpha,beta):
    need(0<=beta<=alpha<=1,'oriented probabilities in [0,1]')
    options = []
    for t,i,f,c,w,curve in states(layer):
        alarm = continuation(alpha/2,beta/2,curve,c,w)
        silent = continuation((1-alpha)/2,(1-beta)/2,curve,c,w)
        if alarm is not None and silent is not None:
            options.append((f+alarm+silent,t,layer['inventory_grid_kwh'][i]))
    need(options,'positive report support has a feasible continuation')
    imports,state,inventory = min(options)
    return {'import_kwh':imports,'thermal_state':state,'battery_inventory_kwh':inventory}


def root_gain(curve,alpha,beta):
    def term(c,w):
        return (c+w)*price(curve,c/(c+w)) if c+w else Q(0)
    return price(curve,HALF)-(term(alpha/2,beta/2)+term((1-alpha)/2,(1-beta)/2))


def continuous_bounds(record,root,alpha,beta):
    need(0<=beta<=alpha<=1,'oriented probabilities in [0,1]')
    if alpha==beta or record['hour']==24:
        return [Q(0),Q(0)]
    immediate = root_gain(root,alpha,beta)
    if record['hour']==0:
        return [immediate,immediate]
    effective = (alpha-beta)/(1-beta)
    certain_gain = record['baseline_lattice_kwh']-price(record['cold_only_limit_curve'],effective)
    if not beta:
        return [certain_gain,certain_gain]
    return [Q(0),min(immediate,certain_gain)]
