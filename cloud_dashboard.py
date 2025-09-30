# cloud_dashboard.py
# A multi-page Flask web application to serve as the central monitoring dashboard.

from flask import Flask, request, jsonify, render_template_string, redirect, url_for
import threading
from datetime import datetime, timedelta
from collections import Counter
import random
import time

app = Flask(__name__)

# --- In-Memory Data Stores ---
EVENT_DATA_STORE = []
DATA_LOCK = threading.Lock()

# Static device list for the simulation.
DEVICES = [
    {
        "id": "CG-ED-001",
        "location_name": "Korba Forest Border",
        "lat": 21.2514, "lon": 81.6296,
        "status": "Operational", "deployed_on": "2024-08-01"
    },
    {
        "id": "CG-ED-002",
        "location_name": "Dhamtari Crop Fields",
        "lat": 21.2600, "lon": 81.6350,
        "status": "Operational", "deployed_on": "2024-08-05"
    },
    {
        "id": "CG-ED-003",
        "location_name": "Udanti Sanctuary Corridor",
        "lat": 21.2450, "lon": 81.6200,
        "status": "Operational", "deployed_on": "2024-08-10"
    }
]

# Import the predictive model from our ML simulations
from ml_models import predict_migration_pattern

# --- Dummy Data Generation ---
def generate_dummy_data():
    """Generates some historical data for a more realistic start."""
    print("[SYSTEM] Generating historical dummy data...")
    dummy_events = []
    now = datetime.utcnow()
    for i in range(15):
        device = random.choice(DEVICES)
        is_detection = random.random() > 0.6
        event_time = now - timedelta(hours=random.randint(1, 24), minutes=random.randint(0, 59))
        
        event = {
            "device_id": device["id"],
            "timestamp": event_time.isoformat() + "Z",
            "location_name": device["location_name"],
            "location": {"lat": device["lat"] + random.uniform(-0.005, 0.005), "lon": device["lon"] + random.uniform(-0.005, 0.005)},
            "event_details": {
                "detection_status": is_detection,
                "confidence": {
                    "image": f"{random.uniform(0.8, 0.99):.2f}" if is_detection else f"{random.uniform(0.1, 0.4):.2f}",
                    "audio": f"{random.uniform(0.7, 0.95):.2f}" if is_detection else f"{random.uniform(0.1, 0.3):.2f}",
                    "vibration": f"{random.uniform(0.85, 0.98):.2f}" if is_detection else f"{random.uniform(0.2, 0.5):.2f}"
                },
                "deterrent_activated": "Flashing Lights" if is_detection else "None"
            }
        }
        dummy_events.append(event)
    return sorted(dummy_events, key=lambda x: x['timestamp'])

# --- HTML Templates ---

