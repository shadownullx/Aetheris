import os
import subprocess
from datetime import datetime

def run_automated_logging():
    print("🛸 Starting Automated Mission Validation Runner...")
    
    script_name = "main.py" 
    
    if not os.path.exists(script_name):
        print(f"❌ Error: Cannot find {script_name} in this directory.")
        return

    print(f"🏃 Running {script_name} and capturing telemetry data...")
    result = subprocess.run(["python3", script_name], capture_output=True, text=True)
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Fixed the nested string quotes by separating the block formatting dynamically
    markdown_content = (
        f"# 📑 Automated Mission Log File\n"
        f"Generated on: `{timestamp}`\n\n"
        f"## 🛰️ Raw Terminal Simulation Output\n"
        f"```text\n"
        f"{result.stdout}\n"
        f"```\n\n"
        f"---\n"
        f"*Log generated automatically by validation_runner.py*"
    )

    log_filename = "MISSION_LOG.md"
    with open(log_filename, "w", encoding="utf-8") as f:
        f.write(markdown_content)
        
    print(f"✅ Success! Telemetry data written directly to {log_filename}")

if __name__ == "__main__":
    run_automated_logging()