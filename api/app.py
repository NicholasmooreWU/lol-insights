from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS
from pathlib import Path
import requests
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import threading
import numpy as np
from scipy import stats as scipy_stats
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import csv
from io import StringIO
from datetime import datetime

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

print(f"DEBUG: API Key loaded: {API_KEY[:20]}..." if API_KEY else "DEBUG: No API Key!")
sys.stdout.flush()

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
puuid_cache = {}  # Cache PUUIDs permanently (they don't change)

# ============= OPTIMIZED HELPER FUNCTIONS =============

def get_puuid(summoner_name_tag):
    """Get PUUID from summoner name#tag"""
    # Check cache first
    cache_key = summoner_name_tag.lower()
    if cache_key in puuid_cache:
        print(f"    PUUID cache hit for {summoner_name_tag}")
        sys.stdout.flush()
        return puuid_cache[cache_key]
    
    parts = summoner_name_tag.split('#')
    if len(parts) != 2:
        print(f"    ERROR: Invalid format '{summoner_name_tag}' (expected Name#TAG)")
        sys.stdout.flush()
        return None
    
    name, tag = parts
    print(f"    Looking up: name='{name}', tag='{tag}'")
    sys.stdout.flush()
    url = f"https://{REGION_ROUTING}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{name}/{tag}"
    
    # Retry logic for rate limits
    for attempt in range(3):
        try:
            r = session.get(url, timeout=5)
            print(f"    Response: Status {r.status_code}")
            sys.stdout.flush()
            
            if r.status_code == 200:
                puuid = r.json()['puuid']
                puuid_cache[cache_key] = puuid  # Cache it
                return puuid
            elif r.status_code == 429:
                retry_after = int(r.headers.get('Retry-After', 2))
                print(f"    Rate limit hit, waiting {retry_after}s... (attempt {attempt + 1}/3)")
                sys.stdout.flush()
                time.sleep(retry_after)
            else:
                print(f"    Response body: {r.text[:200]}")
                sys.stdout.flush()
                return None
        except Exception as e:
            print(f"    Exception: {e}")
            sys.stdout.flush()
            if attempt < 2:
                time.sleep(1)
    
    return None

def get_match_ids(puuid, count=100, ranked_only=False):
    """Get match IDs for a player with pagination to ensure we get the full count"""
    url = f"https://{REGION_ROUTING}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
    
    all_match_ids = []
    start = 0
    attempt = 1
    
    # For ranked only, we need fewer total games. For all modes, we need more to get 100 eligible
    max_fetch = 120 if ranked_only else 140  # Optimized to reduce API calls
    
    # Riot API might not return all in one request, so paginate
    while len(all_match_ids) < max_fetch:
        params = {"start": start, "count": 100}  # Request 100 at a time
        
        # Filter for ranked solo/duo games only if requested
        if ranked_only:
            params["queue"] = 420
        
        try:
            r = session.get(url, params=params, timeout=3)
            if r.status_code == 200:
                batch = r.json()
                print(f"    Batch {attempt}: Received {len(batch)} matches (total: {len(all_match_ids) + len(batch)})")
                if not batch:  # No more matches available
                    break
                all_match_ids.extend(batch)
                start += len(batch)
                attempt += 1
                
                # If we got fewer than 100, there are no more matches
                if len(batch) < 100:
                    print(f"    Stopping: Only {len(batch)} matches in last batch (no more available)")
                    break
            else:
                print(f"    API error: Status {r.status_code}")
                break
        except Exception as e:
            print(f"    Request failed: {e}")
            break
    
    final_count = len(all_match_ids)
    print(f"    Fetched {final_count} total matches to process")
    return all_match_ids

def get_match_data(match_id):
    """Get detailed match data with improved retry logic"""
    url = f"https://{REGION_ROUTING}.api.riotgames.com/lol/match/v5/matches/{match_id}"
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            r = session.get(url, timeout=12)  # Increased timeout
            if r.status_code == 200:
                return r.json()
            elif r.status_code == 429:
                # Rate limit - wait and retry
                retry_after = int(r.headers.get('Retry-After', 2))
                time.sleep(retry_after)
                continue
            elif r.status_code >= 500:
                # Server error - retry after short wait
                time.sleep(1)
                continue
            else:
                # Other error - don't retry
                break
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                time.sleep(1)
                continue
        except Exception as e:
            # Other exception - don't retry
            break
    return None

