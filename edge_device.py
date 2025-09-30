# edge_device.py
# This script simulates an IoT device deployed in the field.

import time
import random
import requests
import datetime

# Import the simulated components
import ml_models
import alert_system

# Configuration
CLOUD_SERVER_URL = "http://127.0.0.1:5000/api/event"

class EdgeDevice:
    """Represents a single, solar-powered surveillance unit."""

    def __init__(self, device_id, location, location_name, nearby_villages):
        self.device_id = device_id
        self.location = location
        self.location_name = location_name
        self.nearby_villages = nearby_villages # Dict of village name -> contact number
        self.status = "OPERATIONAL"
        print(f"Edge Device {self.device_id} deployed at {self.location_name}. Status: {self.status}")

    def capture_multimodal_data(self):
        """Simulates capturing data from various sensors."""
        # Simulate image capture
        image_data = {
            "timestamp": time.time(),
            "resolution": "1920x1080",
            # Simulate features that the AI model might use
            "dominant_color": random.choice(["green", "brown", "gray"]),
            "size_estimate_sqm": random.uniform(1.0, 8.0)
        }
        # Simulate audio capture
        audio_data = random.choice([
            "rustling_leaves", "bird_chirps", "low_frequency_rumble", "trumpet"
        ])
        # Simulate vibration sensor reading
        vibration_level = random.uniform(1.0, 8.5)

        return image_data, audio_data, vibration_level

    def process_data_at_edge(self):
        """
        The core function of the edge device.
        It processes sensor data locally to make an instant decision.
        """
        print(f"\n[{self.device_id} at {self.location_name}] ----- New Scan Cycle -----")
        image, audio, vibration = self.capture_multimodal_data()

        # Run data through simulated local AI models
        img_detected, img_conf = ml_models.detect_elephant_from_image(image)
        audio_detected, audio_conf = ml_models.classify_acoustic_data(audio)
        vibration_detected, vib_conf = ml_models.analyze_vibration_data(vibration)
        
        # Decision Logic: Require at least two sensors to confirm to reduce false positives
        if (img_detected + audio_detected + vibration_detected) >= 2:
            print(f"!! ELEPHANT DETECTED at {self.location_name} !!")
            self.trigger_local_actions()
            self.send_data_to_cloud({
                "detection_status": True,
                "confidence": {
                    "image": f"{img_conf:.2f}",
                    "audio": f"{audio_conf:.2f}",
                    "vibration": f"{vib_conf:.2f}"
                }
            })
        else:
            print(f"No threat detected at {self.location_name}.")


    def trigger_local_actions(self):
        """Triggers immediate, local alerts and deterrents."""
        # 1. Alert nearby villages
        for village, number in self.nearby_villages.items():
            message = f"ALERT! Elephant detected near {self.location_name}. Please stay indoors."
            alert_system.send_sms(number, message)
        
        # 2. Trigger local siren
        alert_system.trigger_siren(self.location_name)
        
        # 3. Trigger automated deterrents
        deterrent = random.choice(['ultrasonic_sound', 'strobe_lights', 'chili_smoke'])
        alert_system.trigger_deterrent(deterrent, self.location_name)


    def send_data_to_cloud(self, event_details):
        """Sends a report to the central cloud dashboard."""
        payload = {
            "device_id": self.device_id,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
            "location": self.location,
            "location_name": self.location_name,
            "event_details": event_details
        }
        try:
            print(f"[{self.device_id}] Sending data to cloud...")
            response = requests.post(CLOUD_SERVER_URL, json=payload, timeout=10)
            if response.status_code == 201:
                print(f"[{self.device_id}] Cloud server acknowledged data.")
            else:
                print(f"[{self.device_id}] Error sending data to cloud: {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"[{self.device_id}] Cloud connection failed: {e}")

    def run(self, interval=15):
        """Main loop for the device to continuously monitor."""
        while True:
            self.process_data_at_edge()
            time.sleep(interval)
