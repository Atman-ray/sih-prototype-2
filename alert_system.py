# alert_system.py
# This module simulates the actions of triggering alerts and non-harmful deterrents.

def send_sms(phone_number, message):
    """Simulates sending an SMS alert to a villager or official."""
    print(f"\n[ALERT] Sending SMS to {phone_number}: '{message}'")

def trigger_siren(location_name):
    """Simulates activating a loud siren in a specific area."""
    print(f"[ALERT] Activating SIREN at {location_name}!")

def trigger_deterrent(deterrent_type, location_name):
    """
    Simulates activating a non-harmful deterrent.
    Types: 'ultrasonic', 'strobe_lights', 'chili_smoke'
    """
    print(f"[DETERRENT] Activating {deterrent_type.upper()} at {location_name}!")