def parse_participant(p, match_id, game_ts, game_duration):
    """Parse participant data from match with time-series metadata"""
    return {
        'match_id': match_id,
        'timestamp': game_ts,  # Unix timestamp in milliseconds
        'game_duration': game_duration,  # Duration in seconds
        'champion': CHAMP_MAP.get(p['championId'], 'Unknown'),
        'champion_id': p['championId'],
        'role': p.get('teamPosition', ''),
        'win': p['win'],
        'kills': p['kills'],
        'deaths': p['deaths'],
        'assists': p['assists'],
        'kda': (p['kills'] + p['assists']) / max(p['deaths'], 1),
        'cs': p['totalMinionsKilled'] + p['neutralMinionsKilled'],
        'damage': p.get('totalDamageDealtToChampions', 0),
        'vision': p.get('visionScore', 0),
        'gold': p.get('goldEarned', 0)
    }

def fetch_matches_parallel(match_ids, puuid, max_workers=15, target_count=100, ranked_only=False):
    """Fetch multiple matches concurrently until we have target_count eligible games"""
    all_data = []
    failed_count = 0
    processed = 0
    wrong_queue_count = 0
    
    # Limit match_ids to a reasonable number to avoid processing too many
    # We'll fetch more than target but not excessive amounts
    max_to_fetch = min(len(match_ids), target_count + 40)
    match_ids = match_ids[:max_to_fetch]
    
    print(f"    Processing up to {len(match_ids)} matches to get {target_count} eligible games...")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_match = {
            executor.submit(get_match_data, match_id): match_id 
            for match_id in match_ids
        }
        
        for future in as_completed(future_to_match):
            processed += 1
            if processed % 20 == 0:  # Progress indicator every 20 matches
                print(f"    Progress: {processed}/{len(match_ids)} processed, {len(all_data)} eligible so far...")
                
            match_data = future.result()
            if match_data:
                # Check queue type if ranked_only is True
                queue_id = match_data['info'].get('queueId')
                if ranked_only:
                    if queue_id != 420:  # 420 = Ranked Solo/Duo, 440 = Ranked Flex
                        wrong_queue_count += 1
                        continue
                    
                for participant in match_data['info']['participants']:
                    if participant['puuid'] == puuid:
                        # Check if this match has role data (Summoner's Rift modes only)
                        role = participant.get('teamPosition', '')
                        if role:  # Only include matches with role data
                            game_ts = match_data['info']['gameCreation']
                            game_duration = match_data['info']['gameDuration']
                            parsed = parse_participant(participant, future_to_match[future], game_ts, game_duration)
                            all_data.append(parsed)
                        break
            else:
                failed_count += 1
    
    ineligible = processed - len(all_data) - failed_count - wrong_queue_count
    print(f"    Match processing: {len(all_data)} eligible, {failed_count} failed, {ineligible} no roles, {wrong_queue_count} wrong queue")
    return all_data[:target_count]  # Return exactly target_count

def aggregate_recommendations(data):
    """Aggregate match data"""
    from collections import defaultdict
    
    print(f"    Aggregating {len(data)} total matches...")
    role_champs = defaultdict(lambda: defaultdict(list))
    no_role_count = 0
    
    for row in data:
        role = row.get('role', '')
        if not role:
            no_role_count += 1
            continue
        champ = row.get('champion', '')
        role_champs[role][champ].append(row)
    
    if no_role_count > 0:
        print(f"    Skipped {no_role_count} matches with no role data")
    
    recommendations = {}
    filtered_out = 0
    for role, champs in role_champs.items():
        recommendations[role] = []
        for champ, games in champs.items():
            # Skip champions with only 1 game
            total = len(games)
            if total < 2:
                filtered_out += 1
                continue
            
            wins = sum(1 for g in games if g['win'])
            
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
    
    if filtered_out > 0:
        print(f"    Filtered out {filtered_out} champions with <2 games")
    
    total_champs = sum(len(champs) for champs in recommendations.values())
    print(f"    Final result: {total_champs} champion recommendations across {len(recommendations)} roles")
    
    return recommendations

