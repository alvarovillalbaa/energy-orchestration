"""Independent data-only accounting of the first joint thermal/site capture.

No optimizer, thermal producer, admission package, or48h search is imported.
Explicit reviewed raw hashes are required; seals are bindings, not authorship
authentication. Optional receipt output is exclusive and retains failures.
"""

import argparse
from datetime import datetime, timedelta
from decimal import Context, Decimal, DivisionByZero, InvalidOperation, Overflow, ROUND_HALF_EVEN, localcontext
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re

OWNER = Path(__file__).resolve().parents[4]
CORE = "567a325d9f558781795fa1d33488adad2b4d5d7f6d2702e8a63b65aca7923e7a"
CONTRACT = "2d83744cb548557defbb26908a1e5d3f126db6e99364c088f4364a42fd16466e"
UNITS = {"power": "kW", "electrical_energy": "kWh", "thermal_energy": "kWh_th",
         "temperature": "degC", "flow": "kg/s", "time": "UTC"}
PRIVATE = Context(prec=70, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                  capitals=1, clamp=0, flags=[], traps=[InvalidOperation, DivisionByZero, Overflow])


def require(value, reason):
    if not value:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, expected=None):
    require(path.is_file() and path.stat().st_size <= 64_000_000, "missing or oversized data file: "+str(path))
    raw = path.read_bytes()
    require(len(raw) <= 64_000_000, "data file grew beyond limit")
    if expected is not None:
        require(re.fullmatch("[0-9a-f]{64}", expected) and hashlib.sha256(raw).hexdigest() == expected,
                "reviewed raw SHA differs: "+str(path))

    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result

    result = json.loads(raw, object_pairs_hook=unique)
    canonical(result)
    return result


def number(value):
    require(type(value) in (int, float) and -1e12 <= value <= 1e12 and math.isfinite(value), "unsupported finite numeric value")
    return value


def fraction(value):
    number(value)
    return F(value) if type(value) is int else F.from_float(value)


def dec(value):
    return Decimal(fraction(value).numerator)/Decimal(fraction(value).denominator)


def exact(value):
    require(type(value) is dict and set(value) == {"numerator", "denominator"}, "exact rational record required")
    return F(int(value["numerator"]), int(value["denominator"]))


def instant(value):
    require(type(value) is str and value.endswith("Z"), "explicit UTC timestamp required")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class Audit:
    def __init__(self):
        self.checks, self.errors = 0, {}

    def near(self, actual, expected, label, tolerance=1e-8):
        a = F(actual) if isinstance(actual, (Decimal, F)) else fraction(actual)
        b = F(expected) if isinstance(expected, (Decimal, F)) else fraction(expected)
        error = abs(a-b)
        self.errors[label] = max(self.errors.get(label, 0.), float(error))
        require(error <= F(str(tolerance)), label+" differs beyond declared arithmetic support")
        self.checks += 1


def cop(mapping, outside, supply):
    xs, ys, table = mapping["source_c"], mapping["supply_c"], mapping["cop"]
    require(xs[0] <= outside <= xs[-1] and ys[0] <= supply <= ys[-1], "COP extrapolation")
    i = next(i for i in range(len(xs)-1) if outside <= xs[i+1])
    j = next(j for j in range(len(ys)-1) if supply <= ys[j+1])
    a = (fraction(outside)-fraction(xs[i]))/(fraction(xs[i+1])-fraction(xs[i]))
    b = (fraction(supply)-fraction(ys[j]))/(fraction(ys[j+1])-fraction(ys[j]))
    return ((1-a)*(1-b)*fraction(table[i][j])+(1-a)*b*fraction(table[i][j+1])+
            a*(1-b)*fraction(table[i+1][j])+a*b*fraction(table[i+1][j+1]))


def base_frame(index, tariff, grid):
    elapsed = index/4
    hour = elapsed % 24
    return {"load": 1.8+.6*math.sin((hour-6)*math.pi/12),
            "pv": 3.2*max(0., math.sin((hour-6)*math.pi/12)),
            "wind": .7+.4*math.sin(1.7*elapsed), "buy": tariff,
            "sell": min(.05, tariff-.02), "grid": grid}


def selected(case, path, edge_ids):
    require(len(path) == 49 and path[0] == path[-1] == 0 and len(edge_ids) == 48, "complete matched thermal path required")
    require(all(type(x) is int and 0 <= x <= 6 for x in path), "integer thermal stocks required")
    result = []
    for i, hour in enumerate(case["hours"]):
        edge = hour["edges"][7*path[i]+path[i+1]]
        require(edge["edge_id"] == edge_ids[i] and edge["valid"] is True and edge["rejections"] == [], "selected edge is not eligible")
        result.append(edge)
    return result


