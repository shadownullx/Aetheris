import os 
import time 

# 🪐 ENVIRONMENTAL CONSTANTS & VEHICLE CONSTANTS 
BASE_GRAVITY = 0.00981    
EARTH_RADIUS = 6371.0 
KARMAN_LINE = 100.0   

DRY_MASS = 10.0       
FUEL_MASS = 40.0      

# 🤖 AUTOPILOT TARGET & TUNING GAINS 
TARGET_ALTITUDE = 100.0 # The exact altitude we want to freeze at (km)
Kp = 0.05             # Proportional gain (Engine push power)
Kd = 0.45               # Derivative gain (Braking/damping power)

# 📉 INITIAL TELEMETRY STATE 
altitude = 0.0
velocity = 0.0
flight_time = 0

print("[🤖] AUTOPILOT FLIGHT BRAIN v4.2 ONLINE. STANDBY FOR IGNITION...")
time.sleep(1.0)

while True:
    os.system('clear') 
    flight_time += 1 

    # Calculate total current mass 
    total_mass = DRY_MASS + FUEL_MASS

    #1. THE AUTTOPILOT BRAIN(PD CONTROL LOOP)
    altitude_error = TARGET_ALTITUDE - altitude

    # Calculate how much throttle the computer wants to give 
    suggested_throttle = (altitude_error * Kp) - (velocity * Kd)

    # clamp throttle between 0.0 (0%) and 1.0 (100%)
    throttle = max(0.0, min(1.0, suggested_throttle))

    # 2. ENGINE BURN VECTOR WITH DYNAMIC THROTTLE 
    if FUEL_MASS > 0 and throttle > 0:
        max_thrust_force = 1.5 
        thrust_force = max_thrust_force * throttle

        # fuel burned is proportional to our current throttle output 
        FUEL_MASS -= 1.0 * throttle
    else:
        thrust_force = 0.0
        throttle = 0.0
    
    # Convert thrust force to active acceleration
    thrust_acceleration = thrust_force / total_mass

    # 3. ENVIRONMENT LOGIC (Gravity & Drag)
    current_gravity = BASE_GRAVITY * ((EARTH_RADIUS / (EARTH_RADIUS + altitude)) ** 2)
    
    # 3. ATMOSPHERIC DRAG CALCULATION 
    if altitude < KARMAN_LINE:
        air_density = (KARMAN_LINE - altitude) / KARMAN_LINE
        drag_acceleration = 0.0005 * (velocity ** 2) * air_density
        if velocity < 0:
            drag_acceleration = -drag_acceleration
    else:
        drag_acceleration = 0.0 

    # 4. PHYSICS VECTOR
    # Net Acceleration = Thrust - Gravity - Drag 
    acceleration = thrust_acceleration - current_gravity - drag_acceleration
    velocity = velocity + acceleration
    altitude = altitude + velocity 

   # 📡 LIVE METRICS TERMINAL UI
    print("--------------------------------------------")
    print("🛰️  PROJECT AETHERIS  //  DYNAMIC SIM v4.2")
    print("--------------------------------------------")
    print(f"⏰  FLIGHT TIME:      {flight_time}s")
    print(f"📡 ALTITUDE:         {altitude:.2f} / {TARGET_ALTITUDE} km")
    print(f"🚀 NET VELOCITY:     {velocity:.4f} km/s")
    print(f"⚖️ TOTAL VEHICLE MASS: {((FUEL_MASS/40.0)*100):.1f} %")
    print("--------------------------------------------")
    print(f"👨‍💻 COMPUMETRICS //")
    print(f"   🎯 TARGET ERROR:  {altitude_error:.2f} km")
    print(f"  🔥 LIVE THROTTLE:  {throttle * 100:.1f} %")
    print("============================================")

    # Ground impact check 
    if altitude < 0.0 and flight_time > 1:
        print("\n[💥] IMPACT: Vehicle returned to surface.")
        break

    time.sleep(0.1) 






    

        