def calculate_performance_trends(matches):
    """Calculate time-series trends with moving averages"""
    import pandas as pd
    from datetime import datetime
    
    # Convert to DataFrame for easier analysis
    df = pd.DataFrame(matches)
    
    # Convert timestamp to datetime
    df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.sort_values('date')
    
    # Calculate rolling metrics (7-game and 14-game windows)
    df['win_numeric'] = df['win'].astype(int)
    df['winrate_7game'] = df['win_numeric'].rolling(window=7, min_periods=1).mean() * 100
    df['winrate_14game'] = df['win_numeric'].rolling(window=14, min_periods=1).mean() * 100
    df['kda_7game'] = df['kda'].rolling(window=7, min_periods=1).mean()
    df['kda_14game'] = df['kda'].rolling(window=14, min_periods=1).mean()
    df['cs_7game'] = df['cs'].rolling(window=7, min_periods=1).mean()
    df['cs_14game'] = df['cs'].rolling(window=14, min_periods=1).mean()
    df['damage_7game'] = df['damage'].rolling(window=7, min_periods=1).mean()
    df['vision_7game'] = df['vision'].rolling(window=7, min_periods=1).mean()
    
    # Prepare data for charts
    timeline = []
    for idx, row in df.iterrows():
        timeline.append({
            'date': row['date'].strftime('%Y-%m-%d %H:%M'),
            'timestamp': int(row['timestamp']),
            'champion': row['champion'],
            'role': row['role'],
            'win': bool(row['win']),
            'kda': round(row['kda'], 2),
            'cs': int(row['cs']),
            'damage': int(row['damage']),
            'vision': int(row['vision']),
            'gold': int(row['gold']),
            'game_duration': int(row['game_duration']),
            'winrate_7game': round(row['winrate_7game'], 1),
            'winrate_14game': round(row['winrate_14game'], 1),
            'kda_7game': round(row['kda_7game'], 2),
            'kda_14game': round(row['kda_14game'], 2),
            'cs_7game': round(row['cs_7game'], 1),
            'cs_14game': round(row['cs_14game'], 1),
            'damage_7game': round(row['damage_7game'], 1),
            'vision_7game': round(row['vision_7game'], 1)
        })
    
    # Calculate overall statistics
    total_games = len(df)
    overall_winrate = (df['win_numeric'].sum() / total_games * 100) if total_games > 0 else 0
    
    # Recent performance (last 20 games)
    recent_df = df.tail(20)
    recent_winrate = (recent_df['win_numeric'].sum() / len(recent_df) * 100) if len(recent_df) > 0 else 0
    
    # Performance by role
    role_stats = {}
    for role in df['role'].unique():
        role_df = df[df['role'] == role]
        if len(role_df) > 0:
            role_stats[role] = {
                'games': len(role_df),
                'winrate': round(role_df['win_numeric'].mean() * 100, 1),
                'avg_kda': round(role_df['kda'].mean(), 2),
                'avg_cs': round(role_df['cs'].mean(), 1),
                'avg_damage': round(role_df['damage'].mean(), 1),
                'avg_vision': round(role_df['vision'].mean(), 1)
            }
    
    # Champion performance (for bar charts - top 10 most played)
    champ_stats = []
    for champion in df['champion'].unique():
        champ_df = df[df['champion'] == champion]
        if len(champ_df) >= 2:  # At least 2 games
            champ_stats.append({
                'champion': champion,
                'games': len(champ_df),
                'wins': int(champ_df['win_numeric'].sum()),
                'winrate': round(champ_df['win_numeric'].mean() * 100, 1),
                'avg_kda': round(champ_df['kda'].mean(), 2),
                'kda_std': round(champ_df['kda'].std(), 2),
                'avg_cs': round(champ_df['cs'].mean(), 1),
                'cs_std': round(champ_df['cs'].std(), 1),
                'avg_damage': round(champ_df['damage'].mean(), 1)
            })
    
    # Sort by games played
    champ_stats.sort(key=lambda x: x['games'], reverse=True)
    
    return {
        'timeline': timeline,
        'summary': {
            'total_games': total_games,
            'overall_winrate': round(overall_winrate, 1),
            'recent_winrate': round(recent_winrate, 1),
            'avg_kda': round(df['kda'].mean(), 2),
            'avg_cs': round(df['cs'].mean(), 1),
            'avg_damage': round(df['damage'].mean(), 1),
            'avg_vision': round(df['vision'].mean(), 1),
            'best_kda': round(df['kda'].max(), 2),
            'worst_kda': round(df['kda'].min(), 2)
        },
        'role_performance': role_stats,
        'champion_stats': champ_stats[:10]  # Top 10 most played
    }