def thermal_replay(case, row, audit):
    edges = selected(case, row["thermal_path"], row["edge_ids"])
    replay = row["thermal_replay"]
    trace = replay["trace"]
    require(len(trace) == replay["computed_hours"] and replay["computed_hours"]+replay["uncomputed_hours"] == 48,
            "thermal attempted/uncomputed denominator differs")
    plant, scenario = case["plant"], case["scenario"]
    store, temperature = Decimal(0), Decimal(20)
    h, c = dec(scenario["conductance_kw_k"]), dec(scenario["capacitance_kwh_k"])
    decay = (-h/c).exp()
    for index, record in enumerate(trace):
        hour, edge = case["hours"][index], edges[index]
        action = edge["action"]
        require(record["hour_index"] == index and record["edge_id"] == edge["edge_id"] and record["action"] == action,
                "selected raw thermal action linkage differs")
        require(action["observation_id"] == hour["start_utc"] and action["end_utc"] == hour["end_utc"] and
                action["supply_c"] == scenario["supply_c"], "thermal command clock/setpoint differs")
        if index:
            require(record["raw_store_before_kwh"] == trace[index-1]["raw_store_after_kwh"] and
                    record["temperature_before_c"] == trace[index-1]["temperature_after_c"], "raw thermal state reset")
        audit.near(record["raw_store_before_kwh"], store, "raw_store")
        audit.near(record["temperature_before_c"], temperature, "zone_temperature")
        audit.near(store, row["thermal_path"][index], "finite_store_target")
        hp, backup, charge, discharge = (dec(action[key]) for key in ("heat_kw", "backup_kw", "charge_kw", "discharge_kw"))
        require(min(hp, backup, charge, discharge) >= 0 and not(charge and discharge) and action["cool_kw"] == 0,
                "thermal nonnegative/exclusive heating domain differs")
        require(hp <= dec(plant["rated_kw"])+Decimal("1e-9") and backup <= dec(plant["backup_kw"])+Decimal("1e-9") and
                max(charge, discharge) <= dec(plant["storage_power_kw"])+Decimal("1e-9"), "thermal power capacity exceeded")
        flow = (hp+backup)/(Decimal("4.18")*(dec(scenario["supply_c"])-dec(scenario["return_c"])))
        audit.near(action["flow_kg_s"], flow, "flow")
        require(dec(action["flow_kg_s"]) <= dec(plant["flow_max_kg_s"])+Decimal("1e-9"), "thermal flow cap exceeded")
        useful = hp+backup+discharge-charge
        eta_c, eta_d, loss_rate = (dec(plant[key]) for key in ("charge_efficiency", "discharge_efficiency", "loss_per_h"))
        loss = store*loss_rate+charge*(1-eta_c)+discharge*(1/eta_d-1)
        new_store = store*(1-loss_rate)+eta_c*charge-discharge/eta_d
        coefficient = cop(plant["heating"], hour["outdoor_c"], scenario["supply_c"])
        compressor = hp/(Decimal(coefficient.numerator)/Decimal(coefficient.denominator))
        auxiliary = dec(plant["control_kw"])+(dec(plant["pump_kw"])+dec(plant["fan_kw"]) if hp+backup else 0)
        power = compressor+backup+auxiliary
        outside, gains = dec(hour["outdoor_c"]), dec(hour["internal_kw"])
        equilibrium = outside+(gains+useful)/h
        new_t = equilibrium+(temperature-equilibrium)*decay
        environment = h*(outside-equilibrium)-c*(temperature-equilibrium)*(1-decay)
        free_equilibrium = outside+gains/h
        free = free_equilibrium+(temperature-free_equilibrium)*decay
        required = max(Decimal(0), (20-free)/((1-decay)/h))
        shortfall = max(Decimal(0), required-useful)
        for key, value, label in (("useful_heat_kw", useful, "useful_heat"), ("required_heat_kw", required, "required_heat"),
                ("shortfall_kwh", shortfall, "thermal_shortfall"), ("raw_store_after_kwh", new_store, "raw_store"),
                ("temperature_after_c", new_t, "zone_temperature"), ("store_loss_kwh", loss, "thermal_store_loss"),
                ("recomputed_electrical_kw", power, "thermal_electricity"), ("electrical_kw", power, "thermal_electricity"),
                ("ambient_heat_kw", hp-compressor, "ambient_heat"), ("auxiliary_rejected_heat_kw", auxiliary, "auxiliary_heat"),
                ("environment_exchange_kwh", environment, "environment_integral"),
                ("zone_residual_kwh", c*(new_t-temperature)-gains-useful-environment, "zone_balance"),
                ("store_residual_kwh", hp+backup-useful-(new_store-store)-loss, "store_balance")):
            audit.near(record[key], value, label)
        audit.near(new_store, row["thermal_path"][index+1], "finite_store_target")
        require(Decimal("-1e-8") <= new_store <= Decimal("6.00000001") and abs(new_t-20) <= Decimal("1e-8") and
                shortfall <= Decimal("1e-6"), "carried thermal service/domain failure")
        store, temperature = new_store, new_t
    if row["integrated_service_valid"]:
        require(replay["valid"] is True and trace and len(trace) == 48 and replay["issues"] == [], "completed thermal replay required")
        require(abs(store) <= Decimal("1e-6") and abs(c*(temperature-20)) <= Decimal("1e-6"), "thermal terminal energy differs")
        audit.near(replay["terminal_store_error_kwh"], store, "terminal_thermal_stock", 1e-6)
        audit.near(replay["terminal_zone_energy_error_kwh"], c*(temperature-20), "terminal_zone_stock", 1e-6)
    return edges, len(trace)


