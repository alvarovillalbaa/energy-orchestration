"""Independent exact certificate/witness audit; no analyzer or model imports.

Post-capture arithmetic verification, not a new experiment or preregistration.
All paths are explicit or relative to this owning repository; the working
directory may be elsewhere. --self-check reads no study or model input.
"""
import argparse
from datetime import datetime, timezone
from decimal import Context, Decimal, DivisionByZero, InvalidOperation, Overflow, ROUND_HALF_EVEN, localcontext
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re

OWNER = Path(__file__).resolve().parents[4]
HERE = OWNER/"successors/continuous-battery-feasibility-v1"
LOADED_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
ADMISSION = "934e7d074f9fa29bf32d0ba1d9c728e27f7173fbbc0d9050e04d964f1fd71ec2"
PRIOR = "280171031213d53cccff2e4e8bb1c01d8835dfd614dbc66628a7e89d5917edd5"
PREDECESSOR = "567a325d9f558781795fa1d33488adad2b4d5d7f6d2702e8a63b65aca7923e7a"
SITE = "fee0399cc3f40c087185816d17de0d397c1445e69ca048df536dedd57f07568a"
ETA, DT, CAP = F.from_float(.9), F(1, 4), F(2)
ORDER = [(name, grid) for name in ("heating-mild", "heating-cold", "heating-warm") for grid in (4., 2.)]
ERRORS = {"reachability_error", "witness_error", "condition_error"}
FRAME = {"load", "pv", "wind", "buy", "sell", "grid"}
ACTION = {"charge_kw", "discharge_kw", "imported_kw", "exported_kw", "curtailed_kw"}
PRIVATE = Context(prec=70, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                  capitals=1, clamp=0, flags=[], traps=[InvalidOperation, DivisionByZero, Overflow])


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def rawsha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, expected):
    need(isinstance(expected, str) and re.fullmatch("[0-9a-f]{64}", expected), "separately reviewed raw SHA required")
    need(path.is_file() and path.stat().st_size <= 64_000_000, "missing/oversized input: "+str(path))
    raw = path.read_bytes()
    need(len(raw) <= 64_000_000 and hashlib.sha256(raw).hexdigest() == expected, "input raw SHA differs: "+str(path))
    def unique(items):
        value = {}
        for key, item in items:
            need(key not in value, "duplicate JSON key")
            value[key] = item
        return value
    value = json.loads(raw, object_pairs_hook=unique)
    canonical(value)
    return value


def finite(value):
    need(type(value) in (int, float) and -1e6 <= value <= 1e6 and math.isfinite(value), "bounded finite numeric value required")
    return value


def binary(value):
    finite(value)
    return F.from_float(value) if type(value) is float else F(value)


def exact(value):
    need(type(value) is dict and set(value) == {"numerator", "denominator"}, "rational record fields")
    n, d = value["numerator"], value["denominator"]
    need(type(n) is str and type(d) is str and len(n) <= 4096 and len(d) <= 4096,
         "bounded rational strings required")
    need(re.fullmatch(r"-?(0|[1-9][0-9]*)", n) and re.fullmatch(r"[1-9][0-9]*", d), "rational integer syntax")
    answer = F(int(n), int(d))
    need(str(answer.numerator) == n and str(answer.denominator) == d, "rational must be reduced with positive denominator")
    return answer


def union(intervals):
    """Independent endpoint-event sweep; preserves gaps and closed singletons."""
    events = {}
    for lo, hi in intervals:
        need(isinstance(lo, F) and isinstance(hi, F) and lo <= hi, "ordered exact interval")
        events.setdefault(lo, [0, 0])[0] += 1
        events.setdefault(hi, [0, 0])[1] += 1
    result, active, start = [], 0, None
    for point in sorted(events):
        begins, ends = events[point]
        if active == 0 and begins:
            start = point
        active += begins
        need(active >= ends, "interval event accounting")
        active -= ends
        if active == 0:
            need(start is not None, "interval start absent")
            result.append((start, point))
            start = None
    need(active == 0 and start is None, "unclosed interval event")
    return tuple(result)