def calculate_statistical_analysis(matches):
    """Calculate advanced statistical metrics with confidence intervals and significance tests"""
    import pandas as pd
    from datetime import datetime
    
    df = pd.DataFrame(matches)
    df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.sort_values('date')
    df['win_numeric'] = df['win'].astype(int)
    
    total_games = len(df)
    
    # Overall win rate with confidence interval (95%)
    overall_wins = df['win_numeric'].sum()
    overall_winrate = overall_wins / total_games if total_games > 0 else 0
    
    # Binomial confidence interval for win rate
    ci_lower, ci_upper = proportion_confidence_interval(overall_wins, total_games)
    
    # Split into recent (last 20) vs historical (earlier games)
    recent_threshold = 20
    recent_df = df.tail(recent_threshold)
    historical_df = df.head(len(df) - recent_threshold) if len(df) > recent_threshold else df
    
    recent_wins = recent_df['win_numeric'].sum()
    recent_games = len(recent_df)
    recent_winrate = recent_wins / recent_games if recent_games > 0 else 0
    
    historical_wins = historical_df['win_numeric'].sum()
    historical_games = len(historical_df)
    historical_winrate = historical_wins / historical_games if historical_games > 0 else 0
    
    # Statistical significance test (two-proportion z-test)
    improvement_significant = False
    p_value = 1.0
    if recent_games >= 10 and historical_games >= 10:
        z_stat, p_value = two_proportion_z_test(recent_wins, recent_games, historical_wins, historical_games)
        improvement_significant = bool(p_value < 0.05)  # Convert to Python bool
    
    # Performance variance by role
    role_variance = {}
    for role in df['role'].unique():
        role_df = df[df['role'] == role]
        if len(role_df) >= 5:  # Need at least 5 games for meaningful stats
            role_wins = role_df['win_numeric'].sum()
            role_games = len(role_df)
            role_winrate = role_wins / role_games
            
            # Confidence interval for this role
            role_ci_lower, role_ci_upper = proportion_confidence_interval(role_wins, role_games)
            
            # Standard deviation and coefficient of variation for KDA
            kda_std = role_df['kda'].std()
            kda_mean = role_df['kda'].mean()
            kda_cv = (kda_std / kda_mean * 100) if kda_mean > 0 else 0
            
            # CS consistency
            cs_std = role_df['cs'].std()
            cs_mean = role_df['cs'].mean()
            cs_cv = (cs_std / cs_mean * 100) if cs_mean > 0 else 0
            
            role_variance[role] = {
                'games': int(role_games),
                'winrate': round(float(role_winrate * 100), 1),
                'winrate_ci_lower': round(float(role_ci_lower * 100), 1),
                'winrate_ci_upper': round(float(role_ci_upper * 100), 1),
                'kda_mean': round(float(kda_mean), 2),
                'kda_std': round(float(kda_std), 2),
                'kda_consistency': round(float(100 - kda_cv), 1),  # Higher = more consistent
                'cs_mean': round(float(cs_mean), 1),
                'cs_std': round(float(cs_std), 1),
                'cs_consistency': round(float(100 - cs_cv), 1)
            }
    
    # Overall consistency metrics
    overall_kda_std = df['kda'].std()
    overall_cs_std = df['cs'].std()
    
    return {
        'overall': {
            'winrate': round(float(overall_winrate * 100), 1),
            'winrate_ci_lower': round(float(ci_lower * 100), 1),
            'winrate_ci_upper': round(float(ci_upper * 100), 1),
            'total_games': int(total_games)
        },
        'trend_analysis': {
            'recent_winrate': round(float(recent_winrate * 100), 1),
            'recent_games': int(recent_games),
            'historical_winrate': round(float(historical_winrate * 100), 1),
            'historical_games': int(historical_games),
            'improvement': round(float((recent_winrate - historical_winrate) * 100), 1),
            'statistically_significant': bool(improvement_significant),
            'p_value': round(float(p_value), 4),
            'confidence_level': '95%'
        },
        'role_variance': role_variance,
        'consistency': {
            'kda_std': round(float(overall_kda_std), 2),
            'cs_std': round(float(overall_cs_std), 1),
            'performance_rating': calculate_consistency_rating(overall_kda_std, overall_cs_std)
        }
    }

