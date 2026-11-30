from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal


Mode = Literal["constant-power", "constant-current"]


@dataclass(frozen=True)
class FeederConfig:
    chargers: int = 20
    charger_kw: float = 7.0
    charging_start_hour: int = 18
    charging_duration_hours: int = 4


def ev_demand_profile(config: FeederConfig) -> list[float]:
    """Illustrative aggregate charger demand (kW) by hour, with unit total energy."""
    if config.chargers <= 0 or config.charger_kw <= 0:
        raise ValueError("chargers and charger_kw must be positive")
    if not 0 <= config.charging_start_hour < 24 or not 1 <= config.charging_duration_hours <= 24:
        raise ValueError("invalid charging window")
    profile = [0.0] * 24
    per_hour = config.chargers * config.charger_kw / config.charging_duration_hours
    for offset in range(config.charging_duration_hours):
        profile[(config.charging_start_hour + offset) % 24] = per_hour
    return profile


def charging_power_kw(nominal_kw: float, voltage_pu: float, mode: Mode) -> float:
    if nominal_kw < 0 or voltage_pu <= 0:
        raise ValueError("nominal power must be non-negative and voltage must be positive")
    if mode == "constant-power":
        return nominal_kw
    if mode == "constant-current":
        return nominal_kw * voltage_pu
    raise ValueError(f"unknown charging mode: {mode}")


def illustrative_base_load_profile() -> list[float]:
    """A synthetic daily multiplier; it is not a measured Melbourne load trace."""
    hours = range(24)
    values = [0.68 + 0.18 * math.exp(-((hour - 8) / 3) ** 2) + 0.32 * math.exp(-((hour - 19) / 4) ** 2) for hour in hours]
    peak = max(values)
    return [value / peak for value in values]


def run_case33(config: FeederConfig, mode: Mode):
    """Run a simple active-power profile through pandapower's IEEE 33-bus case."""
    try:
        import pandapower as pp
        import pandapower.networks as pn
    except ImportError as exc:
        raise RuntimeError("Install requirements.txt to run the pandapower feeder model") from exc

    net = pn.case33bw()
    base_p = net.load.p_mw.copy()
    base_q = net.load.q_mvar.copy()
    buses = [bus for bus in (21, 22, 23, 24, 25) if bus in net.bus.index]
    if not buses:
        raise RuntimeError("The selected IEEE 33-bus network has no expected EV buses")
    ev_load_indices = [
        pp.create_load(net, bus=bus, p_mw=0.0, q_mvar=0.0, name=f"EV bus {bus}") for bus in buses
    ]
    profile = ev_demand_profile(config)
    base_profile = illustrative_base_load_profile()
    rows = []

    for hour in range(24):
        net.load.loc[base_p.index, "p_mw"] = base_p * base_profile[hour]
        net.load.loc[base_q.index, "q_mvar"] = base_q * base_profile[hour]
        total_kw = profile[hour]
        initial_share = total_kw / len(ev_load_indices) / 1000
        for index in ev_load_indices:
            net.load.at[index, "p_mw"] = initial_share
        pp.runpp(net, numba=False)
        for index in ev_load_indices:
            bus = int(net.load.at[index, "bus"])
            voltage = float(net.res_bus.at[bus, "vm_pu"])
            net.load.at[index, "p_mw"] = charging_power_kw(initial_share * 1000, voltage, mode) / 1000
        pp.runpp(net, numba=False)
        rows.append({
            "hour": hour,
            "charging_mode": mode,
            "ev_demand_kw": float(net.load.loc[ev_load_indices, "p_mw"].sum() * 1000),
            "minimum_voltage_pu": float(net.res_bus.vm_pu.min()),
        })
    return rows

