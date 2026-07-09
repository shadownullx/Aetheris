import argparse
import math
import os

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.getcwd(), ".matplotlib-cache"))

import polars as pl
import matplotlib.pyplot as plt

# ==========================================
#  MISSION PROFILE & VEHICLE CONFIGURATION 
# ==========================================
G = 6.6743e-11       # Universal gravitational constant
M_EARTH = 5.972e24   # Mass of Earth (kg)
R_EARTH = 6371000.0  # Radius of Earth (meters)
RHO_0 = 1.225        # Sea-level atmospheric density (kg/m^3)
H_SCALE = 8500.0     # Atmospheric scale height (meters)

# STAGE 1: BOOSTER
M_STAGE1_DRY = 4500.0    
M_STAGE1_PROP = 65000.0  
THRUST_STAGE1 = 1450000.0 
ISP_STAGE1 = 282.0       

# STAGE 2: VACUUM UPPER STAGE (Optimized)
M_STAGE2_DRY = 1200.0     
M_STAGE2_PROP = 32000.0    # Boosted tank for safe injection margins
THRUST_STAGE2 = 380000.0  
ISP_STAGE2 = 355.0        # High efficiency vacuum nozzle
COAST_DURATION = 20.0     

# AERODYNAMICS
C_D = 0.3       
A_CROSS = 3.14  

# ==========================================
#  SIMULATION CORE ENGINE 
# ==========================================
dt = 0.1                
total_steps = 95000    

log_time = []
log_alt = []
log_downrange = []
log_vx = []
log_vy = []
log_vmag = []
log_stage = []
log_mass = []
log_pos_x = []
log_pos_y = []
log_pitch = []
log_dynamic_pressure = []
log_drag_loss = []
log_perigee = []
log_apogee = []
log_eccentricity = []
log_thrust = []

# Initial Inertial Positioning (Top of the Earth sphere facing upward)
pos_x = 0.0                       
pos_y = R_EARTH + 10.0           
vel_x = 0.0                       
vel_y = 0.0                       
downrange_distance = 0.0
total_energy_lost_to_drag = 0.0

m_prop_s1 = M_STAGE1_PROP
m_prop_s2 = M_STAGE2_PROP
current_stage = 1 
has_separated = False
is_coasting = False
coast_timer = 0.0

g0 = 9.80665
mdot_s1 = THRUST_STAGE1 / (ISP_STAGE1 * g0)
mdot_s2 = THRUST_STAGE2 / (ISP_STAGE2 * g0)

parser = argparse.ArgumentParser(description="Run the Project Aetheris 2D launch simulation.")
parser.add_argument("--show", action="store_true", help="Open the Matplotlib window after saving outputs.")
args = parser.parse_args()

print("⚡️ PROJECT AETHERIS: LAUNCHING 2D PHYSICS CORE SIMULATION (REFACTORED)...")