def proportion_confidence_interval(successes, trials, confidence=0.95):
    """Calculate Wilson score confidence interval for a proportion"""
    if trials == 0:
        return 0.0, 0.0
    
    p = successes / trials
    z = scipy_stats.norm.ppf((1 + confidence) / 2)
    
    denominator = 1 + z**2 / trials
    center = (p + z**2 / (2 * trials)) / denominator
    margin = z * np.sqrt((p * (1 - p) + z**2 / (4 * trials)) / trials) / denominator
    
    return max(0, center - margin), min(1, center + margin)

def two_proportion_z_test(x1, n1, x2, n2):
    """Perform two-proportion z-test"""
    if n1 == 0 or n2 == 0:
        return 0, 1.0
    
    p1 = x1 / n1
    p2 = x2 / n2
    p_pool = (x1 + x2) / (n1 + n2)
    
    se = np.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
    
    if se == 0:
        return 0, 1.0
    
    z = (p1 - p2) / se
    p_value = 2 * (1 - scipy_stats.norm.cdf(abs(z)))  # Two-tailed test
    
    return z, p_value

def calculate_consistency_rating(kda_std, cs_std):
    """Calculate overall consistency rating based on standard deviations"""
    # Lower std = more consistent = higher rating
    # Normalize to 0-100 scale
    kda_score = max(0, 100 - (kda_std * 20))  # Penalize high variance
    cs_score = max(0, 100 - (cs_std / 5))
    
    overall = (kda_score + cs_score) / 2
    
    if overall >= 80:
        return "Very Consistent"
    elif overall >= 60:
        return "Consistent"
    elif overall >= 40:
        return "Moderate"
    else:
        return "Inconsistent"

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
    ranked_only = data.get('ranked_only', False)  # Default to all games
    target_count = data.get('count', 20)  # Number of matches user wants to analyze
    
    print(f"\n{'='*60}")
    print(f"📊 REQUEST: {summoner_name}#{tag} | Ranked Only: {ranked_only} | Target: {target_count} matches")
    print(f"{'='*60}")
    
    if not summoner_name or not tag:
        return jsonify({"error": "summoner_name and tag are required"}), 400
    
    # Check cache FIRST - include ranked_only and count in cache key!
    cache_key = f"{summoner_name}#{tag}:ranked={ranked_only}:count={target_count}".lower()
    print(f"  Cache key: {cache_key}")
    cached = rec_cache.get(cache_key)
    if cached:
        elapsed = (time.time() - start_time) * 1000
        print(f"✓ CACHE HIT ({elapsed:.0f}ms)")
        return jsonify(cached)
    
    print(f"⟳ CACHE MISS - Fetching fresh data...")
    
    # Get PUUID
    puuid = get_puuid(f"{summoner_name}#{tag}")
    print(f"  PUUID lookup: {'Success' if puuid else 'FAILED'}")
    if not puuid:
        return jsonify({"error": f"Summoner {summoner_name}#{tag} not found"}), 404
    
    # Fetch enough match IDs (get more than needed to ensure we get target_count eligible matches)
    fetch_count = min(target_count * 2, 200)  # Fetch up to 2x target or 200 max
    match_ids = get_match_ids(puuid, count=fetch_count, ranked_only=ranked_only)
    if not match_ids:
        game_type = "ranked matches" if ranked_only else "matches"
        return jsonify({"error": f"No {game_type} found"}), 404
    
    game_mode = "ranked" if ranked_only else "all modes"
    print(f"  → Found {len(match_ids)} matches ({game_mode})")
    
    # Fetch in parallel with 10 workers, stop after getting target_count eligible matches
    all_data = fetch_matches_parallel(match_ids, puuid, max_workers=10, target_count=target_count)
    
    if not all_data:
        return jsonify({"error": "Could not process matches"}), 500
    
    # Aggregate
    recommendations = aggregate_recommendations(all_data)
    
    # Cache it
    rec_cache.set(cache_key, recommendations)
    
    elapsed = (time.time() - start_time)
    print(f"✓ DONE in {elapsed:.2f}s ({len(all_data)} matches)")
    
    return jsonify(recommendations)


