"""Validation and simulation logic for the satellite power budget simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Sequence


LOW_MARGIN_BAND_PERCENT = 15.0


@dataclass
class SimulationResult:
    errors: List[str]
    warnings: List[str]
    summary: Dict[str, Any]
    scenario_rows: List[Dict[str, str]]
    timeline_rows: List[Dict[str, str]]
    event_rows: List[Dict[str, str]]


def simulate_dataset(dataset: Mapping[str, Any]) -> SimulationResult:
    """Validate the dataset and simulate all scenarios."""
    errors: List[str] = []
    warnings: List[str] = []

    platform = dataset["platform"]
    subsystems = dataset["subsystems"]
    scenarios = dataset["scenarios"]

    _validate_platform(platform, errors)
    _check_duplicate_ids(subsystems, "subsystems", errors)
    _check_duplicate_ids(scenarios, "scenarios", errors)

    subsystems_by_id = {subsystem["id"]: subsystem for subsystem in subsystems}
    for subsystem in subsystems:
        if not subsystem.get("modes"):
            errors.append(f"{subsystem['id']}: subsystem must declare at least one mode.")

    for scenario in scenarios:
        _validate_scenario(scenario, subsystems_by_id, errors)

    if errors:
        return SimulationResult(
            errors=errors,
            warnings=warnings,
            summary={
                "scenario_count": len(scenarios),
                "passing_count": 0,
                "error_count": len(errors),
                "warning_count": len(warnings),
            },
            scenario_rows=[],
            timeline_rows=[],
            event_rows=[],
        )

    scenario_rows: List[Dict[str, str]] = []
    timeline_rows: List[Dict[str, str]] = []
    event_rows: List[Dict[str, str]] = []

    for scenario in scenarios:
        scenario_result = _simulate_scenario(platform, subsystems_by_id, scenario)
        scenario_rows.append(scenario_result["scenario_row"])
        timeline_rows.extend(scenario_result["timeline_rows"])
        event_rows.extend(scenario_result["event_rows"])
        if scenario_result["minimum_soc_percent"] < float(platform["minimum_soc_percent"]):
            warnings.append(
                f"{scenario['id']}: minimum state of charge fell below reserve threshold."
            )

    scenario_rows.sort(key=lambda row: float(row["minimum_soc_percent"]))
    event_rows.sort(key=lambda row: (row["scenario_id"], float(row["time_min"])))
    summary = _build_summary(platform, scenario_rows, errors, warnings)
    return SimulationResult(
        errors=errors,
        warnings=warnings,
        summary=summary,
        scenario_rows=scenario_rows,
        timeline_rows=timeline_rows,
        event_rows=event_rows,
    )


def _check_duplicate_ids(records: Sequence[Mapping[str, Any]], label: str, errors: List[str]) -> None:
    seen = set()
    for record in records:
        record_id = record.get("id")
        if record_id in seen:
            errors.append(f"{label}: duplicate id '{record_id}' detected.")
        seen.add(record_id)


def _validate_platform(platform: Mapping[str, Any], errors: List[str]) -> None:
    for field in ("battery_capacity_wh", "initial_soc_percent", "minimum_soc_percent", "charge_efficiency", "discharge_efficiency"):
        value = platform.get(field)
        if not isinstance(value, (int, float)):
            errors.append(f"platform: '{field}' must be numeric.")
    if float(platform.get("battery_capacity_wh", 0)) <= 0:
        errors.append("platform: battery_capacity_wh must be greater than zero.")
    if not 0 <= float(platform.get("minimum_soc_percent", -1)) <= 100:
        errors.append("platform: minimum_soc_percent must be between 0 and 100.")
    if not 0 <= float(platform.get("initial_soc_percent", -1)) <= 100:
        errors.append("platform: initial_soc_percent must be between 0 and 100.")
    if float(platform.get("initial_soc_percent", 0)) < float(platform.get("minimum_soc_percent", 0)):
        errors.append("platform: initial_soc_percent must be greater than or equal to minimum_soc_percent.")
    for field in ("charge_efficiency", "discharge_efficiency"):
        value = float(platform.get(field, 0))
        if value <= 0 or value > 1:
            errors.append(f"platform: {field} must be in the range (0, 1].")


def _validate_scenario(
    scenario: Mapping[str, Any],
    subsystems_by_id: Mapping[str, Mapping[str, Any]],
    errors: List[str],
) -> None:
    orbit_period = int(scenario.get("orbit_period_min", 0))
    eclipse_duration = int(scenario.get("eclipse_duration_min", 0))
    sunlight_duration = orbit_period - eclipse_duration
    time_step = float(scenario.get("time_step_min", 0))
    solar_input = float(scenario.get("solar_input_w", -1))

    if orbit_period <= 0:
        errors.append(f"{scenario['id']}: orbit_period_min must be greater than zero.")
    if eclipse_duration < 0 or eclipse_duration >= orbit_period:
        errors.append(f"{scenario['id']}: eclipse_duration_min must be between 0 and orbit_period_min.")
    if int(scenario.get("orbit_count", 0)) <= 0:
        errors.append(f"{scenario['id']}: orbit_count must be greater than zero.")
    if time_step <= 0:
        errors.append(f"{scenario['id']}: time_step_min must be greater than zero.")
    if solar_input < 0:
        errors.append(f"{scenario['id']}: solar_input_w must be non-negative.")

    for phase_name, expected_duration in (
        ("sunlight_segments", sunlight_duration),
        ("eclipse_segments", eclipse_duration),
    ):
        segments = scenario.get(phase_name, [])
        actual_duration = sum(int(segment.get("duration_min", 0)) for segment in segments)
        if actual_duration != expected_duration:
            errors.append(
                f"{scenario['id']}: {phase_name} durations must sum to {expected_duration}, got {actual_duration}."
            )
        for segment in segments:
            duration = int(segment.get("duration_min", 0))
            if duration <= 0:
                errors.append(f"{scenario['id']}: segment '{segment.get('name')}' duration must be positive.")
            if duration % time_step != 0:
                errors.append(
                    f"{scenario['id']}: segment '{segment.get('name')}' duration must align with time_step_min."
                )
            modes = segment.get("modes", {})
            for subsystem_id, mode_name in modes.items():
                subsystem = subsystems_by_id.get(subsystem_id)
                if subsystem is None:
                    errors.append(f"{scenario['id']}: unknown subsystem '{subsystem_id}'.")
                    continue
                if mode_name not in subsystem.get("modes", {}):
                    errors.append(
                        f"{scenario['id']}: subsystem '{subsystem_id}' does not define mode '{mode_name}'."
                    )


def _simulate_scenario(
    platform: Mapping[str, Any],
    subsystems_by_id: Mapping[str, Mapping[str, Any]],
    scenario: Mapping[str, Any],
) -> Dict[str, Any]:
    capacity_wh = float(platform["battery_capacity_wh"])
    minimum_soc = float(platform["minimum_soc_percent"])
    battery_wh = capacity_wh * float(platform["initial_soc_percent"]) / 100.0
    charge_eff = float(platform["charge_efficiency"])
    discharge_eff = float(platform["discharge_efficiency"])
    time_step_min = float(scenario["time_step_min"])
    time_step_h = time_step_min / 60.0
    solar_input_w = float(scenario["solar_input_w"])

    min_battery_wh = battery_wh
    total_generation_wh = 0.0
    total_load_wh = 0.0
    timeline_rows: List[Dict[str, str]] = []
    event_rows: List[Dict[str, str]] = []
    low_band_active = False
    absolute_minute = 0.0

    for orbit_index in range(1, int(scenario["orbit_count"]) + 1):
        for phase_name, segments, generation_w in (
            ("sunlight", scenario["sunlight_segments"], solar_input_w),
            ("eclipse", scenario["eclipse_segments"], 0.0),
        ):
            for segment in segments:
                duration = int(segment["duration_min"])
                steps = int(duration / time_step_min)
                for _ in range(steps):
                    load_w = _compute_load(segment["modes"], subsystems_by_id)
                    total_generation_wh += generation_w * time_step_h
                    total_load_wh += load_w * time_step_h

                    if generation_w >= load_w:
                        battery_wh += (generation_w - load_w) * time_step_h * charge_eff
                    else:
                        battery_wh -= (load_w - generation_w) * time_step_h / discharge_eff

                    battery_wh = max(0.0, min(capacity_wh, battery_wh))
                    min_battery_wh = min(min_battery_wh, battery_wh)
                    soc_percent = (battery_wh / capacity_wh) * 100.0
                    margin_percent = soc_percent - minimum_soc
                    deficit_w = generation_w - load_w

                    timeline_rows.append(
                        {
                            "scenario_id": scenario["id"],
                            "scenario_name": scenario["name"],
                            "time_min": f"{absolute_minute:.0f}",
                            "orbit": str(orbit_index),
                            "phase": phase_name,
                            "segment": segment["name"],
                            "generation_w": f"{generation_w:.1f}",
                            "load_w": f"{load_w:.1f}",
                            "net_power_w": f"{deficit_w:.1f}",
                            "battery_wh": f"{battery_wh:.2f}",
                            "soc_percent": f"{soc_percent:.2f}",
                        }
                    )

                    threshold = minimum_soc + LOW_MARGIN_BAND_PERCENT
                    in_low_band = soc_percent <= threshold
                    if in_low_band and not low_band_active:
                        event_rows.append(
                            {
                                "scenario_id": scenario["id"],
                                "scenario_name": scenario["name"],
                                "time_min": f"{absolute_minute:.0f}",
                                "orbit": str(orbit_index),
                                "phase": phase_name,
                                "segment": segment["name"],
                                "soc_percent": f"{soc_percent:.2f}",
                                "margin_percent": f"{margin_percent:.2f}",
                                "net_power_w": f"{deficit_w:.1f}",
                            }
                        )
                    low_band_active = in_low_band
                    absolute_minute += time_step_min

    minimum_soc_percent = (min_battery_wh / capacity_wh) * 100.0
    final_soc_percent = (battery_wh / capacity_wh) * 100.0
    scenario_row = {
        "scenario_id": scenario["id"],
        "scenario_name": scenario["name"],
        "orbit_count": str(scenario["orbit_count"]),
        "solar_input_w": f"{solar_input_w:.1f}",
        "minimum_soc_percent": f"{minimum_soc_percent:.2f}",
        "final_soc_percent": f"{final_soc_percent:.2f}",
        "minimum_margin_percent": f"{minimum_soc_percent - minimum_soc:.2f}",
        "generated_wh": f"{total_generation_wh:.2f}",
        "load_wh": f"{total_load_wh:.2f}",
        "status": "pass" if minimum_soc_percent >= minimum_soc else "fail",
    }
    return {
        "scenario_row": scenario_row,
        "timeline_rows": timeline_rows,
        "event_rows": event_rows,
        "minimum_soc_percent": minimum_soc_percent,
    }


def _compute_load(
    modes: Mapping[str, str], subsystems_by_id: Mapping[str, Mapping[str, Any]]
) -> float:
    return sum(float(subsystems_by_id[subsystem_id]["modes"][mode_name]) for subsystem_id, mode_name in modes.items())


def _build_summary(
    platform: Mapping[str, Any],
    scenario_rows: Sequence[Mapping[str, str]],
    errors: Sequence[str],
    warnings: Sequence[str],
) -> Dict[str, Any]:
    passing = sum(1 for row in scenario_rows if row["status"] == "pass")
    worst = min(scenario_rows, key=lambda row: float(row["minimum_soc_percent"]))
    return {
        "satellite_name": platform["satellite_name"],
        "scenario_count": len(scenario_rows),
        "passing_count": passing,
        "failing_count": len(scenario_rows) - passing,
        "worst_scenario_id": worst["scenario_id"],
        "worst_scenario_name": worst["scenario_name"],
        "worst_minimum_soc_percent": worst["minimum_soc_percent"],
        "error_count": len(errors),
        "warning_count": len(warnings),
    }

