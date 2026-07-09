import argparse
import csv
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run_step(label, command, *, force_static_plots=True):
    env = os.environ.copy()
    if force_static_plots:
        env.setdefault("MPLBACKEND", "Agg")
    env.setdefault("MPLCONFIGDIR", str(ROOT / ".matplotlib-cache"))

    print(f"\n=== {label} ===", flush=True)
    completed = subprocess.run(command, cwd=ROOT, env=env, text=True)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def load_last_row(path):
    with path.open(newline="") as csv_file:
        rows = csv.DictReader(csv_file)
        last = None
        for row in rows:
            last = row
    return last or {}


def print_pid_summary():
    row = load_last_row(ROOT / "flight_telemetry.csv")
    if not row:
        return

    print("\n=== PID Hover Summary ===")
    print(f"Final altitude: {float(row['altitude_m']):.1f} m")
    print(f"Final velocity: {float(row['velocity_ms']):.2f} m/s")
    print(f"Fuel remaining: {float(row['fuel_kg']):.1f} kg")
    print(f"Target tracking error: {float(row['altitude_m']) - 5000.0:.1f} m")
    print("Dashboard: flight_telemetry_dashboard.png")


def print_orbit_summary():
    path = ROOT / "flight_telemetry_refactored.csv"
    if not path.exists():
        return

    with path.open(newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))

    if not rows:
        return

    final = rows[-1]
    peak_altitude = max(float(row["altitude"]) for row in rows)
    peak_q = max(float(row["dynamic_pressure"]) for row in rows)
    final_perigee = final.get("perigee_altitude") or ""
    final_ecc = final.get("eccentricity") or ""

    orbit_achieved = False
    if final_perigee and final_ecc:
        orbit_achieved = float(final_perigee) >= 140_000.0 and float(final_ecc) < 0.01

    print("\n=== 2D Mission Summary ===")
    print(f"Orbit achieved: {'yes' if orbit_achieved else 'no'}")
    print(f"Peak altitude: {peak_altitude / 1000.0:.1f} km")
    print(f"Final altitude: {float(final['altitude']) / 1000.0:.1f} km")
    print(f"Final velocity: {float(final['velocity_magnitude']):.1f} m/s")
    print(f"Max dynamic pressure: {peak_q / 1000.0:.1f} kPa")
    print("Trajectory dashboard: flight_profile_refactored.png")


def main():
    parser = argparse.ArgumentParser(description="Project Aetheris mission runner.")
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("mission", "demo", "pid", "orbit", "cat"),
        default="mission",
        help="Run the mission flow, legacy demos, PID telemetry, 2D trajectory, or crosshair cat toy.",
    )
    parser.add_argument("--target-km", type=float, default=200.0, help="Target circular orbit altitude for mission mode.")
    parser.add_argument("--no-open", action="store_true", help="Save mission outputs without opening the dashboard image.")
    args = parser.parse_args()

    python = sys.executable

    if args.mode == "cat":
        run_step("Crosshair cat", [python, "crosshair_cat.py"], force_static_plots=False)
        return

    if args.mode == "mission":
        command = [python, "mission_control.py", "--target-km", str(args.target_km)]
        if args.no_open:
            command.append("--no-open")
        run_step("Mission-control run", command)
        print("\nProject Aetheris mission run complete.")
        return

    if args.mode in ("demo", "pid"):
        run_step("PID telemetry simulation", [python, "test_telemetry.py"])
        run_step("PID telemetry dashboard", [python, "plot_telemetry.py"])
        print_pid_summary()

    if args.mode in ("demo", "orbit"):
        run_step("2D launch trajectory simulation", [python, "trajectory_2D.py"])
        print_orbit_summary()

    print("\nProject Aetheris demo complete.")


if __name__ == "__main__":
    main()