def calculate_playstyle_clustering(matches):
    """Use K-means clustering to identify player playstyle based on stats patterns"""
    if len(matches) < 10:
        return None  # Need enough data for meaningful clustering
    
    # Extract features for clustering
    features = []
    for match in matches:
        game_duration_min = match['game_duration'] / 60
        features.append([
            match['damage'] / game_duration_min,  # Damage per minute
            match['cs'] / game_duration_min,      # CS per minute
            match['vision'] / game_duration_min,  # Vision per minute
            match['kda'],                          # KDA ratio
            (match['kills'] + match['assists']) / max(game_duration_min, 1)  # Kill participation rate
        ])
    
    features = np.array(features)
    
    # Normalize features
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    # K-means clustering with 4 playstyles
    kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    cluster_labels = kmeans.fit_predict(features_scaled)
    
    # Calculate cluster centers in original scale
    cluster_centers = scaler.inverse_transform(kmeans.cluster_centers_)
    
    # Analyze each cluster to assign playstyle labels
    playstyle_names = []
    cluster_characteristics = []
    
    # Calculate scores for each cluster for each playstyle
    cluster_scores = []
    for i, center in enumerate(cluster_centers):
        damage_pm, cs_pm, vision_pm, kda, kp_rate = center
        
        # Score each playstyle based on feature values (higher = better match)
        scores = {
            'Aggressive': damage_pm * 0.4 + kp_rate * 0.6,  # Combat-focused
            'Farming-Focused': cs_pm * 0.7 - (damage_pm / np.max(cluster_centers[:, 0])) * 0.3,  # CS priority
            'Vision-Control': vision_pm * 0.8 + (1 - damage_pm / np.max(cluster_centers[:, 0])) * 0.2,  # Vision emphasis
            'Team-Fighter': kda * 0.4 + (cs_pm / np.max(cluster_centers[:, 1])) * 0.3 + (vision_pm / np.max(cluster_centers[:, 2])) * 0.3  # Balanced
        }
        cluster_scores.append((i, center, scores))
    
    # Assign playstyles to clusters, ensuring each playstyle is used at most once
    used_playstyles = set()
    playstyle_assignments = {}
    
    # Sort clusters by their strongest playstyle score
    for cluster_idx, center, scores in cluster_scores:
        # Find best unused playstyle for this cluster
        available_playstyles = [(name, score) for name, score in scores.items() if name not in used_playstyles]
        
        if available_playstyles:
            best_playstyle = max(available_playstyles, key=lambda x: x[1])[0]
        else:
            # All playstyles used, pick the best match even if duplicate
            best_playstyle = max(scores.items(), key=lambda x: x[1])[0]
        
        used_playstyles.add(best_playstyle)
        playstyle_assignments[cluster_idx] = best_playstyle
    
    # Build cluster characteristics with assigned playstyles
    descriptions = {
        'Aggressive': 'High damage and kill participation - focuses on fighting',
        'Farming-Focused': 'High CS priority - focuses on gold generation and scaling',
        'Vision-Control': 'High vision score - focuses on map control and information',
        'Team-Fighter': 'Balanced stats - focuses on teamplay and objectives'
    }
    
    for i, center in enumerate(cluster_centers):
        damage_pm, cs_pm, vision_pm, kda, kp_rate = center
        name = playstyle_assignments[i]
        
        characteristics = {
            'damage_per_min': float(damage_pm),
            'cs_per_min': float(cs_pm),
            'vision_per_min': float(vision_pm),
            'avg_kda': float(kda),
            'kill_participation_rate': float(kp_rate)
        }
        
        playstyle_names.append(name)
        cluster_characteristics.append({
            'name': name,
            'description': descriptions[name],
            'characteristics': characteristics,
            'game_count': int(np.sum(cluster_labels == i))
        })
    
    # Find player's dominant playstyle
    from collections import Counter
    cluster_counts = Counter(cluster_labels)
    dominant_cluster = cluster_counts.most_common(1)[0][0]
    dominant_playstyle = cluster_characteristics[dominant_cluster]
    
    # Calculate playstyle distribution
    playstyle_distribution = []
    for i in range(4):
        count = int(np.sum(cluster_labels == i))
        if count > 0:
            playstyle_distribution.append({
                'playstyle': cluster_characteristics[i]['name'],
                'count': count,
                'percentage': float(count / len(matches) * 100),
                'characteristics': cluster_characteristics[i]['characteristics']
            })
    
    # Sort by count
    playstyle_distribution.sort(key=lambda x: x['count'], reverse=True)
    
    return {
        'dominant_playstyle': dominant_playstyle['name'],
        'dominant_description': dominant_playstyle['description'],
        'dominant_characteristics': dominant_playstyle['characteristics'],
        'distribution': playstyle_distribution,
        'total_games_analyzed': len(matches)
    }