for step in range(total_steps):
    current_time = step * dt

    #  0. LIVE PHYSICS VECTOR STATE UPDATES
    r = math.sqrt(pos_x**2 + pos_y**2)
    altitude = r - R_EARTH
    vel_mag = math.sqrt(vel_x**2 + vel_y**2)

    #  TRIPLE-SAFE SURFACE CRASH CHECK
    if altitude < 0.0 and current_time > 20.0:
        print(f"\n WARNING: Orbit dipped below surface at T+{current_time:.1f}s (Alt: {altitude/1000.0:.2f} km)")
        break

    # 1. VEHICLE MASS & PROPULSION MANAGEMENT 
    if current_stage == 1:
        current_mass = M_STAGE1_DRY + m_prop_s1 + M_STAGE2_DRY + m_prop_s2
        if m_prop_s1 > 0:
            thrust = THRUST_STAGE1
            m_prop_s1 -= mdot_s1 * dt
            if m_prop_s1 <= 0:
                m_prop_s1 = 0
                print(f"\n💥 T+{current_time:.1f}s: STAGE 1 MECO. Alt: {altitude/1000.0:.1f} km, Vel: {vel_mag:.1f} m/s")
        else:
            thrust = 0.0
            current_stage = 2 

    elif current_stage == 2:
        if not has_separated:
            has_separated = True
            is_coasting = True
            coast_timer = 0.0

        if is_coasting:
            thrust = 0.0
            current_mass = M_STAGE2_DRY + m_prop_s2
            coast_timer += dt
            if coast_timer >= COAST_DURATION:
                is_coasting = False
                print(f"\n🟥 T+{current_time:.1f}s: STAGE 2 IGNITION")
        else: 
            current_mass = M_STAGE2_DRY + m_prop_s2
            
            # =================================================================
            #  LIVE PERIGEE/APOGEE ENGINE SHUTDOWN COMPUTER (VIS-VIVA)
            # =================================================================
            mu = G * M_EARTH
            
            # Calculate Specific Angular Momentum (h = r x v)
            h_momentum = (pos_x * vel_y) - (pos_y * vel_x)
            
            # Calculate Specific Orbital Energy (epsilon = v^2/2 - mu/r)
            energy = (vel_mag**2 / 2.0) - (mu / r)
            
            # Calculate Orbit Geometry
            if energy < 0: # Closed elliptical orbit
                a_axis = -mu / (2.0 * energy)
                ecc_squared = 1.0 + (2.0 * energy * (h_momentum**2)) / (mu**2)
                ecc = math.sqrt(max(0.0, ecc_squared))
                r_perigee = a_axis * (1.0 - ecc)
                r_apogee = a_axis * (1.0 + ecc)
                perigee_altitude = r_perigee - R_EARTH
                apogee_altitude = r_apogee - R_EARTH
            else:
                perigee_altitude = -999999.0
                apogee_altitude = -999999.0
                ecc = 999.0

            # IMPROVED CUTOFF: Burn until both perigee AND apogee are safe & circular
            PERIGEE_SAFETY = 140000.0  # 140 km
            APOGEE_TARGET = perigee_altitude + 50000.0  # Allow ±50 km margin for circularization
            
            # Burn termination criteria:
            # 1. Perigee is safe (>140 km)
            # 2. Apogee is close to perigee (eccentricity < 0.01 = nearly circular)
            if perigee_altitude >= PERIGEE_SAFETY and ecc < 0.01:
                if m_prop_s2 > 0:
                    print(f"\n 🛰️ T+{current_time:.1f}s: CIRCULAR ORBIT ACHIEVED!")
                    print(f"    Perigee: {perigee_altitude/1000.0:.1f} km | Apogee: {apogee_altitude/1000.0:.1f} km | Ecc: {ecc:.4f}")
                m_prop_s2 = 0.0
                thrust = 0.0

            elif m_prop_s2 > 0:
                thrust = THRUST_STAGE2
                m_prop_s2 -= mdot_s2 * dt
                if m_prop_s2 <= 0:
                    m_prop_s2 = 0.0
                    print(f"\n T+{current_time:.1f}s: STAGE 2 SECO. Fuel Exhausted.")
                    print(f"    Final Perigee: {perigee_altitude/1000.0:.1f} km | Apogee: {apogee_altitude/1000.0:.1f} km")
            else:
                thrust = 0.0

    # 2. FLIGHT GUIDANCE COMPUTER - IMPROVED GRAVITY TURN
    # ============================================================
    # Instead of hard altitude boundaries, use smooth gravity turn
    # that adapts to velocity and local gravity
    
    if current_stage == 1 and not is_coasting:
        if altitude < 1000.0:
            # Initial pitch-over: begin at vertical, smoothly transition
            # Rate of pitch-over increases with velocity
            pitch_angle = 90.0 - (vel_mag / 150.0)  # Smooth kick-over
            pitch_angle = max(75.0, pitch_angle)  # Never less than 75° in dense atmosphere
        elif altitude < 30000.0:
            # Lower atmosphere: aggressive gravity turn to minimize Q
            # Dynamic pitch based on velocity accumulation
            pitch_angle = 90.0 - (altitude / 1000.0) - (vel_mag / 120.0)
            pitch_angle = max(45.0, min(90.0, pitch_angle))
        elif altitude < 60000.0:
            # Middle atmosphere: continued gravity turn
            pitch_angle = 45.0 - ((altitude - 30000.0) / 1500.0)
            pitch_angle = max(15.0, min(45.0, pitch_angle))
        else:
            # Upper atmosphere: nearly horizontal
            pitch_angle = max(8.0, 12.0 - ((altitude - 60000.0) / 10000.0))
    elif current_stage == 2 and not is_coasting:
        # Stage 2: mostly horizontal, slight upward bias for circularization
        pitch_angle = 2.0
    else:
        pitch_angle = 0.0

    # 3. ENVIRONMENT & ATMOSPHERIC DRAG
    if altitude < 100000.0 and vel_mag > 0:    
        rho = RHO_0 * math.exp(-altitude / H_SCALE)
        # Dynamic pressure at this instant
        Q = 0.5 * rho * (vel_mag**2)
        f_drag = Q * C_D * A_CROSS
        
        # Energy lost to drag this timestep
        drag_power = f_drag * vel_mag  # Power = Force × Velocity
        total_energy_lost_to_drag += drag_power * dt
        
        drag_x = -f_drag * (vel_x / vel_mag)
        drag_y = -f_drag * (vel_y / vel_mag)
    else:
        rho = 0.0
        Q = 0.0
        drag_x = 0.0
        drag_y = 0.0
        total_energy_lost_to_drag = total_energy_lost_to_drag  # No additional losses

    # 4. TRUE CENTRAL-FORCE PLANETARY PHYSICS LAYER
    g_local = (G * M_EARTH) / (r**2)
    gravity_x = -g_local * (pos_x / r)
    gravity_y = -g_local * (pos_y / r)
     
    # Establish dynamic radial and tangential unit coordinates
    up_x = pos_x / r
    up_y = pos_y / r
    
    # 90-degree rotation for tangential direction
    forward_x = up_y
    forward_y = -up_x

    # Resolve thrust steering components
    pitch_rad = math.radians(pitch_angle)
    thrust_x = thrust * (math.sin(pitch_rad) * up_x + math.cos(pitch_rad) * forward_x)
    thrust_y = thrust * (math.sin(pitch_rad) * up_y + math.cos(pitch_rad) * forward_y)

    # 5. NET FORCES INTEGRATION
    #
    # Calculate exact local circular orbital velocity for this specific altitude 
    v_circular_needed = math.sqrt((G * M_EARTH) / r)
    v_horizontal = (vel_x * forward_x) + (vel_y * forward_y)

    # FIX: Only check for Stage 2 orbital injection, NOT Stage 1
    if current_stage == 2 and not is_coasting and v_horizontal >= v_circular_needed and thrust > 0:
        print(f"\n 🛰️ T+{current_time:.1f}s: ORBITAL INJECTION THRESHOLD REACHED. Continuing burn for circularization...")

    # 6. NUMERICAL INTEGRATION (Euler method; could upgrade to RK4)
    if current_mass > 0:
        accel_x = (thrust_x / current_mass) + gravity_x + (drag_x / current_mass)
        accel_y = (thrust_y / current_mass) + gravity_y + (drag_y / current_mass)
    else:
        accel_x = gravity_x
        accel_y = gravity_y

    vel_x += accel_x * dt
    vel_y += accel_y * dt
    pos_x += vel_x * dt
    pos_y += vel_y * dt

    # 7. TELEMETRY STORAGE
    current_orbital_angle = math.atan2(pos_x, pos_y)
    if 'initial_orbital_angle' not in locals():
        initial_orbital_angle = current_orbital_angle

    angle_delta = current_orbital_angle - initial_orbital_angle
    if angle_delta > math.pi:
        angle_delta -= 2 * math.pi
    elif angle_delta < -math.pi:
        angle_delta += 2 * math.pi

    downrange_distance = R_EARTH * abs(angle_delta)
    
    log_time.append(current_time)
    log_alt.append(altitude)
    log_downrange.append(downrange_distance)
    log_vx.append(vel_x)
    log_vy.append(vel_y)
    log_vmag.append(vel_mag)
    log_stage.append(str(current_stage) if not is_coasting else "2 (COAST)")
    log_mass.append(current_mass)
    log_pos_x.append(pos_x)
    log_pos_y.append(pos_y)
    log_pitch.append(pitch_angle)
    log_dynamic_pressure.append(Q)
    log_drag_loss.append(total_energy_lost_to_drag)
    log_thrust.append(thrust)
    
    # Orbit parameters at this instant
    if 'energy' in locals() and energy < 0:
        log_perigee.append(perigee_altitude)
        log_apogee.append(apogee_altitude)
        log_eccentricity.append(ecc)
    else:
        log_perigee.append(None)
        log_apogee.append(None)
        log_eccentricity.append(None)

    # 8. TELEMETRY STREAM 
    if step % 500 == 0:
        stage_str = f"S2 (COAST)" if is_coasting else f"stage {current_stage}"
        q_display = f"{Q/1000.0:.1f} kPa" if Q > 0 else "vacuum"
        print(f"⏰ T+{current_time:<5.1f}s | Alt: {altitude/1000.0:<6.2f} km | V: {vel_mag:<6.1f} m/s | Pitch: {pitch_angle:<5.1f}° | Q: {q_display:<10} | {stage_str}")
    
