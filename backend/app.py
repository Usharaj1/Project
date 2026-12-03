from flask import Flask, request, jsonify,render_template, redirect, url_for, Response
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore
import qrcode
import base64
from io import BytesIO
import string
import random
import requests
import os
from datetime import datetime

# ---------- Flask Setup ----------
app = Flask(__name__)
CORS(app)

# ---------- Firebase Setup ----------
cred = credentials.Certificate("backend/firebase_key.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# ---------- Helper Functions ----------
def generate_id(length=8):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def generate_qr_base64(data):
    qr = qrcode.make(data)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    qr_b64 = base64.b64encode(buffer.getvalue()).decode()
    return qr_b64

def geocode_location(address):
    """Geocode address using StadiaMaps API"""
    try:
        url = "https://api.stadiamaps.com/geocoding/v1/search"
        headers = { "X-API-Key": STADIA_API_KEY }
        params = { "text": address, "limit": 1 }
        res = requests.get(url, headers=headers, params=params).json()
        if res.get("features"): coords = res["features"][0]["geometry"]["coordinates"]
        return float(coords[1]), float(coords[0]) # lat, lng
    
    except Exception as e:
        print(f"Error geocoding with StadiaMaps: {e}")
        # Fallback to OpenStreetMap
        try:
            url = "https://nominatim.openstreetmap.org/search"
            params = {"q": address, "format": "json"}
            res = requests.get(url, params=params, headers={"User-Agent": "FlaskApp"}).json()
            if res:
                return float(res[0]["lat"]), float(res[0]["lon"])
        
        except Exception as e2:
            print(f"Error with fallback geocoding: {e2}")
            return None, None

@app.route("/")
def home():
    return render_template("create_event.html")

# ---------- 1. Create Event ----------
@app.route('/create_event', methods=['POST'])
def create_event():
    data = request.json
    event_id = generate_id()
    
    # Parse event date
    try:
        event_date = datetime.strptime(data["date"], "%Y-%m-%d").date() 
    
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400
    
    today = datetime.today().date()
    if event_date < today:
        return jsonify({"error": "Event date must be today or in the future"}), 400
    
    lat = data.get("latitude")
    lng = data.get("longitude") 
    event_data = {
        "event_id": event_id,
        "name": data["name"],
        "date": data["date"],
        "time": data["time"],
        "location": data["location"],
        "latitude": lat,
        "longitude": lng,
        "created_at": datetime.now().isoformat()
    }
    
    db.collection("events").document(event_id).set(event_data)
    rsvp_url = f"http://localhost:5000/rsvp/{event_id}"
    dashboard_url = f"/dashboard/{event_id}"
    return jsonify({ "message": "Event created successfully!", "event_id": event_id, "dashboard_url": dashboard_url, "rsvp_url": rsvp_url })

# ---------- Dashboard ----------
@app.route("/dashboard")
def dashboard_home():
    events = db.collection("events").stream()
    events_list = [e.to_dict() | {"event_id": e.id} for e in events]
    return render_template("dashboard_home.html", events=events_list)

@app.route("/dashboard/<event_id>")
def dashboard(event_id):
    event_doc = db.collection("events").document(event_id).get()
    if not event_doc.exists:
        return "Event not found", 404
    event = event_doc.to_dict()
    event["event_id"] = event_id
    return render_template("dashboard.html", event=event)

@app.route("/event_stats/<event_id>")
def event_stats(event_id):
    event = db.collection("events").document(event_id).get().to_dict()
    if not event:
        return jsonify({"error": "Event not found"}), 404
    rsvps = db.collection("rsvps").where("event_id", "==", event_id).stream()
    rsvp_list = [r.to_dict() for r in rsvps]
    total_rsvps = len(rsvp_list)
    total_attendees = sum(r["attendees_count"] for r in rsvp_list)
    checked_in = sum(r["attendees_count"] - r.get("scans_left", 0) for r in rsvp_list)
    return jsonify({
        "total_rsvps": total_rsvps,
        "total_attendees": total_attendees,
        "checked_in": checked_in,
        "rsvps": rsvp_list
    })

# ---------- 2. RSVP ----------
@app.route('/rsvp/<event_id>', methods=['GET'])
def rsvp_form(event_id):
    return render_template("rsvp_form.html", event_id=event_id)

@app.route('/submit_rsvp/<event_id>', methods=['POST'])
def submit_rsvp(event_id):
    data = request.json
    guest_id = generate_id()
    qr_url = f"http://localhost:5000/checkin/{guest_id}"
    qr_code = generate_qr_base64(qr_url)
    rsvp_data = {
        "guest_id": guest_id,
        "event_id": event_id,
        "guest_name": data['guest_name'],
        "attendees_count": int(data['attendees_count']),
        "qr_code": qr_code,
        "scans_left": int(data['attendees_count'])
    }
    
    db.collection("rsvps").document(guest_id).set(rsvp_data)
    return jsonify({
        "message": "RSVP submitted",
        "guest_id": guest_id,
        "qr_code": qr_code
    })

# ---------- 4. Venue Suggestions (StadiaMaps API) ----------
STADIA_API_KEY = "2249923d-dcfb-4974-b11f-12061c749e30"
#STADIA_API_KEY = "b39ee1bf-267d-47d8-bff0-c9f3203b89cd"
def fetch_venue_suggestions(location):
    """Fetch venue suggestions using StadiaMaps API or return mock data."""
    if not STADIA_API_KEY:
        # Fallback mock data if API key missing
        return {
            "venues": [
                {
                    "name": "Test Venue One",
                    "address": "123 Main Street",
                    "photo_reference": None,
                    "place_id": "abc123",
                    "rating": 4.7,
                    "user_ratings_total": 50
                },
                {
                    "name": "Another Venue", 
                    "address": "456 Side Road",
                    "photo_reference": None,
                    "place_id": "def456",
                    "rating": 4.2,
                    "user_ratings_total": 20
                }
            ]
        } 
    try:
        # Use StadiaMaps Places API for venue search 
        url = "https://api.stadiamaps.com/geocoding/v1/search"
        # headers = { 
        # "X-API-Key": STADIA_API_KEY 
        # } #headers = {
        # "Authorization": f"Stadia-Auth {STADIA_API_KEY}"
        #}
        params = { 
            #"text": f"venues near {location}", 
            "text": f"banquet hall OR wedding hall OR convention center in {location}", 
            "categories": "venue,conference_center,convention_center,event_venue", 
            "limit": 10, 
            "api_key": STADIA_API_KEY 
        } 
        
        #response = requests.get(url, headers=headers, params=params) 
        response = requests.get(url, params=params) 
        print("STATUS:", response.status_code) 
        print("RESPONSE:", response.text) 
        
        data = response.json() 
        venues = [] 
        
        for place in data.get("features", []):
            properties = place.get("properties", {}) 
            geometry = place.get("geometry", {}) 
            coordinates = geometry.get("coordinates", []) 
            venues.append({ 
                "name": properties.get("name", "Unnamed Venue"), 
                #"address": properties.get("address", "Address not available"),
                "address": properties.get("label", "Address not available"), 
                "photo_reference": properties.get("image_url"), # StadiaMaps provides direct image URLs 
                "place_id": place.get("id"), 
                "rating": properties.get("rating", 0), 
                "user_ratings_total": properties.get("reviews_count", 0), 
                "latitude": coordinates[1] if len(coordinates) > 1 else None, 
                "longitude": coordinates[0] if len(coordinates) > 0 else None 
            }) 
            return {"venues": venues} 
    except Exception as e:
        print(f"Error fetching venues from StadiaMaps: {e}") 
        # Return mock data on error 
        return { 
            "venues": [ 
                { 
                    "name": "Sample Venue One", 
                    "address": "123 Main Street", 
                    "photo_reference": None, 
                    "place_id": "abc123", 
                    "rating": 4.7, 
                    "user_ratings_total": 50 
                },
                { 
                    "name": "Sample Venue Two", 
                    "address": "456 Side Road", 
                    "photo_reference": None, 
                    "place_id": "def456", 
                    "rating": 4.2, 
                    "user_ratings_total": 20 
                } 
            ] 
        }
    
"""@app.route('/venue_suggestions/<event_id>', methods=['GET']) 
def venue_suggestions(event_id): 
Return venue suggestions near event location. event = db.collection("events").document(event_id).get().to_dict() 
if not event: return jsonify({"error": "Event not found"}), 404 
location = event.get("location", "Unknown Location") results = fetch_venue_suggestions(location) return jsonify(results)""" 

@app.route('/venue_suggestions_by_location', methods=['GET']) 
def venue_suggestions_by_location(): 
    location = request.args.get("location") 
    if not location: 
        return jsonify({"venues": []}) 
    results = fetch_venue_suggestions(location) 
    return jsonify(results) 

"""@app.route('/map_view/<event_id>') 
#@app.route('/map_view') def map_view(event_id): 
return render_template("map_view.html", event_id=event_id)""" 

"""@app.route('/map_view') @app.route('/map_view/<event_id>') 
def map_view(event_id=None): 
    if event_id is None: event_id = "test" 
    # default for testing return render_template("map_view.html", event_id=event_id)""" 


@app.route('/map_view') 
def map_view_no_id(): 
    return render_template("map_view.html") 

@app.route('/map_view/<event_id>') 
def map_view(event_id): 
    return render_template("map_view.html", event_id=event_id) 

# ---------- 4.2 Venue Photo ---------- 
@app.route("/place_photo") 
def place_photo(): 
    ref = request.args.get("ref") 
    if not ref: 
        return ("", 400) 
    
    # StadiaMaps provides direct image URLs, so we can proxy them 
    try: 
        r = requests.get(ref, stream=True) 
        return Response(r.raw.read(), content_type=r.headers.get("Content-Type")) 
    except Exception as e: 
        # Return a placeholder image if the URL fails 
        return Response(b'', content_type="image/png") 
    
# ---------- 5. Decoration Ideas ---------- 
@app.route('/api/event/<event_id>', methods=['GET']) 
def get_event(event_id): 
    doc = db.collection("events").document(event_id).get() 
    if not doc.exists: 
        return jsonify({"error": "Event not found"}), 404 
    return jsonify(doc.to_dict()) 

@app.route('/decoration/<event_id>') 
def decoration_page(event_id): 
    return render_template('decoration_ideas.html', event_id=event_id) 

@app.route('/decoration_ideas/<event_id>', methods=['POST']) 
def decoration_ideas(event_id): 
    theme = request.json.get('theme', '').strip() 
    event_ref = db.collection("events").document(event_id).get() 
    if not event_ref.exists: 
        return jsonify({"error": "Event not found"}), 404 
    event_data = event_ref.to_dict() 
    venue_name = event_data.get('location', 'generic venue') 
    event_name = event_data.get('name', 'Your Event') 
    prompt = f"Creative decoration ideas for a {theme} theme at {venue_name} for the event '{event_name}'." 
    generated_image_url = f"https://example.com/generated/{theme}_{venue_name.replace(' ', '_')}.png" 
    ideas = [ f"Use elegant lighting and floral arrangements that match the {theme} theme at {venue_name}.", 
             f"Add a custom photo booth corner inspired by {theme}.", 
             f"Decorate the entrance with theme-colored drapes and balloons suitable for {venue_name}.", 
             f"Create table centerpieces inspired by {theme}, blending with the ambiance of {venue_name}.", ] 
    
    return jsonify({ 
        "theme": theme, 
        "venue": venue_name, 
        "event_name": event_name, 
        "prompt_used": prompt, 
        "ideas": ideas, 
        "image_url": generated_image_url 
    }) 

# ---------- 6. Check-in ---------- 
@app.route('/checkin') 
def checkin_page(): 
    return render_template('checkin.html') 

# ---------- 7. Slot Availability Check ---------- 
@app.route('/check_slot', methods=['POST']) 
def check_slot(): 
    """Check if a time slot is available for a venue""" 
    data = request.json 
    date = data.get('date') 
    time = data.get('time') 
    location = data.get('location') 
    if not all([date, time, location]): 
        return jsonify({"error": "Missing required fields"}), 400 
    # Check if any event exists at the same date, time, and location 
    events = db.collection("events").where("date", "==", date).where("time", "==", time).where("location", "==", location).stream() 
    conflicting_events = [event.to_dict() for event in events] 
    if conflicting_events: 
        return jsonify({ 
            "available": False, 
            "event_name": conflicting_events[0].get("name", "Unknown Event") 
        }) 
    return jsonify({"available": True}) 


@app.route('/checkin/<guest_id>', methods=['GET'])
def checkin_guest(guest_id):
    guest_ref = db.collection("rsvps").document(guest_id) 
    guest = guest_ref.get().to_dict() 
    if guest and guest["scans_left"] > 0: 
        new_scans_left = guest["scans_left"] - 1 
        guest_ref.update({"scans_left": new_scans_left}) 
        return jsonify({ 
            "message": "Check-in successful ✅", 
            "remaining_scans": new_scans_left 
        }) 
    else: 
        return jsonify({"message": "No scans left or invalid QR ❌"}), 400 
    
if __name__ == '__main__': 
    app.run(debug=True)