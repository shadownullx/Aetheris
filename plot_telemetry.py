import os

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.getcwd(), ".matplotlib-cache"))

import polars as pl
import matplotlib.pyplot as plt

def generate_flight_dashboard():
    print("📊 Reading flight telemetry matrix...")
    
    # 1. Load the data using Polars
    try:
        df = pl.read_csv("flight_telemetry.csv")
    except FileNotFoundError:
        print("❌ Error: flight_telemetry.csv not found! Run test_telemetry.py first.")
        return

    # 2. Initialize a 2x2 grid for our Flight Dashboard
    fig, axs = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle("Project Aetheris - Flight Telemetry Dashboard", fontsize=16, fontweight='bold')

    # Subplot 1: Altitude Profile
    axs[0, 0].plot(df["time_s"], df["altitude_m"], color="blue", linewidth=2)
    axs[0, 0].axhline(y=5000, color="red", linestyle="--", label="Target Ceiling (5000m)")
    axs[0, 0].set_title("Altitude Profile")
    axs[0, 0].set_xlabel("Time (seconds)")
    axs[0, 0].set_ylabel("Altitude (meters)")
    axs[0, 0].grid(True)
    axs[0, 0].legend()

    # Subplot 2: Velocity Vector
    axs[0, 1].plot(df["time_s"], df["velocity_ms"], color="green", linewidth=2)
    axs[0, 1].set_title("Velocity Curve")
    axs[0, 1].set_xlabel("Time (seconds)")
    axs[0, 1].set_ylabel("Velocity (m/s)")
    axs[0, 1].grid(True)

    # Subplot 3: Thrust Dynamics
    axs[1, 0].plot(df["time_s"], df["thrust_n"], color="orange", linewidth=2)
    axs[1, 0].set_title("Engine Thrust Output")
    axs[1, 0].set_xlabel("Time (seconds)")
    axs[1, 0].set_ylabel("Thrust (Newtons)")
    axs[1, 0].grid(True)

    # Subplot 4: Fuel Mass Depletion
    axs[1, 1].plot(df["time_s"], df["fuel_kg"], color="purple", linewidth=2)
    axs[1, 1].set_title("Fuel Mass Profile")
    axs[1, 1].set_xlabel("Time (seconds)")
    axs[1, 1].set_ylabel("Fuel Mass (kg)")
    axs[1, 1].grid(True)

    # Adjust layout and save chart for reliable demos.
    plt.tight_layout()
    plt.savefig("flight_telemetry_dashboard.png", dpi=300)
    plt.close(fig)
    print("📈 Saved visual telemetry dashboard: flight_telemetry_dashboard.png")

if __name__ == "__main__":
    generate_flight_dashboard()
