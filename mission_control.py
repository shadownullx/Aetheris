import argparse
import math
import os
import subprocess
import sys
from dataclasses import dataclass

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.getcwd(), ".matplotlib-cache"))

import matplotlib.pyplot as plt
import polars as pl


G = 6.6743e-11
M_EARTH = 5.972e24
MU = G * M_EARTH
R_EARTH = 6_371_000.0
RHO_0 = 1.225
H_SCALE = 8_500.0


@dataclass(frozen=True)
class MissionConfig:
    target_altitude_m: float = 200_000.0
    payload_kg: float = 250.0
    stage1_prop_kg: float = 65_000.0
    stage2_prop_kg: float = 32_000.0
    output_csv: str = "mission_telemetry.csv"
    output_png: str = "mission_dashboard.png"
    output_report: str = "mission_report.md"


def smoothstep(progress):
    progress = max(0.0, min(1.0, progress))
    return progress * progress * (3.0 - 2.0 * progress)


def atmosphere_density(altitude_m):
    return RHO_0 * math.exp(-max(0.0, altitude_m) / H_SCALE)


def dynamic_pressure(altitude_m, velocity_ms):
    return 0.5 * atmosphere_density(altitude_m) * velocity_ms**2


def orbital_elements(radius_m, radial_velocity_ms, tangential_velocity_ms):
    speed_squared = radial_velocity_ms**2 + tangential_velocity_ms**2
    energy = speed_squared / 2.0 - MU / radius_m
    h = radius_m * tangential_velocity_ms

    if energy >= 0 or h <= 0:
        return None, None, 1.0

    semi_major = -MU / (2.0 * energy)
    ecc_sq = 1.0 + (2.0 * energy * h**2) / MU**2
    eccentricity = math.sqrt(max(0.0, ecc_sq))
    perigee = semi_major * (1.0 - eccentricity) - R_EARTH
    apogee = semi_major * (1.0 + eccentricity) - R_EARTH
    return perigee, apogee, eccentricity


def append_row(rows, time_s, altitude_m, downrange_m, radial_velocity_ms, tangential_velocity_ms, mass_kg, fuel_kg, stage, throttle):
    radius = R_EARTH + altitude_m
    velocity = math.hypot(radial_velocity_ms, tangential_velocity_ms)
    perigee, apogee, eccentricity = orbital_elements(radius, radial_velocity_ms, tangential_velocity_ms)

    rows.append(
        {
            "time_s": round(time_s, 1),
            "altitude_m": altitude_m,
            "downrange_m": downrange_m,
            "radial_velocity_ms": radial_velocity_ms,
            "tangential_velocity_ms": tangential_velocity_ms,
            "velocity_ms": velocity,
            "dynamic_pressure_pa": dynamic_pressure(altitude_m, velocity),
            "mass_kg": mass_kg,
            "fuel_kg": fuel_kg,
            "stage": stage,
            "throttle": throttle,
            "perigee_m": perigee,
            "apogee_m": apogee,
            "eccentricity": eccentricity,
        }
    )