def increments(frame):
    """Eliminate bus variables independently for charge and discharge modes.

    Charge c:0<=c<=min(3,G+R-L). Discharge d:max(0,L-R-G)<=d<=
    min(3,L+G). The second upper bound enforces curtailment<=renewables.
    """
    load, renew, grid = binary(frame["load"]), binary(frame["pv"])+binary(frame["wind"]), binary(frame["grid"])
    need(min(load, binary(frame["pv"]), binary(frame["wind"]), grid) >= 0, "nonnegative physical frame required")
    result = []
    charge_max = min(F(3), grid+renew-load)
    if charge_max >= 0:
        result.append((F(0), DT*ETA*charge_max))
    discharge_min, discharge_max = max(F(0), load-renew-grid), min(F(3), load+grid)
    if discharge_min <= discharge_max:
        result.append((-DT*discharge_max/ETA, -DT*discharge_min/ETA))
    return union(result)


def retreat(target, changes):
    candidates = []
    for left, right in target:
        for minimum, maximum in changes:
            lo, hi = max(F(0), left-maximum), min(CAP, right-minimum)
            if lo <= hi:
                candidates.append((lo, hi))
    return union(candidates)


def decode_layer(value):
    need(type(value) is dict and set(value) == {str(i) for i in range(7)}, "all seven thermal states required")
    result = {}
    for state in range(7):
        items = value[str(state)]
        need(type(items) is list and len(items) <= 10000, "bounded interval components required")
        intervals = []
        for pair in items:
            need(type(pair) is list and len(pair) == 2, "interval endpoint pair")
            lo, hi = map(exact, pair)
            need(0 <= lo <= hi <= CAP, "battery interval capacity")
            intervals.append((lo, hi))
        need(tuple(intervals) == union(intervals), "intervals must be ordered, disjoint and maximally merged")
        result[state] = tuple(intervals)
    return result


def member(intervals, energy):
    return any(a <= energy <= b for a, b in intervals)


def loaded(base, edge):
    need(type(base) is dict and set(base) == FRAME, "six native frame channels required")
    for value in base.values():
        finite(value)
    need(finite(edge["electrical_kw"]) >= 0, "nonnegative admitted thermal demand required")
    # Deliberately perform the same one binary64 load addition as native Frame;
    # all subsequent battery/bus arithmetic interprets those stored floats exactly.
    return {**base, "load": float(base["load"]+edge["electrical_kw"])}


def certificate(row, case, frames, tally):
    need(type(row["reachability_layers"]) is list and len(row["reachability_layers"]) == 49, "all49 reachability layers required")
    layers = [decode_layer(item) for item in row["reachability_layers"]]
    terminal = {i: ((F(1), F(1)),) if i == 0 else () for i in range(7)}
    need(layers[-1] == terminal, "strict thermal0/battery1 terminal set")
    hours = row["processed_backward_hours"]
    need(type(hours) is list and len(hours) <= 48 and all(type(i) is int for i in hours) and
         hours == list(range(47, 47-len(hours), -1)), "processed backward prefix differs")
    if row["status"] not in ERRORS or row["status"] == "witness_error":
        need(len(hours) == 48, "complete certificate required for feasibility/infeasibility")
    for h in hours:
        by_state = {s: [] for s in range(7)}
        for edge in case["hours"][h]["edges"]:
            if not edge["valid"]:
                continue
            frontier = layers[h+1][edge["target_state"]]
            for q in (3, 2, 1, 0):
                frontier = retreat(frontier, increments(loaded(frames[4*h+q], edge)))
                tally["quarter_preimages_checked"] += 1
            by_state[edge["source_state"]].extend(frontier)
        for state in range(7):
            need(layers[h][state] == union(by_state[state]), "false or incomplete reachability certificate at hour/state "+str((h, state)))
            tally["layer_state_equalities"] += 1
    initial_member = member(layers[0][0], F(1)) if len(hours) == 48 else None
    if row["status"] == "continuous_battery_feasible":
        need(initial_member is True, "feasible status lacks reachable initial state")
    if row["status"] == "continuous_battery_infeasible":
        need(initial_member is False and row["witness"] is None, "infeasible status contradicted by certificate/witness")
    return initial_member