# ==============================================
#  POLARS COMPILATION & ANALYSIS
# ==============================================
telemetry_df = pl.DataFrame({
    "time": log_time, 
    "altitude": log_alt, 
    "downrange": log_downrange,
    "vx": log_vx, 
    "vy": log_vy, 
    "velocity_magnitude": log_vmag,
    "stage": log_stage, 
    "mass": log_mass,
    "pitch_angle": log_pitch,
    "dynamic_pressure": log_dynamic_pressure,
    "cumulative_drag_loss": log_drag_loss,
    "thrust": log_thrust,
    "perigee_altitude": log_perigee,
    "apogee_altitude": log_apogee,
    "eccentricity": log_eccentricity,
})
telemetry_df.write_csv("flight_telemetry_refactored.csv")

print("\n" + "="*70)
print("📊 MISSION SUMMARY")
print("="*70)
print(f"Final Time: {log_time[-1]:.1f} seconds")
print(f"Final Altitude: {log_alt[-1]/1000.0:.1f} km")
print(f"Final Velocity: {log_vmag[-1]:.1f} m/s")
print(f"Final Mass: {log_mass[-1]:.1f} kg")
peak_kinetic_energy = max(0.5 * mass * velocity**2 for mass, velocity in zip(log_mass, log_vmag))
if peak_kinetic_energy > 0:
    drag_loss_pct = (log_drag_loss[-1] / peak_kinetic_energy) * 100.0
    print(f"Total Energy Lost to Drag: {log_drag_loss[-1]/1e9:.2f} GJ ({drag_loss_pct:.1f}% of peak kinetic energy)")
