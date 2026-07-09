import polars as pl
import math
import os

def run_simulation():
    print("🚀 Initializing Project Aetheris Advance PID flight Engine...")
    
    dt = 0.1             
    total_time = 60.0    
    steps = int(total_time / dt)
    
    altitude = 0.0       
    velocity = 0.0       
    dry_mass = 500.0     
    fuel_mass = 400.0    
    burn_rate = 15.0     
    max_thrust = 18000.0 

    # --- AERODYNAMIC CONFIGURATION ---
    drag_coeff = 0.3
    cross_area = 0.8
    sea_level_density = 1.225
    scale_height = 8500.0

    # --- TARGET CONFIGURATION ---
    target_altitude = 5000.0

    # --- PID TUNING COEFF
    kp = 0.25
    ki = 0.008
    kd = 0.8

    integral_error = 0.0
    pervious_error = target_altitude - altitude

    # --- DATA TELEMETRY STORAGE ARRAYS ---
    data_time = []
    data_altitude = []
    data_velocity = []
    data_thrust = []
    data_fuel = []

    # --- SIMULATION CORE LOOP ---
    for step in range(steps):
        current_time = round(step * dt, 2) 
        total_mass = dry_mass + fuel_mass

        # 1. PID AUTOPILOT BRAIN
        error = target_altitude - altitude
        integral_error += error * dt
        integral_error = max(-2000.0, min(2000.0, integral_error))
        derivative_error = (error - pervious_error) / dt
        pervious_error = error

        pid_output = (kp * error) + (ki * integral_error) + (kd * derivative_error)
        throttle = max(0.0, min(1.0, pid_output))

        if fuel_mass > 0:
            thrust = throttle * max_thrust
            fuel_burned = burn_rate * throttle * dt
            fuel_mass = max(0.0, fuel_mass - fuel_burned)
        else:
            thrust = 0.0

        # 2. ADVANCED AERO-PHYSCIS ENGINE 
        # Air density drops exponentially woth altitude: rho = rho0 * 2
        air_density = sea_level_density * math.exp(-altitude / scale_height)

        
        #
        drag_force = 0.5 * air_density * (velocity ** 2 ) * drag_coeff * cross_area
        if velocity < 0:
            drag_force = -drag_force
        
        gravity_force = total_mass * 9.81

        # Net 
        net_force = thrust - gravity_force - drag_force
        acceleration = net_force / total_mass

        velocity += acceleration * dt
        altitude += velocity * dt

        if altitude < 0:
            altitude = 0
            velocity = 0
            pervious_error = target_altitude - altitude

        data_time.append(current_time)
        data_altitude.append(altitude)
        data_velocity.append(velocity)
        data_thrust.append(thrust)
        data_fuel.append(fuel_mass)
    
    # --- POLARS DATA INGESTION ---
    telemetry_df = pl.DataFrame({
        "time_s": data_time,
        "altitude_m": data_altitude,
        "velocity_ms": data_velocity,
        "thrust_n": data_thrust,
        "fuel_kg": data_fuel
     })

    output_filename = "flight_telemetry.csv"
    telemetry_df.write_csv(output_filename)

    print(f"🟢 Aero-PID Simulation  Complete!! CSV matrix compiled.")
    print(f"📊 Matrix Dimensions: {telemetry_df.shape} (Rows, Columns)")
    
if __name__ == "__main__":
    run_simulation()
