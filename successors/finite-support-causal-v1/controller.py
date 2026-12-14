"""A declared finite-support policy table, with current-only online inputs."""

from copy import deepcopy
from fractions import Fraction as Q
import math

FIELDS = ('slot', 'battery_energy_kwh', 'thermal_state_at_hour_start', 'base_load_kw', 'pv_kw', 'wind_kw', 'grid_limit_kw', 'outdoor_c', 'internal_kw')


def validate(observation):
    if not isinstance(observation, dict) or set(observation) != set(FIELDS): raise ValueError('exact current-only observation schema required')
    if type(observation['slot']) is not int or not 0 <= observation['slot'] < 192: raise ValueError('registered quarter slot required')
    if type(observation['thermal_state_at_hour_start']) is not int or not 0 <= observation['thermal_state_at_hour_start'] < 7: raise ValueError('thermal boundary state required')
    for key in FIELDS[1:]:
        value = observation[key]
        if type(value) not in (int, float, Q) or type(value) is float and not math.isfinite(value): raise ValueError('finite numeric current channels required')
    if not 0 <= observation['battery_energy_kwh'] <= 2: raise ValueError('current battery capacity bound')
    return tuple(Q(observation[key]) for key in FIELDS)


class Controller:
    def __init__(self, entries):
        self.entries = {}; self.selected = None; self.index = 0
        for item in deepcopy(entries):
            key = validate(item['initial_observation'])
            if key in self.entries: raise ValueError('finite support not identified by initial observation')
            self.entries[key] = item

    def act(self, observation):
        key = validate(observation)
        if observation['slot'] != self.index: raise ValueError('stale or out-of-order observation')
        selected = key if self.selected is None else self.selected
        if selected not in self.entries: raise ValueError('off-support current observation')
        entry = self.entries[selected]
        if not entry['feasible']: raise ValueError('source condition individually infeasible')
        step = entry['steps'][self.index]
        if key != validate(step['observation']): raise ValueError('off-support current observation or carried state')
        command = deepcopy(step['command'])
        self.selected = selected; self.index += 1
        return command