def quarter_metrics(frame, action):
    load, pv, wind, buy, sell, grid = (fraction(frame[key]) for key in ("load", "pv", "wind", "buy", "sell", "grid"))
    charge, discharge, imported, exported, curtailed, sc, so = (fraction(action[key]) for key in
        ("charge", "discharge", "imported", "exported", "curtailed", "served_critical", "served_other"))
    uc, uo = max(F(0), load*F(3, 5)-sc)/4, max(F(0), load*F(2, 5)-so)/4
    expense, revenue = imported*buy/4, exported*sell/4
    degradation, curtailment, interruption = (charge+discharge)/200, curtailed/F(4000), 100*(2*uc+uo)
    residual = pv+wind+imported+discharge-sc-so-charge-exported-curtailed
    return {"objective": expense-revenue+degradation+curtailment+interruption, "import_expense": expense,
        "export_revenue": revenue, "degradation_proxy": degradation, "curtailment_penalty": curtailment,
        "interruption_penalty": interruption, "unmet_critical_kwh": uc, "unmet_other_kwh": uo,
        "curtailed_kwh": curtailed/4, "imported_kwh": imported/4, "exported_kwh": exported/4,
        "delivered_kwh": (sc+so)/4, "conversion_loss_kwh": (charge/10+discharge/F(9))/4,
        "abs_balance_kwh": abs(residual)/4, "gross_boundary_kwh": (pv+wind+imported+discharge)/4}


def native_float_import(frame, before, after):
    delta = (after-before)*.25
    charge, discharge = max(0., delta/(.25*.9)), max(0., -delta*.9/.25)
    require(max(charge, discharge) <= 3.+1e-9, "path exceeds battery power")
    net = frame["load"]+charge-frame["pv"]-frame["wind"]-discharge
    require(net <= frame["grid"]+1e-9, "path sheds electricity")
    exported = min(max(-net, 0.), frame["grid"])
    require(max(-net-exported, 0.) <= frame["pv"]+frame["wind"]+1e-9, "path curtailment outside native domain")
    return min(max(net, 0.), frame["grid"])


