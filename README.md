# Project Aetheris

Project Aetheris is a NASA hackathon-style mission-control tool for launch simulation and telemetry analysis. It models staged ascent guidance, orbit targeting, atmospheric dynamic pressure, telemetry logging, and mission validation dashboards using free local Python libraries.

It does not require paid APIs or cloud services to run.

## What It Shows

- Working guided low Earth orbit mission run
- PID-controlled vertical flight telemetry sandbox
- Legacy 2D gravity-turn trajectory sandbox
- Stage events, fuel burn, velocity, altitude, and dynamic pressure
- Mission outcome reporting for orbital insertion attempts
- Saved dashboard images for reliable judging/demo environments

## Quick Start

Create an environment and install dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Run the working mission-control flow:

```bash
python main.py
```

This saves the mission dashboard and opens it in your image viewer.

Choose a target orbit:

```bash
python main.py mission --target-km 200
```

Run without opening the dashboard window:

```bash
python main.py --no-open
```

Run the older experimental sandboxes:

```bash
python main.py demo
python main.py pid
python main.py orbit
```

Run the crosshair cat toy:

```bash
python main.py cat
```

The cat stays above other windows and follows the real cursor around the desktop. Click the cat to make it pounce. Press `W` for the snappier Windows-style animation or `M` for the smoother macOS-style spring animation. Press `Esc` while the cat is focused to close it. On macOS this runs through a native Swift overlay; on Windows it uses the standard Python desktop window toolkit.

## Outputs

- `mission_telemetry.csv` - working mission-control telemetry
- `mission_dashboard.png` - orbit validation dashboard
- `mission_report.md` - judge-friendly mission report
- `flight_telemetry.csv` - PID flight telemetry
- `flight_telemetry_dashboard.png` - PID telemetry dashboard
- `flight_telemetry_refactored.csv` - 2D launch telemetry
- `flight_profile_refactored.png` - 2D launch/orbit diagnostic dashboard
- `crosshair_cat.py` - local Windows/macOS-friendly animated cat toy

## Current Mission Status

The default `mission` mode reaches and validates a 200 km low Earth orbit. The older `orbit` mode remains as an experimental physics sandbox and can still fail, which is useful for showing failure detection and guidance analysis.

## Best Next Improvements

- Add a Streamlit or web dashboard for live mission playback.
- Add comparison runs for different guidance strategies.
- Add NASA dataset context, such as Earth atmosphere assumptions, orbital safety thresholds, or mission constraints from the hackathon challenge.
