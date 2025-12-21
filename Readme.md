# League of Legends Advanced Analytics Dashboard

A comprehensive analytics platform for League of Legends players featuring machine learning-powered playstyle classification, statistical analysis, and interactive Streamlit visualizations with one-click launcher.

## 🎯 Features

### Streamlit Dashboard
- **Interactive Web Interface** - Modern, responsive Streamlit dashboard
- **Real-Time Analysis** - Instant updates with smart caching
- **Champion Recommendations** - AI-powered suggestions organized by role
- **Performance Trends** - Multiple visualization tabs with comprehensive analytics

### Core Analytics
- **Time-Series Performance Tracking** - 7 & 14-game moving averages for winrate and KDA trends
- **Statistical Analysis Module** - Wilson score confidence intervals, two-proportion z-tests, variance analysis
- **Champion & Role Performance** - Comparative analytics across all champions and positions
- **Consistency Metrics** - Standard deviation analysis for performance reliability
- **Match History Visualization** - Win/loss patterns with champion and role breakdowns

### Machine Learning
- **Playstyle Clustering (K-Means)** - Automatic classification into 4 playstyles:
  - Aggressive (high damage/kill participation)
  - Farming-Focused (CS priority)
  - Vision-Control (map control emphasis)
  - Team-Fighter (balanced teamplay)
- **Playstyle Distribution** - Interactive pie charts showing your gameplay patterns
- **Characteristic Analysis** - Detailed metrics for each identified playstyle

### Data Export
- **CSV Export** - Excel-compatible match data with all statistics
- **JSON Export** - Complete analysis including trends, statistics, and raw match data for Tableau/Power BI

### Visualizations
- Interactive Plotly charts with hover data
- Moving average trend lines
- Color-coded performance indicators
- Role and champion performance breakdowns
- Statistical significance displays

## 🛠️ Tech Stack

**Backend:**
- Python 3.11
- Flask 3.1.2 (REST API with CORS support)
- scikit-learn 1.6.1 (K-means clustering)
- scipy 1.15.2 (statistical analysis)
- pandas 2.3.3 (time-series analysis)
- numpy 2.3.5 (numerical operations)

**Frontend:**
- Streamlit 1.41.1 (interactive dashboard)
- Plotly 5.24.1 (interactive visualizations)
- Python requests (API client)

**API:**
- Riot Games API (Match-V5, Account-V1)
- Americas, Europe, and Asia routing support

## � Quick Start (Recommended)

### One-Click Launcher
Simply **double-click** `start_dashboard.bat` and you're done!

This will automatically:
1. ✅ Start the Flask API server
2. ✅ Start the Streamlit dashboard
3. ✅ Open your browser to the dashboard
4. ✅ Display all service URLs

That's it! No manual terminal commands needed.

---

## 📋 Prerequisites