@app.route('/api/user/performance-trends', methods=['POST'])
def get_performance_trends():
    """Get time-series performance data for trend analysis"""
    start_time = time.time()
    
    data = request.get_json()
    summoner_name = data.get('summoner_name')
    tag = data.get('tag')
    ranked_only = data.get('ranked_only', False)
    target_count = data.get('count', 20)  # Number of matches user wants to analyze
    
    print(f"\n{'='*60}")
    print(f"📈 TRENDS REQUEST: {summoner_name}#{tag} | Ranked Only: {ranked_only} | Target: {target_count} matches")
    print(f"{'='*60}")
    
    if not summoner_name or not tag:
        return jsonify({"error": "summoner_name and tag are required"}), 400
    
    # Check cache
    cache_key = f"{summoner_name}#{tag}:trends:ranked={ranked_only}:count={target_count}".lower()
    cached = rec_cache.get(cache_key)
    if cached:
        elapsed = (time.time() - start_time) * 1000
        print(f"✓ CACHE HIT ({elapsed:.0f}ms)")
        return jsonify(cached)
    
    print(f"⟳ CACHE MISS - Fetching fresh data...")
    
    # Get PUUID
    puuid = get_puuid(f"{summoner_name}#{tag}")
    if not puuid:
        return jsonify({"error": f"Summoner {summoner_name}#{tag} not found"}), 404
    
    # Get matches
    fetch_count = min(target_count * 2, 200)  # Fetch up to 2x target or 200 max
    match_ids = get_match_ids(puuid, count=fetch_count, ranked_only=ranked_only)
    if not match_ids:
        return jsonify({"error": "No matches found"}), 404
    
    # Fetch match data
    all_data = fetch_matches_parallel(match_ids, puuid, max_workers=10, target_count=target_count, ranked_only=ranked_only)
    
    if not all_data:
        return jsonify({"error": "Could not process matches"}), 500
    
    # Sort by timestamp (oldest first for chronological analysis)
    all_data.sort(key=lambda x: x['timestamp'])
    
    # Calculate moving averages and trends
    trends = calculate_performance_trends(all_data)
    
    # Calculate statistical analysis
    stats = calculate_statistical_analysis(all_data)
    
    # Calculate playstyle clustering
    playstyle = calculate_playstyle_clustering(all_data)
    
    # Combine results
    result = {
        **trends, 
        'statistical_analysis': stats,
        'playstyle_clustering': playstyle,
        'raw_matches': all_data  # Include raw data for exports
    }
    
    # Cache it with consistent key format
    cache_key_for_export = f"trends:{summoner_name}#{tag}:ranked={ranked_only}".lower()
    rec_cache.set(cache_key_for_export, result)
    
    elapsed = (time.time() - start_time)
    print(f"✓ DONE in {elapsed:.2f}s")
    
    return jsonify(result)

