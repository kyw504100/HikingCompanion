from geopy.distance import geodesic
import requests
from urllib.parse import quote
import re

# Get your API key from:
# https://console.cloud.google.com/apis/credentials

API_KEY = "AIzaSyCv9zuzN5rYiuXkJJNPaEQzVkz5OX3AW6I"

def geocode_address(address:str, api_key:str =API_KEY) -> dict | None:
    """
    Geocodes an address using Google Geocoding API
    Returns the first result or None if failed
    """
    base_url = "https://maps.googleapis.com/maps/api/geocode/json"
    
    # Better to URL-encode the address
    params = {
        "address": address,
        "key": api_key,
        # Optional useful parameters:
        "region": "hk",           # bias results toward Hong Kong
        # "language": "en",         # or "zh-TW", "zh-CN"
        #"components": "country:HKG"
    }

    try:
        response = requests.get(base_url, params=params, timeout=8)
        response.raise_for_status()  # raise exception for 4xx/5xx
        
        data = response.json()
        
        if data.get("status") != "OK":
            print(f"Geocoding failed: {data.get('status')}")
            if "error_message" in data:
                print(data["error_message"])
            return None

        # Most common case: take the first result
        result = data["results"][0]

        print(f"  [Geocode_Address] • {result['formatted_address']}")
        print(f"  [Geocode_Address] • ({result['geometry']['location']['lat']:.6f}, {result['geometry']['location']['lng']:.6f})")
        print(f"  [Geocode_Address] • Place ID: {result["place_id"][:14]}...")

        return {
            "formatted_address": result["formatted_address"],
            "place_id": result["place_id"],
            "location": {
                "lat": result["geometry"]["location"]["lat"],
                "lng": result["geometry"]["location"]["lng"]
            },
            "types": result.get("types", []),
            "partial_match": result.get("partial_match", False)
        }

    except requests.RequestException as e:
        print(f"Request error: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Unexpected response format: {e}")
        return None


# ────────────── Extract Coordinate ──────────────
def extract_coordinate(wkt: str,trail_id:str) -> tuple[float, float] | None:
    try:
        content = wkt.strip()
        content = content[content.find('(') + 1 : content.rfind(')')].strip()
        point_strings = [p.strip() for p in content.split(',')]

        first_parts = point_strings[0].split()
        first_lon = float(first_parts[0])
        first_lat = float(first_parts[1])

        last_parts = point_strings[-1].split()
        last_lon = float(last_parts[0])
        last_lat = float(last_parts[1])
        
        print(f"  [Geocode_Extract] • Current Location: {trail_id}")
        print(f"  [Geocode_Extract] • First Coordinate: ({first_lat},{first_lon})")
        print(f"  [Geocode_Extract] • Last Coordinate: ({last_lat},{last_lon})")

        return (first_lat, first_lon), (last_lat, last_lon)
    
    except Exception as e:
        print("Error parsing WKT:", e)
        return None, None
    
    #-----------------------------------------------------------

    # Find content inside parentheses
    match = re.search(r'(?i)linestring\s*\(\s*([^,)]+)', wkt)
    if not match:
        return None
    
    first_part = match.group(1).strip()
    
    # Split on whitespace, take first two numbers
    parts = re.split(r'\s+', first_part)
    if len(parts) < 2:
        return None
    
    try:
        print(f"  [Geocode_Extract] • Current Location: {trail_id}")
        print(f"  [Geocode_Extract] • ({float(parts[1])}, {float(parts[0])})")
        return float(parts[1]), float(parts[0])
    except ValueError:
        return None

# ────────────── Distance Calculation ──────────────
def geocode_distance (point1:tuple,point2:tuple):
    dist = geodesic(point1, point2).m
    print(f"  [Geocode_Distance] • Distance: {dist:.2f} m")
    return dist

# ────────────── Example usage ──────────────
if __name__ == "__main__":
    # addresses to test
    test_addresses = [
        "Hang Seng University"
    ]

    for addr in test_addresses:
        print(f"\n→ {addr}")
        result = geocode_address(addr)
        
        if result:
            print(f"  • {result['formatted_address']}")
            print(f"  • ({result['location']['lat']:.6f}, {result['location']['lng']:.6f})")
            print(f"  • Place ID: {result['place_id'][:14]}...")
        else:
            print("  (failed)")

#def getCoord(location1:str,location2:str,location3:str):