else:
    print(f"Total Energy Lost to Drag: {log_drag_loss[-1]/1e9:.2f} GJ")

# Filter valid orbit points for statistics
valid_perigee = [p for p in log_perigee if p is not None and p > 0]
valid_apogee = [a for a in log_apogee if a is not None and a > 0]
valid_ecc = [e for e in log_eccentricity if e is not None and e >= 0]

if valid_perigee:
    print(f"\nFinal Orbital Parameters (at end of simulation):")
    print(f"  Perigee: {valid_perigee[-1]/1000.0:.1f} km")
    print(f"  Apogee: {valid_apogee[-1]/1000.0:.1f} km")
    print(f"  Eccentricity: {valid_ecc[-1]:.5f}")
    if valid_ecc[-1] < 0.01:
        print("  CIRCULAR ORBIT ACHIEVED (e < 0.01)")
    else:
        print(f"  Elliptical orbit (e = {valid_ecc[-1]:.4f})")

# Find peak dynamic pressure
peak_q = max(log_dynamic_pressure)
peak_q_time = log_time[log_dynamic_pressure.index(peak_q)]
print(f"\nMax Dynamic Pressure: {peak_q/1000.0:.2f} kPa at T+{peak_q_time:.1f}s")

print("="*70)

# Draw perfect 1:1 scale orbital projection maps
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 14))