- Python 3.11 or higher
- Riot Games Developer API Key ([Get one here](https://developer.riotgames.com/))
- Modern web browser (Chrome, Firefox, Edge)
- Windows OS (for .bat launcher) or PowerShell/Terminal for manual start

## 🔧 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/NicholasmooreWU/lol-insights.git
cd lol-insights
```

### 2. Create Virtual Environment
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac/Linux
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Get Riot API Key
1. Visit [Riot Developer Portal](https://developer.riotgames.com/)
2. Sign in with your Riot account
3. Generate a Development API key
4. Copy your API key (expires every 24 hours)

### 5. Configure Environment
Create a `.env` file in the project root:
```env
RIOT_API_KEY=RGAPI-your-api-key-here
REGION_PLATFORM=na1
```

### 6. Launch Dashboard
**Easy way:**
```bash
# Just double-click start_dashboard.bat
```

**Manual way:**
```bash
# Terminal 1 - Start Flask API
python api/app.py

# Terminal 2 - Start Streamlit Dashboard
streamlit run streamlit_dashboard.py
```

### 7. Access Dashboard
Open your browser to `http://localhost:8501` (opens automatically with launcher)

## 📊 Usage## 📊 Usage

### Dashboard Interface

1. **Enter Player Info**
   - Summoner name format: `Name#TAG` (e.g., `Doublelift#NA1`)
   - Region: Currently Americas (NA, BR, LAN, LAS)
   - Auto-removes extra spaces for convenience

2. **Configure Settings** (Sidebar)
   - Match count slider: 10-100 matches
   - Ranked games only toggle
   - More matches = better accuracy but slower processing

3. **Champion Recommendations Tab**
   - Click "🚀 Analyze" button
   - View summary stats (games, win rate, KDA)
   - Explore champions by role with interactive charts
   - See detailed performance tables

4. **Performance Trends Tab**
   - Click "📈 Analyze Trends" button
   - View KDA trends with moving averages
   - Analyze win rate progression
   - Check role and champion performance
   - Review statistical analysis
   - Discover your playstyle profile

5. **Export Data Tab**
   - Download CSV for Excel
   - Export JSON for advanced analysis

### Features

- **Smart Caching** - Results are cached for faster subsequent loads
- **Different Match Counts** - Each slider value creates a separate cache
- **Real-Time Logs** - Watch the Flask window for detailed API activity
- **Auto-Refresh** - Streamlit updates automatically when you change settings

## 🔧 API Endpoints

### Champion Recommendations
```http
POST /api/user/recommendations
Content-Type: application/json

{
  "summoner_name": "PlayerName",
  "tag": "NA1",
  "count": 20,
  "ranked_only": true
}
```

**Response:** Champion performance data organized by role (TOP, JUNGLE, MID, ADC, SUPPORT)

### Performance Trends
```http
POST /api/user/performance-trends
Content-Type: application/json

{
  "summoner_name": "PlayerName",
  "tag": "NA1",
  "count": 20,
  "ranked_only": true
}
```

**Response includes:**
- Timeline data with 7-game and 14-game moving averages
- Summary statistics (total games, win rate, KDA, CS)
- Role performance breakdown with confidence intervals
- Top champion statistics
- Statistical analysis (confidence intervals, significance tests)
- Playstyle clustering results with distribution

### Export to CSV
```http
POST /api/user/export-csv

{
  "summoner_name": "PlayerName",
  "tag": "NA1",
  "count": 20,
  "ranked_only": true
}
```

### Export to JSON
```http
POST /api/user/export-json

{
  "summoner_name": "PlayerName",
  "tag": "NA1",
  "count": 20,
  "ranked_only": true
}
```

### Health Check
```http
GET /health
```

## 🎓 Machine Learning Implementation

### K-Means Clustering
The playstyle classification uses 5 normalized features:
- Damage per minute
- CS per minute  
- Vision score per minute
- KDA ratio
- Kill participation rate

Algorithm: `KMeans(n_clusters=4, random_state=42, n_init=10)`

Features are standardized using `StandardScaler` before clustering.

## 📈 Performance Optimizations

- **Connection Pooling** - Persistent HTTP session for API calls
- **Smart Caching** - 10-minute TTL with separate keys for ranked/all modes and match counts
- **Parallel Processing** - Configurable concurrent workers (default: 10) for match fetching
- **Retry Logic** - Up to 3 retries with exponential backoff for failed requests
- **Rate Limit Handling** - Automatic retry with Riot API rate limit headers
- **Target-Based Fetching** - Stops processing once target match count is reached
- **Adaptive Fetch Size** - Fetches 2x target matches to ensure enough eligible matches

**Typical Performance:**
- First request (20 matches): 15-30 seconds
- First request (50 matches): 30-60 seconds
- First request (100 matches): 60-90 seconds
- Cached request: <50ms (instant)
- Export operations: Instant (uses cached data)

**Optimization Tips:**
- Start with 10-20 matches for quick testing
- Use 50+ matches for accurate analysis
- Ranked-only filter is faster than all modes
- Cache persists for 10 minutes - reuse same settings for instant results

## 📁 Project Structure

```
lol-insights/
├── api/
│   └── app.py                    # Flask REST API server with all endpoints
├── data/
│   ├── champions.json            # Champion ID to name mappings
│   └── raw_matches/             # Cached match data (auto-generated)
├── scripts/
│   ├── __init__.py
│   └── utils.py                 # Environment and utility functions
├── streamlit_dashboard.py       # Main Streamlit dashboard application
├── start_dashboard.bat          # One-click launcher for Windows
├── test_api.py                  # API testing script
├── requirements.txt             # Python dependencies
├── .env                         # API key configuration (not in repo)
├── .gitignore
├── LICENSE
├── README.md                    # This file
├── QUICK_START.md              # Detailed user guide
└── STREAMLIT_GUIDE.md          # Streamlit-specific documentation
```

## 🔒 Security & Deployment Notes

- **Local Use Recommended** - This dashboard is designed for personal, local use
- **API Key Security** - Never commit your `.env` file or share your API key
- **Rate Limits** - Development keys: 20 requests/second, 100 requests/2 minutes
- **Production Keys** - Available through Riot's production application process
- **Do Not Deploy Publicly** - Your API key would be exposed and rate limits exhausted
- **Sharing** - If others want to use this, they should run their own instance with their API key

### Why Not to Use Streamlit's Deploy Button
- Requires secure secrets management for API key
- Your API key gets shared usage from all users
- Rate limits would be quickly exhausted
- Better performance running locally
- No network latency for API calls

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Riot Games API](https://developer.riotgames.com/) for providing comprehensive League of Legends data
- [Streamlit](https://streamlit.io/) for the amazing interactive dashboard framework
- [Plotly](https://plotly.com/) for beautiful, interactive visualizations
- [scikit-learn](https://scikit-learn.org/) for machine learning capabilities
- [Flask](https://flask.palletsprojects.com/) for the robust REST API framework

## ⚠️ Disclaimer

This project is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

## 👤 Author

**Nicholas Moore**

Project Link: [https://github.com/NicholasmooreWU/lol-insights](https://github.com/NicholasmooreWU/lol-insights)
