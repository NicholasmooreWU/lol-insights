from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from pathlib import Path
import requests
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import threading

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
sys.path.insert(0, str(parent_dir / "scripts"))

from scripts.utils import load_env, DATA_DIR

app = Flask(__name__)
CORS(app)
load_env()

# Remove or comment out any hardcoded API keys
# Make sure you're using environment variables only:
API_KEY = os.getenv('RIOT_API_KEY')
if not API_KEY:
    raise ValueError("RIOT_API_KEY environment variable not set. Get your key from https://developer.riotgames.com/")

REGION_ROUTING = "americas"

# Load champion mapping
with open(DATA_DIR / "champions.json") as f:
    CHAMP_MAP = {int(k): v for k, v in json.load(f).items()}

# Persistent session for connection pooling (FASTER!)
session = requests.Session()
session.headers.update({"X-Riot-Token": API_KEY})

# Advanced cache
class RecommendationCache:
    def __init__(self, duration=300):
        self.cache = {}
        self.duration = duration
        self.lock = threading.Lock()
    
    def get(self, key):
        with self.lock:
            if key in self.cache:
                data, timestamp = self.cache[key]
                if time.time() - timestamp < self.duration:
                    return data
                else:
                    del self.cache[key]
        return None
    
    def set(self, key, value):
        with self.lock:
            self.cache[key] = (value, time.time())

rec_cache = RecommendationCache(duration=600)  # 10 minute cache

# ============= OPTIMIZED HELPER FUNCTIONS =============

def get_puuid(summoner_name_tag):
    """Get PUUID from summoner name#tag"""
    parts = summoner_name_tag.split('#')
    if len(parts) != 2:
        return None
    
    name, tag = parts
    url = f"https://{REGION_ROUTING}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{name}/{tag}"
    
    try:
        r = session.get(url, timeout=3)
        if r.status_code == 200:
            return r.json()['puuid']
    except:
        pass
    return None

def get_match_ids(puuid, count=5):  # Reduced to 5 matches
    """Get match IDs for a player"""
    url = f"https://{REGION_ROUTING}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
    params = {"count": count, "queue": 420}  # Only ranked solo/duo for consistency
    
    try:
        r = session.get(url, params=params, timeout=3)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return []

def get_match_data(match_id):
    """Get detailed match data"""
    url = f"https://{REGION_ROUTING}.api.riotgames.com/lol/match/v5/matches/{match_id}"
    
    try:
        r = session.get(url, timeout=3)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return None

def parse_participant(p, match_id, game_ts):
    """Parse participant data from match"""
    return {
        'champion': CHAMP_MAP.get(p['championId'], 'Unknown'),
        'role': p.get('teamPosition', ''),
        'win': p['win'],
        'kda': (p['kills'] + p['assists']) / max(p['deaths'], 1),
        'cs': p['totalMinionsKilled'] + p['neutralMinionsKilled'],
        'damage': p.get('totalDamageDealtToChampions', 0),
        'vision': p.get('visionScore', 0)
    }

def fetch_matches_parallel(match_ids, puuid, max_workers=20):  # Increased workers
    """Fetch multiple matches concurrently - FAST"""
    all_data = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_match = {
            executor.submit(get_match_data, match_id): match_id 
            for match_id in match_ids
        }
        
        for future in as_completed(future_to_match):
            match_data = future.result()
            if match_data:
                for participant in match_data['info']['participants']:
                    if participant['puuid'] == puuid:
                        game_ts = match_data['info']['gameCreation']
                        parsed = parse_participant(participant, future_to_match[future], game_ts)
                        all_data.append(parsed)
                        break
    
    return all_data