def near(actual, expected, tally, label, tolerance=F(1, 100_000_000)):
    delta = abs(binary(actual)-F(expected))
    need(delta <= tolerance, "thermal arithmetic mismatch: "+label)
    tally["thermal_scalar_comparisons"] += 1
    tally["maximum_thermal_discrepancy"] = max(tally["maximum_thermal_discrepancy"], float(delta))


def dec(value):
    value = value if isinstance(value, F) else binary(value)
    return Decimal(value.numerator)/Decimal(value.denominator)


def cop(mapping, outside, supply):
    xs, ys, table = mapping["source_c"], mapping["supply_c"], mapping["cop"]
    need(xs[0] <= outside <= xs[-1] and ys[0] <= supply <= ys[-1], "COP extrapolation")
    i = next(i for i in range(len(xs)-1) if outside <= xs[i+1])
    j = next(j for j in range(len(ys)-1) if supply <= ys[j+1])
    a = (binary(outside)-binary(xs[i]))/(binary(xs[i+1])-binary(xs[i]))
    b = (binary(supply)-binary(ys[j]))/(binary(ys[j+1])-binary(ys[j]))
    return sum((w*binary(table[x][y]) for w, x, y in (((1-a)*(1-b),i,j), ((1-a)*b,i,j+1), (a*(1-b),i+1,j), (a*b,i+1,j+1))), F(0))


def thermal(case, row, edges, tally):
    replay = row["thermal_replay"]
    need(replay["valid"] is True and replay["issues"] == [] and replay["computed_hours"] == 48 and
         replay["uncomputed_hours"] == 0 and len(replay["trace"]) == 48, "complete independent thermal replay required")
    plant, scenario = case["plant"], case["scenario"]
    with localcontext(PRIVATE):
        store, temperature = Decimal(0), Decimal(20)
        h, c = dec(scenario["conductance_kw_k"]), dec(scenario["capacitance_kwh_k"])
        decay = (-h/c).exp()
        for i, (record, edge) in enumerate(zip(replay["trace"], edges)):
            hour, a = case["hours"][i], edge["action"]
            need(record["hour_index"] == i and record["edge_id"] == edge["edge_id"] and record["action"] == a,
                 "thermal trace/action identity")
            need(record["target_source_state"] == edge["source_state"] and record["target_next_state"] == edge["target_state"], "thermal target identity")
            if i:
                prev = replay["trace"][i-1]
                need(record["raw_store_before_kwh"] == prev["raw_store_after_kwh"] and record["temperature_before_c"] == prev["temperature_after_c"], "thermal state reset")
            near(record["raw_store_before_kwh"], store, tally, "store before")
            near(record["temperature_before_c"], temperature, tally, "temperature before")
            hp, backup, charge, discharge = (dec(a[k]) for k in ("heat_kw", "backup_kw", "charge_kw", "discharge_kw"))
            eta_c, eta_d, rate = (dec(plant[k]) for k in ("charge_efficiency", "discharge_efficiency", "loss_per_h"))
            useful = hp+backup+discharge-charge
            loss = store*rate+charge*(1-eta_c)+discharge*(1/eta_d-1)
            after = store*(1-rate)+eta_c*charge-discharge/eta_d
            outside, gains = dec(hour["outdoor_c"]), dec(hour["internal_kw"])
            equilibrium = outside+(gains+useful)/h
            new_t = equilibrium+(temperature-equilibrium)*decay
            env = h*(outside-equilibrium)-c*(temperature-equilibrium)*(1-decay)
            free_eq = outside+gains/h
            required = max(Decimal(0), (20-(free_eq+(temperature-free_eq)*decay))/((1-decay)/h))
            compressor = hp/dec(cop(plant["heating"], hour["outdoor_c"], scenario["supply_c"]))
            aux = dec(plant["control_kw"])+(dec(plant["pump_kw"])+dec(plant["fan_kw"]) if hp+backup else 0)
            for key, value in (("raw_store_after_kwh",after), ("temperature_after_c",new_t),
                               ("useful_heat_kw",useful), ("required_heat_kw",required),
                               ("shortfall_kwh",max(Decimal(0),required-useful)), ("store_loss_kwh",loss),
                               ("environment_exchange_kwh",env), ("recomputed_electrical_kw",compressor+backup+aux),
                               ("ambient_heat_kw",hp-compressor), ("auxiliary_rejected_heat_kw",aux),
                               ("store_residual_kwh",hp+backup-useful-(after-store)-loss),
                               ("zone_residual_kwh",c*(new_t-temperature)-(gains+useful+env))):
                near(record[key], value, tally, key)
            near(record["electrical_kw"], binary(edge["electrical_kw"]), tally, "edge electricity")
            need(abs(after-edge["target_state"]) <= Decimal("1e-8") and abs(new_t-20) <= Decimal("1e-8"), "carried thermal target/service")
            need(max(Decimal(0),required-useful) <= Decimal("1e-6"), "thermal shortfall")
            store, temperature = after, new_t
        near(replay["terminal_store_error_kwh"], store, tally, "terminal store")
        near(replay["terminal_zone_energy_error_kwh"], c*(temperature-20), tally, "terminal zone")
        need(abs(store) <= Decimal("1e-6") and abs(c*(temperature-20)) <= Decimal("1e-6"), "terminal thermal stocks")
    tally["thermal_hours_checked"] += 48


