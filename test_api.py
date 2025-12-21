import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_KEY = os.getenv('RIOT_API_KEY')
print(f"API Key: {API_KEY[:20]}..." if API_KEY else "No API Key!")

# Test the exact same way Flask does
session = requests.Session()
session.headers.update({"X-Riot-Token": API_KEY})

url = "https://americas.api.riotgames.com/riot/account/v1/accounts/by-riot-id/DARKWINGS/NA3"
print(f"\nTesting: {url}")

r = session.get(url, timeout=5)
print(f"Status Code: {r.status_code}")

if r.status_code == 200:
    data = r.json()
    print(f"✓ Success!")
    print(f"  Game Name: {data.get('gameName')}")
    print(f"  Tag: {data.get('tagLine')}")
    print(f"  PUUID: {data.get('puuid')[:30]}...")
else:
    print(f"✗ Error!")
    print(f"  Response: {r.text}")
