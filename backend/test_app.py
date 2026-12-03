#!/usr/bin/env python3
"""
Minimal test version of the Flask app to verify StadiaMaps integration
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import requests
import os

# Flask Setup
app = Flask(__name__)
CORS(app)

# StadiaMaps API key
STADIA_API_KEY = "2249923d-dcfb-4974-b11f-12061c749e30"

def fetch_venue_suggestions(location):
    """Fetch venue suggestions using StadiaMaps API"""
    try:
        url = "https://api.stadiamaps.com/places/v1/search"
        headers = {
            "X-API-Key": STADIA_API_KEY
        }
        params = {
            "text": f"venues near {location}",
            "categories": "venue,conference_center,convention_center,event_venue",
            "limit": 5
        }

        response = requests.get(url, headers=headers, params=params)
        data = response.json()
        venues = []

        for place in data.get("features", []):
            properties = place.get("properties", {})
            geometry = place.get("geometry", {})
            coordinates = geometry.get("coordinates", [])
            
            venues.append({
                "name": properties.get("name", "Unnamed Venue"),
                "address": properties.get("address", "Address not available"),
                "photo_reference": properties.get("image_url"),
                "place_id": place.get("id"),
                "rating": properties.get("rating", 0),
                "user_ratings_total": properties.get("reviews_count", 0),
                "latitude": coordinates[1] if len(coordinates) > 1 else None,
                "longitude": coordinates[0] if len(coordinates) > 0 else None
            })

        return {"venues": venues}
    except Exception as e:
        print(f"Error fetching venues from StadiaMaps: {e}")
        return {"venues": []}

@app.route("/")
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>StadiaMaps Test</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 800px; margin: 0 auto; }
            .venue { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
            input, button { padding: 10px; margin: 5px; }
            button { background: #007bff; color: white; border: none; border-radius: 3px; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🗺️ StadiaMaps Integration Test</h1>
            <p>Test the StadiaMaps API integration for venue suggestions:</p>
            
            <input type="text" id="location" placeholder="Enter a city or location" value="New York">
            <button onclick="searchVenues()">Search Venues</button>
            
            <div id="results"></div>
        </div>

        <script>
            async function searchVenues() {
                const location = document.getElementById('location').value;
                const resultsDiv = document.getElementById('results');
                
                resultsDiv.innerHTML = '<p>Searching...</p>';
                
                try {
                    const response = await fetch(`/search_venues?location=${encodeURIComponent(location)}`);
                    const data = await response.json();
                    
                    if (data.venues && data.venues.length > 0) {
                        let html = '<h2>Found Venues:</h2>';
                        data.venues.forEach(venue => {
                            html += `
                                <div class="venue">
                                    <h3>${venue.name}</h3>
                                    <p><strong>Address:</strong> ${venue.address}</p>
                                    <p><strong>Rating:</strong> ${venue.rating} (${venue.user_ratings_total} reviews)</p>
                                    ${venue.latitude && venue.longitude ? 
                                        `<p><a href="https://www.stadiamaps.com/map?lat=${venue.latitude}&lon=${venue.longitude}&zoom=15" target="_blank">View on StadiaMaps</a></p>` : 
                                        ''
                                    }
                                </div>
                            `;
                        });
                        resultsDiv.innerHTML = html;
                    } else {
                        resultsDiv.innerHTML = '<p>No venues found for this location.</p>';
                    }
                } catch (error) {
                    resultsDiv.innerHTML = '<p>Error: ' + error.message + '</p>';
                }
            }
        </script>
    </body>
    </html>
    """

@app.route("/search_venues")
def search_venues():
    location = request.args.get("location", "New York")
    results = fetch_venue_suggestions(location)
    return jsonify(results)

if __name__ == '__main__':
    print("🚀 Starting StadiaMaps test server...")
    print("📍 Open http://localhost:5000 in your browser")
    app.run(debug=True, port=5000)
