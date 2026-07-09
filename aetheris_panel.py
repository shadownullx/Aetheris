import os
import time

# 🪐 CORE PLANETARY CONSTANTS
EARTH_RADIUS = 6371.0 # km ( Used to calculate true gravity distance)
GRAVITY_SEA_LEVEL = 0.00981  # km/s * 2 (standard 9.81 m/s square)
KARMAN_LINE = 100.0  # km (Boundary of space)

# 🚀 INITIAL VESSEL METRICS
fuel = 100.0          # Measured in %
velocity = 0.0        # Measured in km/s
altitude = 150.0      # Measured in km
max_altitude = 150.0  # Tracks peak apogee


# THE MATRIX DATA LOOP
while True:
    os.system('clear')
    # REAL-TIME DYNAMIC PHYSICS CALUCLATIONS
    # Gravity decays using inverse-square law: g = g0 * (R / (R + alt)) power 2 
    current_gravity = GRAVITY_SEA_LEVEL * ((EARTH_RADIUS / (EARTH_RADIUS + altitude)) ** 2)

    # Atmospheric Drag calculation (Only exists below the Karman Line)
    if altitude < KARMAN_LINE:
        # Drag increases with velocity; simplified air density model 
        air_density = (100.0 - altitude) / 100.0
        drag = 0.02 * (velocity ** 2) * air_density 
        if velocity < 0:
            drag = -drag # Adjust drag direction if falling down 
    else:
        drag = 0.0 # vaccum !! 😂
    
     # track peak altitude 
    if altitude > max_altitude:
        max_altitude = altitude
    
    # SYSTEM HEALTH MONITOR
    if fuel > 50:
        status = "🟢 BOOST PHASE / NOMINAL " 
    elif fuel > 0:
        status = "🟡 FUEL WARNING "
    else:
        status = "🔴 ENGINE OUT / FREE FALL HAVE FUN OF GRAVITY "
        fuel = 0.0  # Force floor limit so fuel never goes negative like v2.0 !
   

    print("-----------------------------------------")
    print("🛰️ PROJECT AETHERIS // CORE PHYSICS v3.0")
    print("-----------------------------------------")
    print(f"🛸 VESSEL STATUS: {status}") # DELTA 01
    print(f"🗼 CURRENT ALT: {altitude:.2f} km") # ROJ KA HAA 
    print(f"📈 PEAK APOGEE: {max_altitude:.2f} km") # PEAK
    print(f"🚀 VELOCITY: {velocity:.2f} km/s") # DAMM
    print(f"🔋 FUEL CAP:  {fuel:.1f} %") # FIN
    print("------------------------------------------")
    print(f"🌎 LOCAL GRAVITY: {current_gravity * 1000:.3f} m/s")
    print(f"💨 ATMOS DRAG:    {drag * 1000:.3f} m/s " + ("(VACUUM)" if altitude >= KARMAN_LINE else "(ATMOSPHERE)"))
    print("------------------------------------------")

    # CRASH PROTOCOL
    if altitude < 0:
        print("\n[💥] CRITICAL IMPACT: Vessel has collided with the surface.")
        print(f"Final Flight Profile Record: Peak Apogee = {max_altitude:.2f}km")
        break

    # ENGINE OUT / COASTING LOGIC 
    if fuel <= 0:
        print("\n[☢️] NO FUEL. Gravity is pulling the vessel down...💀")
        input("Press Enter to step 1 second forward...")
        velocity = velocity - current_gravity - drag
        altitude = altitude + velocity
        continue

    # NORMAL USER COMMAND INTERFACE
    burn_cmd = input("\nEnter thruster burn duration (seconds) or 'q' to quit: ")

    if burn_cmd.lower() == 'q':
        print("\n[🛑] Disconnecting telemetry framework...")
        break
    
    if burn_cmd == "":
        print("\n[⚠️] Please enter a burn duration number. ")
        time.sleep(1.0)
        continue

    try:
        burn_time = float(burn_cmd)
        
        # Calculate consumption safely
        fuel_consumed = burn_time * 2.0
        if fuel_consumed > fuel:
            burn_time = fuel / 2.0 # only burn what fuel is actually left daaa
            fuel = 0.0 
            print("\n[⛽️] Engines sputtered out mid-burn!!!")
            time.sleep(1.0)
        else: 
            fuel = fuel - fuel_consumed

        # Physics Engine (Thrust - Gravity - Drag )
        thrust = burn_time * 0.15
        velocity = velocity + thrust - current_gravity - drag
        altitude = altitude + velocity
        
    except ValueError:
        print("\n[⚠️] Invalid command input!")
        time.sleep(1.0)
        
    
    