# Base template with sidebar, header, and footer
BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GAJRAJ | {{ title }}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #f0f2f5; }
        .sidebar-link { display: flex; align-items: center; padding: 0.75rem 1rem; border-radius: 0.5rem; transition: background-color 0.2s; }
        .sidebar-link:hover { background-color: #2563eb; }
        .sidebar-link.active { background-color: #2563eb; font-weight: 600; }
        .content-card { background-color: white; border-radius: 0.75rem; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1); }
        .status-dot { height: 10px; width: 10px; border-radius: 50%; display: inline-block; }
    </style>
</head>
<body class="flex h-screen">
    <!-- Sidebar -->
    <aside class="w-64 bg-blue-700 text-white flex flex-col p-4">
        <div class="flex items-center mb-8">
            <div class="bg-white p-2 rounded-full mr-3">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="text-blue-700"><path d="M16 8.5l3.53-3.53a2 2 0 0 0-2.83-2.83L13.17 5.67"></path><path d="M11.5 7.5L10 9"></path><path d="M14.5 10.5L13 12"></path><path d="M18.5 4.5L17 6"></path><path d="M16 12.5a3.5 3.5 0 1 1-5 5"></path><path d="M21 21L15 15"></path><path d="M9 14.5a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z"></path><path d="M5.5 12.5a1 1 0 1 0-2 0 1 1 0 0 0 2 0Z"></path><path d="M12.5 5.5a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z"></path></svg>
            </div>
            <h1 class="text-xl font-bold">GAJRAJ</h1>
        </div>
        <nav class="flex flex-col space-y-2">
            <a href="/" class="sidebar-link {{ 'active' if active_page == 'dashboard' else '' }}">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5 mr-3"><rect width="7" height="9" x="3" y="3" rx="1"></rect><rect width="7" height="5" x="14" y="3" rx="1"></rect><rect width="7" height="9" x="14" y="12" rx="1"></rect><rect width="7" height="5" x="3" y="16" rx="1"></rect></svg>
                Dashboard
            </a>
            <a href="/devices" class="sidebar-link {{ 'active' if active_page == 'devices' else '' }}">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5 mr-3"><rect width="18" height="18" x="3" y="4" rx="2" ry="2"></rect><line x1="16" x2="16" y1="2" y2="6"></line><line x1="8" x2="8" y1="2" y2="6"></line><line x1="3" x2="21" y1="10" y2="10"></line><path d="M8 14h.01"></path><path d="M12 14h.01"></path><path d="M16 14h.01"></path><path d="M8 18h.01"></path><path d="M12 18h.01"></path><path d="M16 18h.01"></path></svg>
                Device Management
            </a>
            <a href="/events_log" class="sidebar-link {{ 'active' if active_page == 'events' else '' }}">
                 <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5 mr-3"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
                Events Log
            </a>
            <a href="/analytics_report" class="sidebar-link {{ 'active' if active_page == 'analytics' else '' }}">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5 mr-3"><path d="M3 3v18h18"></path><path d="M18.7 8a6 6 0 0 0-6-6"></path><path d="M13 8a2 2 0 0 0-2-2"></path></svg>
                Analytics Report
            </a>
        </nav>
        <footer class="mt-auto text-center text-xs text-blue-300">
            <p>&copy; 2025 Chhattisgarh Forest Dept.</p>
            <p>Simulation Environment</p>
        </footer>
    </aside>

    <!-- Main Content -->
    <div class="flex-1 flex flex-col">
        <header class="bg-white shadow-sm p-4 flex justify-between items-center">
             <h2 class="text-xl font-bold text-gray-800">{{ title }}</h2>
             <div class="text-sm text-gray-600 font-medium" id="current-time-display">{{ current_time }}</div>
        </header>
        <main class="flex-1 p-6 overflow-y-auto">
            {% block content %}{% endblock %}
        </main>
    </div>
</body>
</html>
"""

DASHBOARD_PAGE_TEMPLATE = """
<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
    <!-- Left Column -->
    <div class="lg:col-span-1 space-y-6">
        <div class="content-card p-6">
            <h3 class="font-semibold text-lg mb-4">AI Predictive Forecast</h3>
            <p class="text-sm text-gray-600 mb-4" id="prediction-text">{{ prediction_text }}</p>
            <div class="border-t pt-4 space-y-2" id="analytics-details">
                 {% for key, value in analytics.items() %}
                    <div class="flex justify-between text-sm">
                        <span class="text-gray-500">{{ key.replace('_', ' ')|title }}</span>
                        <span class="font-semibold text-blue-600">{{ value }}</span>
                    </div>
                 {% endfor %}
            </div>
        </div>
        <div class="content-card p-6">
            <h3 class="font-semibold text-lg mb-4">System Stats</h3>
            <div class="flex justify-around text-center">
                <div><p class="text-2xl font-bold text-blue-600" id="stats-total-events">{{ stats.total_events }}</p><p class="text-sm text-gray-500">Total Events</p></div>
                <div><p class="text-2xl font-bold text-red-600" id="stats-detections">{{ stats.detections }}</p><p class="text-sm text-gray-500">Detections</p></div>
                <div><p class="text-2xl font-bold text-green-600" id="stats-active-devices">{{ stats.active_devices }}</p><p class="text-sm text-gray-500">Active Devices</p></div>
            </div>
        </div>
    </div>
    <!-- Right Column -->
    <div class="lg:col-span-2 space-y-6">
        <div class="content-card p-6">
            <h3 class="font-semibold text-lg mb-4">Live Threat Map</h3>
            <div id="map" style="height: 400px; border-radius: 0.5rem; z-index: 1;"></div>
        </div>
    </div>
</div>
<script>
    const map = L.map('map').setView([21.25, 81.62], 8);
    const markersLayer = L.layerGroup().addTo(map);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap' }).addTo(map);
    
    const elephantIcon = L.icon({ iconUrl: 'https://placehold.co/40x40/ef4444/white?text=!', iconSize: [20, 20], iconAnchor: [20, 40], popupAnchor: [0, -40] });

    function updateMap(events) {
        markersLayer.clearLayers();
        if (events && events.length > 0) {
            events.forEach(event => {
                if (event.event_details.detection_status) {
                    const marker = L.marker([event.location.lat, event.location.lon], {icon: elephantIcon}).addTo(markersLayer);
                    marker.bindPopup(`<b>Device:</b> ${event.device_id}<br><b>Location:</b> ${event.location_name}<br><b>Time:</b> ${new Date(event.timestamp).toLocaleString()}`);
                }
            });
        }
    }

    function updateDashboard() {
        fetch('/api/live_data')
            .then(response => response.json())
            .then(data => {
                // Update stats
                document.getElementById('stats-total-events').innerText = data.stats.total_events;
                document.getElementById('stats-detections').innerText = data.stats.detections;
                
                // Update prediction
                document.getElementById('prediction-text').innerText = data.prediction_text;
                
                // Update analytics details
                const analyticsContainer = document.getElementById('analytics-details');
                analyticsContainer.innerHTML = '';
                for (const [key, value] of Object.entries(data.analytics)) {
                    const div = document.createElement('div');
                    div.className = 'flex justify-between text-sm';
                    div.innerHTML = `<span class="text-gray-500">${key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}</span><span class="font-semibold text-blue-600">${value}</span>`;
                    analyticsContainer.appendChild(div);
                }

                // Update map
                updateMap(data.events);

                // Update time
                document.getElementById('current-time-display').innerText = data.current_time;
            })
            .catch(error => console.error('Error fetching live data:', error));
    }

    // Initial load
    updateMap({{ events|tojson }});
    
    // Set interval to fetch data every 5 seconds
    setInterval(updateDashboard, 5000);
</script>
"""

DEVICES_PAGE_TEMPLATE = """
<div class="content-card p-6">
    <table class="w-full text-left">
        <thead class="border-b">
            <tr class="text-sm text-gray-600">
                <th class="py-3 px-4">Device ID</th>
                <th class="py-3 px-4">Location Name</th>
                <th class="py-3 px-4">Coordinates</th>
                <th class="py-3 px-4">Deployed On</th>
                <th class="py-3 px-4">Status</th>
            </tr>
        </thead>
        <tbody>
            {% for device in devices %}
            <tr class="border-b hover:bg-gray-50">
                <td class="py-3 px-4 font-mono text-sm">{{ device.id }}</td>
                <td class="py-3 px-4">{{ device.location_name }}</td>
                <td class="py-3 px-4">{{ device.lat }}, {{ device.lon }}</td>
                <td class="py-3 px-4">{{ device.deployed_on }}</td>
                <td class="py-3 px-4">
                    <span class="flex items-center">
                        <span class="status-dot mr-2" style="background-color: #22c55e;"></span>
                        {{ device.status }}
                    </span>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
"""

EVENTS_LOG_TEMPLATE = """
<div class="content-card p-6">
    <table class="w-full text-left">
        <thead class="border-b">
            <tr class="text-sm text-gray-600">
                <th class="py-3 px-4">Timestamp</th>
                <th class="py-3 px-4">Device ID</th>
                <th class="py-3 px-4">Location</th>
                <th class="py-3 px-4">Detection</th>
                <th class="py-3 px-4">Confidence (Img/Aud/Vib)</th>
                <th class="py-3 px-4">Deterrent</th>
            </tr>
        </thead>
        <tbody>
            {% for event in events %}
            <tr class="border-b hover:bg-gray-50 text-sm">
                <td class="py-3 px-4 text-gray-600">{{ event.timestamp|format_datetime }}</td>
                <td class="py-3 px-4 font-mono text-xs">{{ event.device_id }}</td>
                <td class="py-3 px-4">{{ event.location_name }}</td>
                <td class="py-3 px-4">
                    {% if event.event_details.detection_status %}
                        <span class="flex items-center text-red-600 font-semibold">
                            <span class="status-dot mr-2 bg-red-500"></span> YES
                        </span>
                    {% else %}
                        <span class="flex items-center text-gray-500">
                            <span class="status-dot mr-2 bg-gray-400"></span> NO
                        </span>
                    {% endif %}
                </td>
                <td class="py-3 px-4 font-mono text-xs">
                    {{ event.event_details.confidence.image }} / 
                    {{ event.event_details.confidence.audio }} / 
                    {{ event.event_details.confidence.vibration }}
                </td>
                <td class="py-3 px-4">{{ event.event_details.deterrent_activated }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
"""

ANALYTICS_PAGE_TEMPLATE = """
<div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
    <div class="content-card p-6">
        <h3 class="font-semibold text-lg mb-4">Detections by Device</h3>
        <canvas id="detectionsByDeviceChart"></canvas>
    </div>
    <div class="content-card p-6">
        <h3 class="font-semibold text-lg mb-4">Detections by Hour of Day</h3>
        <canvas id="detectionsByHourChart"></canvas>
    </div>
</div>
<script>
    const analyticsData = {{ analytics_data|tojson }};

    // Chart 1: Detections by Device
    const ctxDevice = document.getElementById('detectionsByDeviceChart').getContext('2d');
    new Chart(ctxDevice, {
        type: 'bar',
        data: {
            labels: analyticsData.device_labels,
            datasets: [{
                label: '# of Detections',
                data: analyticsData.device_data,
                backgroundColor: 'rgba(59, 130, 246, 0.5)',
                borderColor: 'rgba(59, 130, 246, 1)',
                borderWidth: 1
            }]
        },
        options: { scales: { y: { beginAtZero: true } } }
    });

    // Chart 2: Detections by Hour
    const ctxHour = document.getElementById('detectionsByHourChart').getContext('2d');
    new Chart(ctxHour, {
        type: 'line',
        data: {
            labels: analyticsData.hour_labels,
            datasets: [{
                label: '# of Detections',
                data: analyticsData.hour_data,
                backgroundColor: 'rgba(239, 68, 68, 0.5)',
                borderColor: 'rgba(239, 68, 68, 1)',
                borderWidth: 2,
                fill: true,
                tension: 0.3
            }]
        },
        options: { scales: { y: { beginAtZero: true } } }
    });
</script>
"""

# --- Custom Jinja Filter ---
def format_datetime_filter(value):
    """Custom filter to format ISO datetime string for display."""
    if not value:
        return ""
    dt_obj = datetime.fromisoformat(value.replace('Z', ''))
    return dt_obj.strftime('%d %b %Y, %I:%M:%S %p')

app.jinja_env.filters['format_datetime'] = format_datetime_filter


# --- Route Definitions ---

def render_page(template_content, active_page, title, **kwargs):
    """Helper function to render pages by extending the base template."""
    base_with_content = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', template_content)
    return render_template_string(
        base_with_content,
        active_page=active_page,
        title=title,
        current_time=datetime.now().strftime("%A, %d %B %Y, %I:%M %p IST"),
        **kwargs
    )

@app.route('/')
def dashboard():
    """Renders the main dashboard page."""
    with DATA_LOCK:
        sorted_events = sorted(EVENT_DATA_STORE, key=lambda x: x['timestamp'], reverse=True)
        prediction_text, analytics = predict_migration_pattern(sorted_events)
        stats = {
            "total_events": len(sorted_events),
            "detections": len([e for e in sorted_events if e['event_details']['detection_status']]),
            "active_devices": len(DEVICES)
        }
    return render_page(
        DASHBOARD_PAGE_TEMPLATE,
        active_page='dashboard',
        title='Dashboard',
        events=sorted_events,
        prediction_text=prediction_text,
        analytics=analytics,
        stats=stats
    )

@app.route('/devices')
def devices():
    """Renders the device management page."""
    return render_page(
        DEVICES_PAGE_TEMPLATE,
        active_page='devices',
        title='Device Management',
        devices=DEVICES
    )

@app.route('/events_log')
def events_log():
    """Renders the detailed events log page."""
    with DATA_LOCK:
        # Sort events with the most recent first
        sorted_events = sorted(EVENT_DATA_STORE, key=lambda x: x['timestamp'], reverse=True)
    return render_page(
        EVENTS_LOG_TEMPLATE,
        active_page='events',
        title='Events Log',
        events=sorted_events
    )

@app.route('/analytics_report')
def analytics_report():
    """Renders the analytics report page."""
    with DATA_LOCK:
        detections = [e for e in EVENT_DATA_STORE if e['event_details']['detection_status']]
    
    # Process data for charts
    device_counts = Counter(d['device_id'] for d in detections)
    hour_counts = Counter(datetime.fromisoformat(d['timestamp'].replace('Z','')).hour for d in detections)
    
    analytics_data = {
        "device_labels": list(device_counts.keys()),
        "device_data": list(device_counts.values()),
        "hour_labels": [f"{h:02d}:00" for h in range(24)],
        "hour_data": [hour_counts.get(h, 0) for h in range(24)]
    }
    
    return render_page(
        ANALYTICS_PAGE_TEMPLATE,
        active_page='analytics',
        title='Analytics Report',
        analytics_data=analytics_data
    )

@app.route('/api/live_data')
def live_data():
    """API endpoint for the frontend to fetch live data."""
    with DATA_LOCK:
        sorted_events = sorted(EVENT_DATA_STORE, key=lambda x: x['timestamp'], reverse=True)
        prediction_text, analytics = predict_migration_pattern(sorted_events)
        stats = {
            "total_events": len(sorted_events),
            "detections": len([e for e in sorted_events if e['event_details']['detection_status']]),
            "active_devices": len(DEVICES)
        }
    return jsonify({
        "events": sorted_events,
        "prediction_text": prediction_text,
        "analytics": analytics,
        "stats": stats,
        "current_time": datetime.now().strftime("%A, %d %B %Y, %I:%M %p IST")
    })

@app.route('/api/event', methods=['POST'])
def receive_event():
    """API endpoint for edge devices to send data."""
    data = request.json
    if not data or 'device_id' not in data:
        return jsonify({"status": "error", "message": "Invalid data"}), 400

    with DATA_LOCK:
        EVENT_DATA_STORE.append(data)
        print(f"[Cloud] Received event from Device {data.get('device_id')}. Total events: {len(EVENT_DATA_STORE)}")

    return jsonify({"status": "success", "message": "Event received"}), 201

def run_dashboard():
    # Pre-populate with dummy data before starting the server
    global EVENT_DATA_STORE
    EVENT_DATA_STORE = generate_dummy_data()
    app.run(host='0.0.0.0', port=5000)

if __name__ == '__main__':
    run_dashboard()