# Plot 1: Orbital Trajectory
earth_circle = plt.Circle((0, 0), R_EARTH/1000.0, color='#1E90FF', alpha=0.2, label='Earth Surface')
ax1.add_patch(earth_circle)
ax1.plot([x/1000.0 for x in log_pos_x], [y/1000.0 for y in log_pos_y], color="#FF4500", linewidth=2.5, label="Flight Path")
ax1.set_title("Project Aetheris - Orbital Trajectory (Refactored)", fontsize=12, fontweight='bold')
ax1.set_xlabel("Inertial X (km)")
ax1.set_ylabel("Inertial Y (km)")
ax1.axis('equal')
ax1.grid(True, linestyle="--", alpha=0.4)
ax1.legend()

# Plot 2: Altitude vs Time
ax2.plot(log_time, [alt/1000.0 for alt in log_alt], color="green", linewidth=2)
ax2.fill_between(log_time, 0, [alt/1000.0 for alt in log_alt], alpha=0.3, color="green")
ax2.set_title("Altitude Profile", fontsize=12, fontweight='bold')
ax2.set_xlabel("Time (s)")
ax2.set_ylabel("Altitude (km)")
ax2.grid(True, alpha=0.4)

# Plot 3: Dynamic Pressure Envelope
ax3.plot(log_time, [q/1000.0 for q in log_dynamic_pressure], color="orange", linewidth=2, label="Dynamic Pressure")
ax3.axhline(y=50, color='red', linestyle='--', label='Structural Limit (50 kPa)')
ax3.set_title("Dynamic Pressure (Q) Profile", fontsize=12, fontweight='bold')
ax3.set_xlabel("Time (s)")
ax3.set_ylabel("Dynamic Pressure (kPa)")
ax3.set_ylim([0, 60])
ax3.legend()
ax3.grid(True, alpha=0.4)

# Plot 4: Orbital Elements Evolution
ax4_twin = ax4.twinx()
valid_indices = [i for i, (p, a) in enumerate(zip(log_perigee, log_apogee)) if p is not None and p > 0]
if valid_indices:
    times_valid = [log_time[i] for i in valid_indices]
    perigees = [log_perigee[i]/1000.0 for i in valid_indices]
    apogees = [log_apogee[i]/1000.0 for i in valid_indices]
    ax4.plot(times_valid, perigees, color="blue", linewidth=2, label="Perigee")
    ax4.plot(times_valid, apogees, color="red", linewidth=2, label="Apogee")
    ax4.axhline(y=140, color='green', linestyle='--', label='Safety Threshold (140 km)')
    ax4.set_xlabel("Time (s)")
    ax4.set_ylabel("Altitude (km)")
    ax4.set_title("Orbital Elements Evolution", fontsize=12, fontweight='bold')
    ax4.legend(loc='upper left')
    ax4.grid(True, alpha=0.4)

plt.tight_layout()
plt.savefig("flight_profile_refactored.png", dpi=300)
print("\n DIAGNOSTIC MAP COMPILED: 'flight_profile_refactored.png' generated successfully.")

if args.show:
    plt.show()
else:
    plt.close(fig)
    