def path_cost(case, path, grid):
    edges = selected(case, path["thermal_states"], path["edge_ids"])
    states = path["battery_states"]
    require(len(states) == 193 and states[0] == states[-1] == 4 and
            all(type(s) is int and 0 <= s <= 8 for s in states), "complete matched battery path required")
    total = F(0)
    for index in range(192):
        frame = base_frame(index, case["hours"][index//4]["price_eur_kwh"], grid)
        frame["load"] += edges[index//4]["electrical_kw"]
        total += F.from_float(native_float_import(frame, states[index], states[index+1]))/4
    require(total == exact(path["imported_exact"]), "path summary import functional differs")
    return total


def bus_replay(case, row, edges, audit):
    ledger = row.get("ledger", [])
    require(row["executed_slots"] == len(ledger) and 0 <= len(ledger) <= 192, "electrical execution denominator differs")
    if row["integrated_service_valid"]:
        require(len(row["battery_path"]) == 193 and row["battery_path"][0] == row["battery_path"][-1] == 4 and
                all(type(s) is int and 0 <= s <= 8 for s in row["battery_path"]), "complete193-state selected battery path required")
    state, total = 4, F(0)
    for index, record in enumerate(ledger):
        hour = index//4
        edge = edges[hour]
        frame = base_frame(index, case["hours"][hour]["price_eur_kwh"], row["grid_limit_kw"])
        frame["load"] += edge["electrical_kw"]
        require(record["slot"] == index and record["thermal_hour"] == hour and record["thermal_edge_id"] == edge["edge_id"] and
                instant(record["start_utc"]) == instant(case["hours"][0]["start_utc"])+timedelta(minutes=15*index), "quarter chronology/linkage differs")
        require(record["thermal_requested_kw"] == edge["electrical_kw"], "hourly electrical zero-order hold differs")
        for key, value in frame.items():
            audit.near(record["frame"][key], value, "site_schedule", 1e-12)
        action = record["action"]
        after = action["next_state"]
        require(type(after) is int and 0 <= after <= 8, "integer battery state required")
        require(record["state_before_kwh"] == state/4 and record["state_after_kwh"] == after/4, "battery raw state carry/reset differs")
        if index:
            require(record["state_before_kwh"] == ledger[index-1]["state_after_kwh"], "quarter battery reset")
        charge, discharge = F(max(0, after-state), 4)/(F(1, 4)*F(9, 10)), F(max(0, state-after), 4)*F(9, 10)/F(1, 4)
        audit.near(action["charge"], charge, "battery_charge", 1e-9)
        audit.near(action["discharge"], discharge, "battery_discharge", 1e-9)
        require(max(charge, discharge) <= 3 and all(fraction(action[k]) >= 0 for k in action if k != "next_state"), "battery/action power domain differs")
        net = fraction(frame["load"])+fraction(action["charge"])-fraction(frame["pv"])-fraction(frame["wind"])-fraction(action["discharge"])
        imported, exported = min(max(net, F(0)), fraction(frame["grid"])), min(max(-net, F(0)), fraction(frame["grid"]))
        unmet = max(F(0), net-imported)
        critical, other = fraction(frame["load"])*F(3, 5), fraction(frame["load"])*F(2, 5)
        for key, expected in (("imported", imported), ("exported", exported), ("curtailed", max(F(0), -net-exported)),
                              ("served_other", max(F(0), other-unmet)), ("served_critical", critical-max(F(0), unmet-other))):
            audit.near(action[key], expected, "native_bus_action", 1e-9)
        require(fraction(action["curtailed"]) <= fraction(frame["pv"])+fraction(frame["wind"])+F(1, 10**9), "curtailment cap exceeded")
        metrics = quarter_metrics(record["frame"], action)
        require(set(metrics) == set(record["metrics"]), "native metric coverage differs")
        for key, value in metrics.items():
            audit.near(record["metrics"][key], value, "metric_"+key)
        require(metrics["abs_balance_kwh"] <= F(1, 10**9), "site energy balance differs")
        if row["integrated_service_valid"]:
            require(unmet <= F(1, 10**9) and not record["fallback"] and record["rejection_reasons"] == [] and
                    record["raw_proposal"] == action and row["battery_path"][index] == state and row["battery_path"][index+1] == after,
                    "completed full-service selected action differs")
        total += fraction(action["imported"])/4
        state = after
    if row["integrated_service_valid"]:
        require(row["status"] == "completed" and len(ledger) == 192 and state == 4 and row["score"] is not None,
                "completed192-quarter full-service matched-stock row required")
        require(total == exact(row["selected_objective_exact"]), "exact executed primary objective differs")
        audit.near(row["selected_objective_kwh"], total, "primary_objective")
        for key in ledger[0]["metrics"]:
            audit.near(row["score"][key], sum((fraction(r["metrics"][key]) for r in ledger), F(0)), "score_"+key)
        require(row["score"]["decisions"] == 192 and row["score"]["fallbacks"] == 0 and
                row["score"]["external_infeasibility_intervals"] == 0 and row["score"]["terminal_state_kwh"] == 1., "native score stock/counts differ")
        require(ledger[95]["state_after_kwh"] == ledger[96]["state_before_kwh"], "midnight reset")
        audit.near(row["thermal_electrical_kwh"], sum((fraction(e["electrical_kw"]) for e in edges), F(0)), "hour_quarter_energy")
        audit.near(row["event_grid_peak_kw"], max(r["action"]["imported"] for r in ledger[72:80]), "event_peak")
        audit.near(row["recovery_grid_import_kwh"], sum((fraction(r["action"]["imported"])/4 for r in ledger[80:176]), F(0)), "post_event_energy")
        audit.near(row["full_horizon_grid_peak_kw"], max(r["action"]["imported"] for r in ledger), "horizon_peak")
    else:
        require(row["score"] is None, "failed row received a complete score")
    return total, len(ledger)


def verify_bounds(case, condition, audit):
    heat, coefficients = [], []
    for row in case["scenario"]["intervals"]:
        heat.append(max(F(0), fraction(case["scenario"]["conductance_kw_k"])*(20-fraction(row["outdoor_c"]))-fraction(row["internal_kw"])))
        coefficients.append(cop(case["plant"]["heating"], row["outdoor_c"], case["scenario"]["supply_c"]))
    base, supply = [F(0)], [F(0)]
    for hour in range(48):
        frames = [base_frame(4*hour+i, case["hours"][hour]["price_eur_kwh"], condition["grid_limit_kw"]) for i in range(4)]
        base.append(base[-1]+sum((fraction(f["load"])/4 for f in frames), F(0)))
        supply.append(supply[-1]+sum((sum((fraction(f[k]) for k in ("grid", "pv", "wind")), F(0))/4 for f in frames), F(0)))
    records = condition["bounds"]
    require(len(records) == 1176, "all contiguous hourly bound windows required")
    index = violations = 0
    for start in range(48):
        for end in range(start+1, 49):
            r = records[index]
            require((r["start_hour"], r["end_hour"]) == (start, end), "bound-window order differs")
            cb = F(9, 10)*((1 if start == 0 else 2)-(1 if end == 48 else 0))
            cs = F(19, 20)*(0 if start == 0 else 6)
            coefficient = max(F(1), *coefficients[start:end])
            lower = base[end]-base[start]+max(F(0), sum(heat[start:end], F(0))-cs)/coefficient
            upper = supply[end]-supply[start]+cb
            margin = lower-upper
            for key, value in (("electrical_lower_kwh", lower), ("electrical_upper_kwh", upper), ("battery_credit_kwh_e", cb),
                               ("thermal_credit_kwh_th", cs), ("optimistic_COP", coefficient), ("margin_kwh_e", margin)):
                audit.near(r[key], value, "necessary_bound", 1e-10)
            require(r["violated_beyond_arithmetic_support"] is (margin > F(1, 10**8)), "bound violation classification differs")
            violations += margin > F(1, 10**8)
            index += 1
    require(condition["violated_bound_windows"] == violations, "bound violation denominator differs")
    return index


def envelope(artifact, path, payload, project, identity, revision, parents, kind):
    expected_units = dict(UNITS)
    if project == "EN-03":
        del expected_units["flow"]
    for key, expected in {"schema_version": "0.1.0", "artifact_id": project+":"+identity,
            "project_id": project, "artifact_type": kind, "producer_version": payload["schema"],
            "payload_path": path.name, "payload_sha256": file_sha(path), "payload_schema": payload["schema"],
            "evidence_class": "simulated", "units": expected_units}.items():
        require(artifact[key] == expected, "FND domain/payload identity differs: "+key)
    require(artifact["provenance"]["producer_revision"] == revision and artifact["provenance"]["parent_artifact_ids"] == parents,
            "FND source/parent linkage differs")
    require(instant(artifact["provenance"]["created_at"]).utcoffset().total_seconds() == 0, "nonUTC artifact creation time")


def capture(args):
    audit = Audit()
    input_paths = {key: getattr(args, key) for key in ("graph_artifact", "admission", "admission_artifact", "study", "study_artifact")}
    values = {key: read(path, getattr(args, key+"_sha256")) for key, path in input_paths.items()}
    ga, admission, aa, study, sa = (values[k] for k in ("graph_artifact", "admission", "admission_artifact", "study", "study_artifact"))
    require(Path(ga["payload_path"]).name == ga["payload_path"], "graph payload must be a sibling file")
    graph_path = args.graph_artifact.parent/ga["payload_path"]
    graph = read(graph_path, ga["payload_sha256"])
    contract_path = OWNER/"successors/joint-thermal-dispatch-v1/input-contract.json"
    contract = read(contract_path, CONTRACT)
    protocol = read(OWNER/"successors/joint-thermal-dispatch-v1/protocol.json")
    require(graph["artifact_id"] == digest({k: v for k, v in graph.items() if k != "artifact_id"}) and
            admission["admission_id"] == digest({k: v for k, v in admission.items() if k != "admission_id"}) and
            study["run_id"] == digest({k: v for k, v in study.items() if k != "run_id"}), "semantic artifact/run identity differs")
    producer = contract["producer_contract"]
    require(graph["source_binding"] == producer["source_binding"] and graph["protocol_sha256"] == digest(graph["protocol"]) == producer["producer_protocol_sha256"], "producer source/protocol differs")
    require(admission["implementation_sha256"] == contract["admission_implementation_sha256"] and
            admission["source_contract_sha256"] == contract["admission_source_contract_sha256"] and
            admission["producer_source_binding"] == graph["source_binding"] and
            admission["producer_payload_file_sha256"] == file_sha(graph_path) and admission["producer_payload_canonical_sha256"] == digest(graph) and
            admission["producer_artifact_id"] == graph["artifact_id"], "admission producer binding differs")
    require(admission["admitted"] is True and admission["admission_status"] == "admitted" and admission["issues"] == [] and
            admission["cases"] == graph["cases"] and len(admission["cases"]) == 3 and graph["units"] == admission["units"] == UNITS and
            graph["path_requirements"] == admission["complete_delivery_requirements"] == producer["path_requirements"],
            "admission was denied or filtered/changed graph cases/units/service boundary")
    require(study["input_contract_sha256"] == CONTRACT and study["admission_id"] == admission["admission_id"] and
            study["admission_file_sha256"] == file_sha(args.admission) and study["protocol_sha256"] == digest(protocol), "study input/protocol differs")
    freezes = {}
    for name, root in (("EN-03", OWNER/"successors/joint-thermal-dispatch-v1"),
                       ("EN-04", OWNER.parent/"thermal-efficiency/successors/thermal-transition-graph-v1"),
                       ("EN-05", OWNER.parent/"demand-flexibility/successors/thermal-transition-admission-v1")):
        frozen = read(root/"freeze.json")
        for filename, expected in frozen["files"].items():
            require(file_sha(root/filename) == expected, "frozen computational source changed: "+filename)
        freezes[name] = file_sha(root/"freeze.json")
    frozen3 = read(OWNER/"successors/joint-thermal-dispatch-v1/freeze.json")
    require(study["source_binding"] == {**frozen3["native_sources"], "successors/joint-thermal-dispatch-v1/optimizer.py": CORE}, "study computational source differs")
    for name, expected in study["source_binding"].items():
        require(file_sha(OWNER/name) == expected, "actual native/optimizer source changed")
    envelope(ga, graph_path, graph, "EN-04", graph["artifact_id"], graph["source_binding"]["implementation_sha256"],
             ["EN-04:"+graph["source_binding"]["v1_artifact_id"]], "ThermalTransitionGraph")
    envelope(aa, args.admission, admission, "EN-05", admission["admission_id"], admission["implementation_sha256"],
             ["EN-04:"+graph["artifact_id"]], "ThermalTransitionAdmission")
    envelope(sa, args.study, study, "EN-03", study["run_id"], CORE, ["EN-05:"+admission["admission_id"]], "JointThermalDispatchComparison")
    for value in (graph, admission, study):
        require(value["evidence_class"] == "simulated" and value["empirical_validation"] is False and value["control_authority"] == "none",
                "physical/empirical authority promotion")
    dseal, aseal = read(args.dispatch_seal), read(args.admission_seal)
    require(digest(dseal) == study["input_seal_canonical_sha256"] and dseal["admission_file_sha256"] == file_sha(args.admission) and
            dseal["admission_canonical_sha256"] == digest(admission) and dseal["admission_id"] == admission["admission_id"] and
            dseal["input_contract_sha256"] == CONTRACT, "dispatch input seal differs")
    require(digest(aseal) == admission["input_seal_canonical_sha256"] and aseal["producer_payload_file_sha256"] == file_sha(graph_path) and
            aseal["producer_payload_canonical_sha256"] == digest(graph) and aseal["producer_artifact_id"] == graph["artifact_id"] and
            aseal["source_contract_sha256"] == contract["admission_source_contract_sha256"], "admission input seal differs")
    require(instant(producer["start_utc"]) <= instant(study["logical_selection_time"]) <= instant(producer["start_utc"])+timedelta(seconds=60), "logical selection time differs")
    cases = {case["scenario_id"]: case for case in admission["cases"]}
    require(list(cases) == producer["case_order"], "three-case order differs")
    edge_counts = {True: 0, False: 0}
    for name, case in cases.items():
        bound = producer["cases"][name]
        require(digest(case["plant"]) == bound["plant_configuration_sha256"] and digest(case["scenario"]) == bound["scenario_sha256"] and
                digest(case["scenario"]["intervals"]) == case["forcing_sha256"] == bound["forcing_sha256"] and len(case["hours"]) == 48, "fixed case/hardware/forcing differs")
        for index, hour in enumerate(case["hours"]):
            require(hour["hour_index"] == index and len(hour["edges"]) == 49, "complete hourly matrix differs")
            forcing = case["scenario"]["intervals"][index]
            require(all(hour[key] == forcing[key] for key in
                        ("start_utc", "end_utc", "forecast_issued_utc", "outdoor_c", "internal_kw", "price_eur_kwh")) and
                    instant(hour["start_utc"]) == instant(producer["start_utc"])+timedelta(hours=index) and
                    instant(hour["end_utc"]) == instant(producer["start_utc"])+timedelta(hours=index+1),
                    "hour metadata differs from fixed forcing/chronology")
            for offset, edge in enumerate(hour["edges"]):
                require((edge["source_state"], edge["target_state"]) == divmod(offset, 7) and type(edge["valid"]) is bool and
                        edge["edge_id"] == digest({k: v for k, v in edge.items() if k != "edge_id"}), "complete edge identity/order differs")
                edge_counts[edge["valid"]] += 1
    expected_counts = {"scheduled_cases": 3, "scheduled_hours": 144, "scheduled_edges": 7056,
                       "verified_hours": 144, "verified_edges": 7056, "valid_edges": edge_counts[True], "refused_edges": edge_counts[False]}
    require(admission["counts"] == expected_counts and graph["scheduled_cases"] == 3 and graph["scheduled_hours"] == 144 and
            graph["scheduled_transitions"] == graph["attempted_transitions"] == 7056, "producer/admission denominators differ")
    rows = study["rows"]
    keys = [(r["scenario_id"], r["grid_limit_kw"], r["arm"]) for r in rows]
    require(len(keys) == len(set(keys)) == study["scheduled_rows"] == study["processed_rows"] == 12 and
            set(keys) == {(n, g, a) for n in cases for g in (4., 2.) for a in ("coordinate_one_sweep", "joint")} and
            study["scheduled_dispatch_slots"] == 2304, "registered12-row matrix differs")
    bus_count = thermal_count = 0
    row_map = {}
    for row in rows:
        require(row["scheduled_slots"] == 192 and type(row["integrated_service_valid"]) is bool, "row denominator/status differs")
        name, grid = row["scenario_id"], row["grid_limit_kw"]
        if "physical_asset_id" in row:
            require(row["physical_asset_id"] == cases[name]["physical_asset_id"], "selected physical asset differs")
        row_map[name, grid, row["arm"]] = row
        if "thermal_replay" in row:
            edges, computed = thermal_replay(cases[name], row, audit)
            _, quarters = bus_replay(cases[name], row, edges, audit)
            thermal_count += computed
            bus_count += quarters
        else:
            require(not row["integrated_service_valid"] and row["executed_slots"] == 0 and row["score"] is None and not row.get("ledger"), "failed/infeasible row fabricated a dispatch")
    require(study["executed_dispatch_slots"] == sum(r["executed_slots"] for r in rows) == bus_count and
            study["full_service_rows"] == sum(r["integrated_service_valid"] for r in rows) and
            study["finite_graph_infeasible_rows"] == sum(r["status"] == "finite_graph_infeasible" for r in rows), "study execution/service disposition totals differ")
    conditions, pairs = study["conditions"], study["paired_comparisons"]
    require(len(conditions) == len(pairs) == 6 and len({(c["scenario_id"], c["grid_limit_kw"]) for c in conditions}) == 6,
            "six-condition/pair denominator differs")
    total_windows = 0
    for condition, pair in zip(conditions, pairs):
        name, grid = condition["scenario_id"], condition["grid_limit_kw"]
        require((pair["scenario_id"], pair["grid_limit_kw"]) == (name, grid), "paired condition identity differs")
        current = [row_map[name, grid, arm] for arm in ("coordinate_one_sweep", "joint")]
        if condition["bounds"] is not None:
            total_windows += verify_bounds(cases[name], condition, audit)
        if condition["shared_feasibility"] is False:
            require(condition["status"] == "complete_finite_graph_infeasible" and all(r["status"] == "finite_graph_infeasible" for r in current) and
                    condition["conditional_energy_bound_violated"] is bool(condition["violated_bound_windows"]) and
                    condition["physical_impossibility"].startswith("not established"), "common finite infeasibility was promoted or changed")
        if pair["eligible"]:
            require(condition["status"] == "selected_paths_executed" and all(r["integrated_service_valid"] for r in current), "ineligible rows entered comparison")
            seed = path_cost(cases[name], condition["seed"], grid)
            thermal = path_cost(cases[name], condition["thermal_coordinate"], grid)
            coordinate, joint = current
            require(condition["thermal_coordinate"]["battery_states"] == condition["seed"]["battery_states"] and
                    coordinate["thermal_path"] == condition["thermal_coordinate"]["thermal_states"],
                    "coordinate sweep changed its fixed full battery/thermal block")
            cf, jf = exact(coordinate["selected_objective_exact"]), exact(joint["selected_objective_exact"])
            require(jf <= cf <= thermal <= seed and condition["shared_feasibility"] is True and not condition["violated_bound_windows"], "exact objective inclusion or bound contradiction")
            gap = cf-jf
            require(exact(pair["import_reduction_exact"]) == gap and pair["strict_stored_weight_improvement"] is (gap > 0) and
                    pair["strict_beyond_arithmetic_support"] is (gap > F(1, 10**8)), "exact paired objective/classification differs")
            audit.near(pair["import_reduction_kwh"], gap, "paired_import_gap")
            terms = {"thermal_electricity": fraction(coordinate["thermal_electrical_kwh"])-fraction(joint["thermal_electrical_kwh"])}
            for term, key in (("battery_conversion_loss", "conversion_loss_kwh"), ("plain_export", "exported_kwh"), ("curtailment", "curtailed_kwh")):
                terms[term] = fraction(coordinate["score"][key])-fraction(joint["score"][key])
            for key, value in terms.items():
                audit.near(pair["grid_energy_difference_terms_kwh"][key], value, "paired_decomposition")
            require(abs(gap-sum(terms.values(), F(0))) <= F(1, 10**8), "matched-stock grid energy decomposition fails")
            audit.near(pair["difference_balance_residual_kwh"], gap-sum(terms.values(), F(0)), "difference_balance_residual")
            for key, value in (("event_peak_reduction_kw", fraction(coordinate["event_grid_peak_kw"])-fraction(joint["event_grid_peak_kw"])),
                    ("post_event_24h_import_difference_kwh", fraction(joint["recovery_grid_import_kwh"])-fraction(coordinate["recovery_grid_import_kwh"])),
                    ("native_cost_objective_reduction", fraction(coordinate["score"]["objective"])-fraction(joint["score"]["objective"]))):
                audit.near(pair[key], value, "paired_secondary")
        else:
            require(pair["import_reduction_kwh"] is None and pair["import_reduction_exact"] is None, "failed pair received an estimate")
    require(study["error_conditions"] == sum(c["status"] in ("algorithm_or_execution_error", "selected_path_replay_failed") for c in conditions), "error-condition denominator differs")
    return {"schema_version": "joint-thermal-capture-independent-accounting/1.0.0", "status": "PASS_CAPTURE_ACCOUNTING",
            "input_sha256": {key: file_sha(path) for key, path in input_paths.items()}, "graph_payload_sha256": file_sha(graph_path),
            "input_seal_sha256": {"admission_raw": file_sha(args.admission_seal), "dispatch_raw": file_sha(args.dispatch_seal)},
            "computational_freeze_sha256": freezes, "checker_sha256": file_sha(Path(__file__)),
            "rows": 12, "conditions": 6, "native_bus_quarters_checked": bus_count, "carried_thermal_hours_checked": thermal_count,
            "bound_windows_checked": total_windows, "valid_edges": edge_counts[True], "refused_edges": edge_counts[False],
            "full_service_rows": study["full_service_rows"], "finite_graph_infeasible_rows": study["finite_graph_infeasible_rows"],
            "retained_error_conditions": study["error_conditions"], "scalar_comparisons": audit.checks,
            "maximum_absolute_arithmetic_discrepancy_by_quantity": audit.errors,
            "decimal_context": {"precision": 70, "rounding": "ROUND_HALF_EVEN", "Emin": -999999, "Emax": 999999,
                "clamp": 0, "traps": ["InvalidOperation", "DivisionByZero", "Overflow"]},
            "imported_project_modules": [], "global_48h_optimization_research": False, "new_measurements": 0,
            "physical_validation": False, "source_copies": 0,
            "limits": ["Selected-path accounting, exact stored-weight objective and declared failure denominators; no global48h optimum search repeated.",
                       "All graph dispositions/IDs are bound; full independent physics of every unselected edge remains EN05 evidence.",
                       "Bounds are optimistic fixed20C model conditions, not equipment impossibility or continuous-feasibility certificates.",
                       "Source/raw/canonical pins are calculation bindings, not authorship authentication, empirical accuracy or operating authority."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("graph-artifact", "admission", "admission-artifact", "study", "study-artifact"):
        parser.add_argument("--"+name, type=Path, required=True)
        parser.add_argument("--"+name+"-sha256", required=True)
    parser.add_argument("--admission-seal", type=Path, required=True)
    parser.add_argument("--dispatch-seal", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    try:
        with localcontext(PRIVATE.copy()):
            result = capture(args)
        code = 0
    except Exception as exc:
        result = {"schema_version": "joint-thermal-capture-independent-accounting/1.0.0", "status": "FAIL",
                  "checker_sha256": file_sha(Path(__file__)), "error_type": type(exc).__name__, "reason": str(exc),
                  "global_48h_optimization_research": False, "new_measurements": 0, "physical_validation": False}
        code = 1
    if args.receipt:
        with args.receipt.open("xb") as stream:
            stream.write((json.dumps(result, sort_keys=True, indent=2, allow_nan=False)+"\n").encode())
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    raise SystemExit(code)


if __name__ == "__main__":
    main()