def quarter_action(frame, record, before, after):
    for value in record["frame"].values():finite(value)
    need(record["frame"] == frame and set(record["frame"]) == FRAME, "frozen native-loaded frame differs")
    action = record["action"]
    need(type(action) is dict and set(action) == ACTION, "all five exact action channels required")
    c, d, imp, exp, curtail = (exact(action[k]) for k in ("charge_kw", "discharge_kw", "imported_kw", "exported_kw", "curtailed_kw"))
    load, pv, wind, grid = (binary(frame[k]) for k in ("load", "pv", "wind", "grid"))
    need(min(c,d,imp,exp,curtail) >= 0 and max(c,d) <= 3 and c*d == 0 and imp*exp == 0,
         "nonnegative, exclusive bounded power required")
    need(max(imp,exp) <= grid and curtail <= pv+wind, "grid or renewable curtailment cap")
    need(pv+wind+imp+d == load+c+exp+curtail, "exact full-service site balance")
    need(after-before == DT*(ETA*c-d/ETA), "exact continuous battery balance")
    need(member(increments(frame), after-before), "action outside independently eliminated bus domain")


def witness(row, case, frames, tally):
    value = row["witness"]
    need(type(value) is dict, "feasible witness required")
    states, ids = value["thermal_states"], value["edge_ids"]
    need(len(states) == 49 and len(ids) == 48 and states[0] == states[-1] == 0 and
         all(type(s) is int and 0 <= s <= 6 for s in states), "complete thermal path")
    edges = []
    for h in range(48):
        edge = case["hours"][h]["edges"][7*states[h]+states[h+1]]
        need(edge["edge_id"] == ids[h] and edge["valid"] is True and edge["rejections"] == [], "selected valid thermal edge identity")
        edges.append(edge)
    energies = list(map(exact, value["battery_energy_kwh"]))
    need(len(energies) == 193 and energies[0] == energies[-1] == 1 and all(0 <= e <= CAP for e in energies), "complete continuous battery stock/terminal path")
    quarters = value["quarters"]
    need(type(quarters) is list and len(quarters) == 192, "all192 held-power quarters required")
    for slot, record in enumerate(quarters):
        need(type(record["slot"]) is int and record["slot"] == slot and record["thermal_edge_id"] == ids[slot//4], "quarter slot/edge identity")
        frame = loaded(frames[slot], edges[slot//4])
        quarter_action(frame,record,energies[slot],energies[slot+1])
        tally["exact_bus_quarters_checked"] += 1
    need(type(row["non_lattice_boundary_states"]) is int and row["non_lattice_boundary_states"] == sum((e*4).denominator != 1 for e in energies), "nonlattice-state count")
    thermal(case, row, edges, tally)


def error_prefix(row, case, frames, tally):
    """Retained completed prefix is checked without inventing an end state."""
    value = row.get("witness")
    if value is None:
        need(row["status"] != "witness_error", "witness error lost initialized witness")
        return
    need(type(value) is dict, "retained partial witness object required")
    states, ids, quarters = value["thermal_states"],value["edge_ids"],value["quarters"]
    energy = list(map(exact,value["battery_energy_kwh"]))
    need(len(quarters) <= 192 and len(energy) == len(quarters)+1 and energy[0] == 1 and
         all(0 <= e <= CAP for e in energy), "retained partial battery denominator")
    need(len(ids) in (len(quarters)//4,len(quarters)//4+1) and len(ids) <= 48 and
         len(states) == len(ids)+1 and states[0] == 0 and all(type(s) is int and 0 <= s <= 6 for s in states),
         "retained planned/executed thermal prefix denominator")
    selected = []
    for h, identity in enumerate(ids):
        edge = case["hours"][h]["edges"][7*states[h]+states[h+1]]
        need(edge["edge_id"] == identity and edge["valid"] is True, "retained partial edge identity")
        selected.append(edge)
    for i, record in enumerate(quarters):
        need(type(record["slot"]) is int and record["slot"] == i and record["thermal_edge_id"] == ids[i//4], "partial quarter slot identity")
        quarter_action(loaded(frames[i],selected[i//4]),record,energy[i],energy[i+1])
        tally["error_prefix_quarters_checked"] += 1
    if "thermal_replay" in row:
        trace = row["thermal_replay"]
        need(trace["computed_hours"] == len(trace["trace"]) and trace["computed_hours"]+trace["uncomputed_hours"] == 48,
             "retained thermal replay denominator")


def self_check():
    zero, one = F(0), F(1)
    need(union([(zero,zero),(one,one)]) == ((zero,zero),(one,one)), "singleton/gap oracle")
    need(union([(zero,one),(one,F(2))]) == ((zero,F(2)),), "closed touching oracle")
    frame = lambda l,r,g:{"load":l,"pv":r,"wind":0,"grid":g}
    need(increments(frame(0,0,0)) == ((zero,zero),), "idle bus oracle")
    need(increments(frame(5,0,1)) == (), "mandatory discharge power infeasibility oracle")
    need(increments(frame(0,0,1)) == ((-DT/ETA,DT*ETA),), "curtailment upper-cap oracle")
    need(retreat(((one,one),), ((zero,zero),)) == ((one,one),), "terminal singleton oracle")
    need(retreat(((F(0),F(0)),), ((-DT/ETA,-DT/ETA),)) == ((DT/ETA,DT/ETA),), "endpoint tangency oracle")
    def encoded(x):return {"numerator":str(x.numerator),"denominator":str(x.denominator)}
    simple = {"load":0.,"pv":0.,"wind":0.,"grid":1.,"buy":0.,"sell":0.}
    act = {k:encoded(F(0)) for k in ACTION}
    act.update(discharge_kw=encoded(ETA),exported_kw=encoded(ETA))
    record = {"frame":simple,"action":act}
    quarter_action(simple,record,F(1),F(3,4))
    act.update(exported_kw=encoded(F(0)),curtailed_kw=encoded(ETA))
    try:
        quarter_action(simple,record,F(1),F(3,4))
    except ValueError:
        pass
    else:
        raise ValueError("fictitious battery curtailment oracle")
    # Endpoints alone admit net-zero energy, but the first quarter necessarily
    # underflows when starting at0; quarter clipping must prevent that false pass.
    tail = ((zero,zero),)
    tail = retreat(tail,increments(frame(0,1,0)))
    tail = retreat(tail,increments(frame(1,0,0)))
    need(not member(tail,zero), "intermediate capacity oracle")
    for bad in ({"numerator":"1","denominator":"0"}, {"numerator":"2","denominator":"2"}, {"numerator":"-0","denominator":"1"}):
        try:
            exact(bad)
        except ValueError:
            continue
        raise ValueError("malformed rational oracle")
    # Authored idle 48h helper certificate, distinct from all registered inputs.
    atom = {"numerator":"1","denominator":"1"}
    layer = {str(s):[[atom,atom]] if s == 0 else [] for s in range(7)}
    row = {"status":"continuous_battery_feasible", "processed_backward_hours":list(range(47,-1,-1)),
           "reachability_layers":[layer for _ in range(49)], "witness":None}
    case = {"hours":[{"edges":[{"valid":True,"source_state":0,"target_state":0,"electrical_kw":0.}]} for _ in range(48)]}
    frames = [{**frame(0,0,0),"buy":0.,"sell":0.} for _ in range(192)]
    tally = {"quarter_preimages_checked":0,"layer_state_equalities":0}
    need(certificate(row,case,frames,tally) is True, "authored idle completeness oracle")
    row["status"] = "continuous_battery_infeasible"
    try:
        certificate(row,case,frames,tally)
    except ValueError:
        pass
    else:
        raise ValueError("false infeasibility status oracle")
    return {"status":"PASS_AUTHORED_HELPER_ORACLES", "study_inputs_read":False, "analyzer_imports":[]}


def audit(args):
    value = read(args.result,args.result_sha256)
    admission = read(args.admission,ADMISSION)
    prior = read(args.prior_study,PRIOR)
    frozen = read(args.freeze,args.freeze_sha256)
    protocol = read(args.protocol,args.protocol_sha256)
    site = read(args.site_inputs,args.site_inputs_sha256)
    artifact = read(args.artifact,args.artifact_sha256)
    need(set(frozen["files"]) == {"README.md","protocol.json","site-inputs.json","reachability.py","study.py",
         "tests/test_reachability.py","tests/test_study.py","development-checks.json"}, "registered eight-file source inventory")
    for name, expected in frozen["files"].items():
        need(not Path(name).is_absolute() and ".." not in Path(name).parts, "frozen source confinement")
        need(rawsha(args.freeze.parent/name) == expected, "frozen source or site input changed: "+name)
    need(frozen["files"]["reachability.py"] == value["source_sha256"] and frozen["files"]["protocol.json"] == args.protocol_sha256 and
         frozen["files"]["site-inputs.json"] == args.site_inputs_sha256, "result/freeze source identity")
    need(value["schema"] == protocol["schema"] == "en03-continuous-battery-feasibility/1.0.0" and
         value["run_id"] == digest({k:v for k,v in value.items() if k != "run_id"}), "result schema/run identity")
    need(value["protocol_sha256"] == digest(protocol) and value["site_input_file_sha256"] == protocol["site_input_sha256"] == args.site_inputs_sha256 == SITE,
         "protocol/site source binding")
    need(value["predecessor_sha256"] == site["predecessor_sha256"] == PREDECESSOR and
         value["admission_file_sha256"] == ADMISSION and value["prior_study_file_sha256"] == PRIOR and
         value["admission_id"] == admission["admission_id"], "unchanged predecessor/admission/prior-study identities")
    need(value["prior_study_run_id"] == prior["run_id"], "prior study identity")
    need(protocol["inputs"] == {"admission_file_sha256":ADMISSION,"prior_study_file_sha256":PRIOR,
         "predecessor_implementation_sha256":PREDECESSOR,
         "separately_trusted_input_seal_canonical_sha256":"3355880868f03baed70cca2d52287540080bd32f7e20eea4d783f3fc85b32898"}, "registered inherited input contract")
    need(protocol["scenarios"] == ["heating-mild","heating-cold","heating-warm"] and protocol["grid_limits_kw"] == [4.,2.] and
         protocol["scheduled_conditions"] == 6 and protocol["hours_per_condition"] == 48 and protocol["quarters_per_condition"] == 192,
         "registered complete matrix domain")
    need(site["schema"] == "en03-continuous-battery-site-inputs/1.0.0", "site schema")
    clock = value["logical_selection_time"]
    need(type(clock) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",clock), "logical UTC-second selection time")
    clock = datetime.fromisoformat(clock.replace("Z","+00:00"))
    start = datetime.fromisoformat(admission["cases"][0]["hours"][0]["start_utc"].replace("Z","+00:00"))
    need(0 <= (clock-start).total_seconds() <= 60, "logical selection outside inherited information window")
    need(admission["admitted"] is True and admission["issues"] == [] and admission["admission_id"] == digest({k:v for k,v in admission.items() if k != "admission_id"}), "complete independently admitted graph required")
    need(value["evidence_class"] == "simulated" and value["empirical_validation"] is False and value["control_authority"] == "none" and
         value["new_measurements"] == value["new_independent_confirmatory_units"] == 0, "unsupported evidence/authority assertion")
    need(artifact["schema_version"] == "0.1.0" and artifact["project_id"] == "EN-03" and
         artifact["artifact_id"] == "EN-03:"+value["run_id"] and
         artifact["artifact_type"] == "ContinuousBatteryFeasibilityDiagnostic" and
         artifact["producer_version"] == artifact["payload_schema"] == value["schema"] and
         artifact["payload_path"] == args.result.name and artifact["payload_sha256"] == args.result_sha256 and
         artifact["evidence_class"] == "simulated", "diagnostic artifact domain/payload identity")
    need(artifact["units"] == {"power":"kW","electrical_energy":"kWh","thermal_energy":"kWh_th","temperature":"degC","time":"UTC"} and
         artifact["provenance"]["producer_revision"] == value["source_sha256"] and
         artifact["provenance"]["parent_artifact_ids"] == ["EN-05:"+admission["admission_id"],"EN-03:"+prior["run_id"]],
         "diagnostic artifact units/source/parent chain")
    for name, expected in prior["source_binding"].items():
        need(rawsha(OWNER/name) == expected, "original/predecessor source changed")
    cases = {c["scenario_id"]:c for c in admission["cases"]}
    need([(r["scenario_id"],r["grid_limit_kw"]) for r in site["conditions"]] == ORDER, "six frozen site conditions/order required")
    need([(r["scenario_id"],r["grid_limit_kw"]) for r in value["rows"]] == ORDER, "all six result conditions/order required")
    schedules = {(r["scenario_id"],r["grid_limit_kw"]):r["base_frames"] for r in site["conditions"]}
    old_status = {(r["scenario_id"],r["grid_limit_kw"]):r["shared_feasibility"] for r in prior["conditions"]}
    need(type(value["scheduled_conditions"]) is int and type(value["processed_conditions"]) is int and
         value["scheduled_conditions"] == value["processed_conditions"] == 6, "scheduled/processed condition denominator")
    tally = {"layer_state_equalities":0,"quarter_preimages_checked":0,"exact_bus_quarters_checked":0,"error_prefix_quarters_checked":0,
             "thermal_hours_checked":0,"thermal_scalar_comparisons":0,"maximum_thermal_discrepancy":0.}
    outcomes = []
    for row in value["rows"]:
        key = row["scenario_id"],row["grid_limit_kw"]
        case, frames = cases[key[0]], schedules[key]
        need(type(row["prior_lattice_feasible"]) is bool and row["prior_lattice_feasible"] == old_status[key], "prior finite feasibility label changed")
        need(len(frames) == 192, "complete192-quarter frozen schedule")
        for i, frame in enumerate(frames):
            need(type(frame) is dict and set(frame) == FRAME and frame["grid"] == key[1] and frame["buy"] == case["hours"][i//4]["price_eur_kwh"], "site grid/tariff/source identity")
            for x in frame.values():finite(x)
        status = row["status"]
        need(status in ERRORS | {"continuous_battery_feasible","continuous_battery_infeasible"}, "unknown status cannot become infeasibility")
        initial = None
        if "reachability_layers" in row:
            initial = certificate(row,case,frames,tally)
        else:
            need(status == "condition_error", "non-condition-error lacks certificate")
        if status in ERRORS:
            failure = row.get("failure")
            need(type(failure) is dict and all(type(failure.get(k)) is str and failure[k] for k in ("type","reason")), "typed error must retain reason")
            error_prefix(row,case,frames,tally)
        else:
            need("failure" not in row, "successful feasibility classification contains error")
        if status == "continuous_battery_feasible":
            witness(row,case,frames,tally)
        outcomes.append({"scenario_id":key[0],"grid_limit_kw":key[1],"status":status,
                         "prior_lattice_feasible":row["prior_lattice_feasible"],"initial_in_complete_certificate":initial,
                         "error_retained":status in ERRORS})
    for key, status in (("feasible_conditions","continuous_battery_feasible"),("infeasible_conditions","continuous_battery_infeasible")):
        need(type(value[key]) is int and value[key] == sum(r["status"] == status for r in value["rows"]), "condition count: "+key)
    errors = sum(r["status"] in ERRORS for r in value["rows"])
    need(type(value["error_conditions"]) is int and value["error_conditions"] == errors, "error denominator")
    return {"status":"PASS_RETAINED_ERRORS" if errors else "PASS_EXACT_CERTIFICATES_AND_WITNESSES",
            "result_raw_sha256":args.result_sha256,"run_id":value["run_id"],"source_freeze_raw_sha256":args.freeze_sha256,
            "site_inputs_raw_sha256":args.site_inputs_sha256,"protocol_raw_sha256":args.protocol_sha256,
            "artifact_raw_sha256":args.artifact_sha256,
            "counts":tally,"conditions":outcomes,"analyzer_imports":[],"new_experiments":0,
            "limits":["Exact arithmetic verifies all submitted complete reachability layers and feasible continuous-battery witnesses; errors remain errors.",
                      "The thermal graph and192-quarter site schedules remain finite/time-discrete; no continuous thermal or physical feasibility claim.",
                      "Rational witnesses interpret stored binary64 coefficients exactly; they are not native lattice Simulator executions or energy-optimal schedules.",
                      "Prior EN05 independent all-edge physics is reused only at its exact pinned admission bytes; selected carried thermal states are independently recomputed here.",
                      "Hashes bind local calculations and declared lineage, not provenance authenticity, empirical validation or operating authority."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check",action="store_true")
    parser.add_argument("--result",type=Path);parser.add_argument("--result-sha256")
    parser.add_argument("--artifact",type=Path);parser.add_argument("--artifact-sha256")
    parser.add_argument("--admission",type=Path,default=OWNER.parent/"demand-flexibility/successors/thermal-transition-admission-v1/results/admission.json")
    parser.add_argument("--prior-study",type=Path,default=OWNER/"successors/joint-thermal-dispatch-v1/results/study.json")
    parser.add_argument("--freeze",type=Path,default=HERE/"freeze.json");parser.add_argument("--freeze-sha256")
    parser.add_argument("--protocol",type=Path,default=HERE/"protocol.json");parser.add_argument("--protocol-sha256")
    parser.add_argument("--site-inputs",type=Path,default=HERE/"site-inputs.json");parser.add_argument("--site-inputs-sha256")
    parser.add_argument("--receipt",type=Path)
    args = parser.parse_args()
    record = {"checker_sha256":LOADED_SHA,"checked_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
              "classification":"Independent post-capture arithmetic verification; no analyzer imports, new experiment or preregistration"}
    try:
        if args.self_check:
            record.update(self_check())
        else:
            need(args.result is not None and args.artifact is not None,"explicit result and artifact paths required")
            record.update(audit(args))
        need(rawsha(Path(__file__)) == LOADED_SHA,"loaded checker source changed")
    except Exception as exc:
        record.update(status="FAILED_VERIFICATION",failure={"type":type(exc).__name__,"reason":str(exc)})
    if args.receipt:
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        with args.receipt.open("xb") as stream:stream.write(json.dumps(record,sort_keys=True,indent=2,allow_nan=False).encode()+b"\n")
    print(json.dumps(record,sort_keys=True,allow_nan=False))
    if record["status"] == "FAILED_VERIFICATION":raise SystemExit(1)


if __name__ == "__main__":main()