def aggregate_recommendations(data):
    """Aggregate match data"""
    from collections import defaultdict
    
    role_champs = defaultdict(lambda: defaultdict(list))
    
    for row in data:
        role = row.get('role', '')
        if not role:
            continue
        champ = row.get('champion', '')
        role_champs[role][champ].append(row)
    
    recommendations = {}
    for role, champs in role_champs.items():
        recommendations[role] = []
        for champ, games in champs.items():
            wins = sum(1 for g in games if g['win'])
            total = len(games)
            
            recommendations[role].append({
                'champion': champ,
                'games': total,
                'wins': wins,
                'winrate': round(wins / total, 3),
                'avg_kda': round(sum(g['kda'] for g in games) / total, 2),
                'avg_cs': round(sum(g['cs'] for g in games) / total, 1),
                'avg_damage': round(sum(g.get('damage', 0) for g in games) / total, 1),
                'avg_vision': round(sum(g.get('vision', 0) for g in games) / total, 1)
            })
        
        recommendations[role].sort(key=lambda x: (x['winrate'], x['games']), reverse=True)
    
    return recommendations

# ============= API ROUTES =============

@app.route('/')
def index():
    return jsonify({
        "message": "LOL Stats API - Optimized",
        "endpoints": [
            "/health",
            "/api/champions",
            "/api/champ_meta",
            "/api/user/recommendations [POST]",
            "/data/<filename>"
        ]
    })

@app.route('/health')
def health():
    return jsonify({"status": "ok"})

@app.route('/api/champions')
def get_champions():
    return jsonify(CHAMP_MAP)

@app.route('/api/champ_meta')
def get_champ_meta():
    try:
        with open(DATA_DIR / "champ_meta.json") as f:
            champ_meta = json.load(f)
        return jsonify(champ_meta)
    except FileNotFoundError:
        return jsonify({"error": "champ_meta.json not found"}), 404

@app.route('/data/<filename>')
def serve_data_file(filename):
    try:
        return send_from_directory(DATA_DIR, filename)
    except FileNotFoundError:
        return jsonify({"error": f"{filename} not found"}), 404

@app.route('/api/user/recommendations', methods=['POST'])
def get_user_recommendations():
    """OPTIMIZED: Get recommendations for any summoner"""
    start_time = time.time()
    
    data = request.get_json()
    summoner_name = data.get('summoner_name')
    tag = data.get('tag')
    
    if not summoner_name or not tag:
        return jsonify({"error": "summoner_name and tag are required"}), 400
    
    # Check cache FIRST
    cache_key = f"{summoner_name}#{tag}".lower()
    cached = rec_cache.get(cache_key)
    if cached:
        elapsed = (time.time() - start_time) * 1000
        print(f"✓ CACHE HIT for {summoner_name}#{tag} ({elapsed:.0f}ms)")
        return jsonify(cached)
    
    print(f"⟳ Fetching {summoner_name}#{tag}...")
    
    # Get PUUID
    puuid = get_puuid(f"{summoner_name}#{tag}")
    if not puuid:
        return jsonify({"error": f"Summoner {summoner_name}#{tag} not found"}), 404
    
    # Get only 5 most recent ranked matches
    match_ids = get_match_ids(puuid, count=5)
    if not match_ids:
        return jsonify({"error": "No ranked matches found"}), 404
    
    print(f"  → Found {len(match_ids)} matches")
    
    # Fetch in parallel with 20 workers
    all_data = fetch_matches_parallel(match_ids, puuid, max_workers=20)
    
    if not all_data:
        return jsonify({"error": "Could not process matches"}), 500
    
    # Aggregate
    recommendations = aggregate_recommendations(all_data)
    
    # Cache it
    rec_cache.set(cache_key, recommendations)
    
    elapsed = (time.time() - start_time)
    print(f"✓ DONE in {elapsed:.2f}s ({len(all_data)} matches)")
    
    return jsonify(recommendations)

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 LOL Stats API Server - OPTIMIZED FOR SPEED")
    print("="*60)
    print("\nOptimizations enabled:")
    print("  ✓ Persistent HTTP session (connection pooling)")
    print("  ✓ 10-minute response cache")
    print("  ✓ Only 5 most recent ranked matches")
    print("  ✓ 20 parallel workers")
    print("  ✓ Reduced timeouts (3s)")
    print("  ✓ Minimal data parsing")
    print("\nExpected performance:")
    print("  • First request: ~1-2 seconds")
    print("  • Cached requests: <50ms")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)  # debug=False is faster