# main_simulation.py
# This script orchestrates the entire simulation.

import threading
import time
from edge_device import EdgeDevice
from cloud_dashboard import run_dashboard
import random

def start_edge_device_thread(device):
    """Function to run in a thread for each device."""
    device.run(interval=random.randint(10, 20)) # Each device has a slightly different scan interval

if __name__ == "__main__":
    print("--- Starting Elephant Detection System Simulation ---")

    # 1. Start the Cloud Dashboard in a separate thread
    print("[SYSTEM] Initializing Cloud Dashboard...")
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()
    print("[SYSTEM] Cloud Dashboard is running. Access at http://127.0.0.1:5000")
    time.sleep(2) # Give the server a moment to start up

    # 2. Define and initialize multiple edge devices
    print("[SYSTEM] Deploying Edge Devices...")
    devices = [
        EdgeDevice(
            device_id="CG-ED-001",
            location={"lat": 21.2514, "lon": 81.6296},
            location_name="Korba Forest Border",
            nearby_villages={"Anandpur": "9876543210"}
        ),
        EdgeDevice(
            device_id="CG-ED-002",
            location={"lat": 21.2600, "lon": 81.6350},
            location_name="Dhamtari Crop Fields",
            nearby_villages={"Sitagaon": "9876543211", "Ramgarh": "9876543212"}
        ),
        EdgeDevice(
            device_id="CG-ED-003",
            location={"lat": 21.2450, "lon": 81.6200},
            location_name="Udanti Sanctuary Corridor",
            nearby_villages={"Mainpur": "9876543213"}
        )
    ]
    
    # 3. Start each edge device in its own thread
    device_threads = []
    for dev in devices:
        thread = threading.Thread(target=start_edge_device_thread, args=(dev,), daemon=True)
        device_threads.append(thread)
        thread.start()
    
    print(f"[SYSTEM] {len(devices)} edge devices are now operational.")
    print("--- Simulation is running. Check the console for logs and browser for the dashboard. ---")

    # Keep the main thread alive to let the background threads run
    try:
        while True:
            time.sleep(60)
            print("\n[SYSTEM] Simulation is still running...")
    except KeyboardInterrupt:
        print("\n[SYSTEM] Simulation stopped by user.")