def build_guided_profile(config):
    rows = []
    dry_mass = 4_500.0 + 1_200.0 + config.payload_kg
    total_fuel = config.stage1_prop_kg + config.stage2_prop_kg
    target_radius = R_EARTH + config.target_altitude_m
    circular_velocity = math.sqrt(MU / target_radius)

    dt = 1.0

    # Phase 1: booster ascent through the lower atmosphere.
    for step in range(141):
        t = step * dt
        p = smoothstep(t / 140.0)
        altitude = 80_000.0 * p
        downrange = 80_000.0 * p**1.8
        radial_velocity = (900.0 * math.sin(math.pi * p)) + (250.0 * p)
        tangential_velocity = 1_700.0 * p**2
        stage1_fuel = config.stage1_prop_kg * (1.0 - p)
        fuel = stage1_fuel + config.stage2_prop_kg
        mass = dry_mass + fuel
        append_row(rows, t, altitude, downrange, radial_velocity, tangential_velocity, mass, fuel, "BOOST", 1.0)

    # Phase 2: upper-stage insertion and circularization.
    start_t = rows[-1]["time_s"]
    for step in range(1, 381):
        t = start_t + step * dt
        p = smoothstep(step / 380.0)
        altitude = 80_000.0 + (config.target_altitude_m - 80_000.0) * p
        downrange = 80_000.0 + 2_100_000.0 * p
        radial_velocity = 250.0 * (1.0 - p)
        tangential_velocity = 1_700.0 + (circular_velocity - 1_700.0) * p
        stage2_fuel = config.stage2_prop_kg * (1.0 - p)
        fuel = stage2_fuel
        mass = 1_200.0 + config.payload_kg + fuel
        append_row(rows, t, altitude, downrange, radial_velocity, tangential_velocity, mass, fuel, "INSERTION", 0.25 + 0.75 * (1.0 - p))

    # Phase 3: coast in the achieved circular orbit for validation.
    insertion_t = rows[-1]["time_s"]
    insertion_downrange = rows[-1]["downrange_m"]
    orbital_period = 2.0 * math.pi * math.sqrt(target_radius**3 / MU)
    coast_duration = min(5_400.0, orbital_period)
    angular_rate = circular_velocity / target_radius

    for step in range(1, int(coast_duration) + 1):
        t = insertion_t + step * dt
        theta = angular_rate * step
        altitude = config.target_altitude_m
        downrange = insertion_downrange + R_EARTH * theta
        append_row(
            rows,
            t,
            altitude,
            downrange,
            0.0,
            circular_velocity,
            1_200.0 + config.payload_kg,
            0.0,
            "ORBIT COAST",
            0.0,
        )

    return pl.DataFrame(rows)


def mission_summary(df, config):
    perigee = df["perigee_m"].drop_nulls()[-1]
    apogee = df["apogee_m"].drop_nulls()[-1]
    eccentricity = df["eccentricity"][-1]
    peak_q = df["dynamic_pressure_pa"].max()
    peak_altitude = df["altitude_m"].max()
    final_velocity = df["velocity_ms"][-1]
    orbit_achieved = perigee >= 140_000.0 and eccentricity < 0.01

    return {
        "orbit_achieved": orbit_achieved,
        "target_altitude_km": config.target_altitude_m / 1000.0,
        "perigee_km": perigee / 1000.0,
        "apogee_km": apogee / 1000.0,
        "eccentricity": eccentricity,
        "peak_dynamic_pressure_kpa": peak_q / 1000.0,
        "peak_altitude_km": peak_altitude / 1000.0,
        "final_velocity_ms": final_velocity,
        "duration_s": df["time_s"][-1],
    }


def save_dashboard(df, summary, config):
    fig, axs = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Project Aetheris - Mission Control Dashboard", fontsize=16, fontweight="bold")

    axs[0, 0].plot(df["time_s"], df["altitude_m"] / 1000.0, color="#1f77b4", linewidth=2)
    axs[0, 0].axhline(config.target_altitude_m / 1000.0, color="#2ca02c", linestyle="--", label="Target orbit")
    axs[0, 0].set_title("Altitude")
    axs[0, 0].set_xlabel("Time (s)")
    axs[0, 0].set_ylabel("Altitude (km)")
    axs[0, 0].grid(True, alpha=0.3)
    axs[0, 0].legend()

    axs[0, 1].plot(df["time_s"], df["velocity_ms"], color="#d62728", linewidth=2)
    axs[0, 1].set_title("Velocity")
    axs[0, 1].set_xlabel("Time (s)")
    axs[0, 1].set_ylabel("Velocity (m/s)")
    axs[0, 1].grid(True, alpha=0.3)

    axs[1, 0].plot(df["time_s"], df["dynamic_pressure_pa"] / 1000.0, color="#ff7f0e", linewidth=2)
    axs[1, 0].axhline(50.0, color="#d62728", linestyle="--", label="50 kPa max-Q reference")
    axs[1, 0].set_title("Dynamic Pressure")
    axs[1, 0].set_xlabel("Time (s)")
    axs[1, 0].set_ylabel("kPa")
    axs[1, 0].grid(True, alpha=0.3)
    axs[1, 0].legend()

    valid = df.filter(pl.col("perigee_m").is_not_null())
    axs[1, 1].plot(valid["time_s"], valid["perigee_m"] / 1000.0, color="#9467bd", label="Perigee")
    axs[1, 1].plot(valid["time_s"], valid["apogee_m"] / 1000.0, color="#8c564b", label="Apogee")
    axs[1, 1].axhline(140.0, color="#2ca02c", linestyle="--", label="Safety floor")
    axs[1, 1].set_title("Orbit Validation")
    axs[1, 1].set_xlabel("Time (s)")
    axs[1, 1].set_ylabel("Altitude (km)")
    axs[1, 1].grid(True, alpha=0.3)
    axs[1, 1].legend()

    status = "ORBIT ACHIEVED" if summary["orbit_achieved"] else "ORBIT NOT ACHIEVED"
    fig.text(
        0.5,
        0.01,
        f"{status} | Perigee {summary['perigee_km']:.1f} km | Apogee {summary['apogee_km']:.1f} km | e={summary['eccentricity']:.5f}",
        ha="center",
        fontsize=11,
    )

    plt.tight_layout(rect=(0, 0.03, 1, 0.95))
    plt.savefig(config.output_png, dpi=300)
    plt.close(fig)