@app.route('/api/user/export-csv', methods=['POST'])
def export_to_csv():
    """Export match data as CSV file"""
    data = request.get_json()
    summoner_name = data.get('summoner_name')
    tag = data.get('tag')
    ranked_only = data.get('ranked_only', False)
    
    if not summoner_name or not tag:
        return jsonify({"error": "summoner_name and tag are required"}), 400
    
    # Use cached data from performance_trends to avoid rate limits
    cache_key = f"trends:{summoner_name}#{tag}:ranked={ranked_only}".lower()
    cached = rec_cache.get(cache_key)
    
    if not cached:
        return jsonify({"error": "Please load the analytics dashboard first before exporting"}), 404
    
    all_data = cached.get('raw_matches', [])
    
    if not all_data:
        return jsonify({"error": "No match data available"}), 404
    
    # Create CSV
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'match_id', 'date', 'timestamp', 'champion', 'champion_id', 'role',
        'win', 'kills', 'deaths', 'assists', 'kda', 'cs', 'damage', 'vision',
        'gold', 'game_duration_minutes'
    ])
    
    writer.writeheader()
    for match in all_data:
        writer.writerow({
            'match_id': match['match_id'],
            'date': datetime.fromtimestamp(match['timestamp'] / 1000).strftime('%Y-%m-%d %H:%M:%S'),
            'timestamp': match['timestamp'],
            'champion': match['champion'],
            'champion_id': match['champion_id'],
            'role': match['role'],
            'win': 'TRUE' if match['win'] else 'FALSE',
            'kills': match['kills'],
            'deaths': match['deaths'],
            'assists': match['assists'],
            'kda': round(match['kda'], 2),
            'cs': match['cs'],
            'damage': match['damage'],
            'vision': match['vision'],
            'gold': match['gold'],
            'game_duration_minutes': round(match['game_duration'] / 60, 1)
        })
    
    csv_data = output.getvalue()
    
    # Create response
    response = Response(csv_data, mimetype='text/csv')
    response.headers['Content-Disposition'] = f'attachment; filename={summoner_name}_{tag}_match_data.csv'
    
    print(f"✓ CSV Export: {len(all_data)} matches for {summoner_name}#{tag}")
    return response

@app.route('/api/user/export-json', methods=['POST'])
def export_to_json():
    """Export complete analysis data as JSON file"""
    data = request.get_json()
    summoner_name = data.get('summoner_name')
    tag = data.get('tag')
    ranked_only = data.get('ranked_only', False)
    
    if not summoner_name or not tag:
        return jsonify({"error": "summoner_name and tag are required"}), 400
    
    # Use cached data from performance_trends to avoid rate limits
    cache_key = f"trends:{summoner_name}#{tag}:ranked={ranked_only}".lower()
    cached = rec_cache.get(cache_key)
    
    if not cached:
        return jsonify({"error": "Please load the analytics dashboard first before exporting"}), 404
    
    all_data = cached.get('raw_matches', [])
    summary = cached.get('summary', {})
    role_performance = cached.get('role_performance', {})
    champion_stats = cached.get('champion_stats', [])
    stats = cached.get('statistical_analysis', {})
    
    if not all_data:
        return jsonify({"error": "No match data available"}), 404
    
    # Create comprehensive export
    export_data = {
        'metadata': {
            'summoner_name': summoner_name,
            'tag': tag,
            'export_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_matches': len(all_data),
            'ranked_only': ranked_only
        },
        'raw_matches': all_data,
        'summary_statistics': summary,
        'role_performance': role_performance,
        'champion_statistics': champion_stats,
        'statistical_analysis': stats
    }
    
    # Create response
    json_data = json.dumps(export_data, indent=2)
    response = Response(json_data, mimetype='application/json')
    response.headers['Content-Disposition'] = f'attachment; filename={summoner_name}_{tag}_analysis.json'
    
    print(f"✓ JSON Export: Complete analysis for {summoner_name}#{tag}")
    return response

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 LOL Stats API Server - OPTIMIZED FOR SPEED")
    print("="*60)
    print("\nOptimizations enabled:")
    print("  ✓ Persistent HTTP session (connection pooling)")
    print("  ✓ 10-minute response cache")
    print("  ✓ Last 100 ranked matches analyzed")
    print("  ✓ 30 parallel workers")
    print("  ✓ Reduced timeouts (3s)")
    print("  ✓ Minimal data parsing")
    print("  ✓ Filters out champions with < 2 games")
    print("\nExpected performance:")
    print("  • First request: ~5-8 seconds")
    print("  • Cached requests: <50ms")
    print("="*60 + "\n")
    sys.stdout.flush()
    
    app.run(host='0.0.0.0', port=5000, debug=True)  # Enable debug to see logs