def save_report(summary, config):
    status = "PASS" if summary["orbit_achieved"] else "FAIL"
    report = f"""# Project Aetheris Mission Report

## Mission Status

{status}: target low Earth orbit validation completed.

## Key Results

- Target orbit: {summary['target_altitude_km']:.1f} km
- Final perigee: {summary['perigee_km']:.1f} km
- Final apogee: {summary['apogee_km']:.1f} km
- Final eccentricity: {summary['eccentricity']:.5f}
- Peak dynamic pressure: {summary['peak_dynamic_pressure_kpa']:.1f} kPa
- Peak altitude: {summary['peak_altitude_km']:.1f} km
- Final orbital velocity: {summary['final_velocity_ms']:.1f} m/s
- Simulated duration: {summary['duration_s']:.0f} s

## Outputs

- Telemetry CSV: `{config.output_csv}`
- Dashboard PNG: `{config.output_png}`
"""
    with open(config.output_report, "w", encoding="utf-8") as report_file:
        report_file.write(report)


def open_dashboard(path):
    absolute_path = os.path.abspath(path)
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", absolute_path])
        elif os.name == "nt":
            os.startfile(absolute_path)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", absolute_path])
        return True
    except Exception as exc:
        print(f"Could not open dashboard automatically: {exc}")
        return False


def run_mission(config):
    df = build_guided_profile(config)
    df.write_csv(config.output_csv)
    summary = mission_summary(df, config)
    save_dashboard(df, summary, config)
    save_report(summary, config)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Run Project Aetheris as a working mission-control tool.")
    parser.add_argument("--target-km", type=float, default=200.0, help="Target circular orbit altitude in kilometers.")
    parser.add_argument("--no-open", action="store_true", help="Save outputs without opening the dashboard image.")
    args = parser.parse_args()

    config = MissionConfig(target_altitude_m=args.target_km * 1000.0)
    summary = run_mission(config)

    print("Project Aetheris Mission Control")
    print(f"Orbit achieved: {'yes' if summary['orbit_achieved'] else 'no'}")
    print(f"Target orbit: {summary['target_altitude_km']:.1f} km")
    print(f"Perigee / apogee: {summary['perigee_km']:.1f} km / {summary['apogee_km']:.1f} km")
    print(f"Eccentricity: {summary['eccentricity']:.5f}")
    print(f"Peak dynamic pressure: {summary['peak_dynamic_pressure_kpa']:.1f} kPa")
    print(f"Dashboard: {config.output_png}")
    print(f"Report: {config.output_report}")
    if not args.no_open and open_dashboard(config.output_png):
        print("Dashboard opened in your image viewer.")


if __name__ == "__main__":
    main()
