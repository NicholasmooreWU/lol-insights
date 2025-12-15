# League of Legends Advanced Analytics Dashboard

A comprehensive analytics platform for League of Legends players featuring machine learning-powered playstyle classification, statistical analysis, and interactive data visualizations.

## 🎯 Features

### Core Analytics
- **Time-Series Performance Tracking** - 7 & 14-game moving averages for winrate and KDA trends
- **Statistical Analysis Module** - Wilson score confidence intervals, two-proportion z-tests, variance analysis
- **Champion & Role Performance** - Comparative analytics across all champions and positions
- **Consistency Metrics** - Standard deviation analysis for performance reliability

### Machine Learning
- **Playstyle Clustering (K-Means)** - Automatic classification into 4 playstyles:
  - Aggressive (high damage/kill participation)
  - Farming-Focused (CS priority)
  - Vision-Control (map control emphasis)
  - Team-Fighter (balanced teamplay)

### Data Export
- **CSV Export** - Excel-compatible match data with all statistics
- **JSON Export** - Complete analysis including trends, statistics, and raw match data for Tableau/Power BI

### Visualizations
- 6 interactive Chart.js visualizations
- Real-time data updates with 10-minute caching
- Color-coded performance indicators

## 🛠️ Tech Stack

**Backend:**
- Python 3.11
- Flask 3.1.2 (REST API)
- scikit-learn 1.6.1 (K-means clustering)
- scipy 1.15.2 (statistical analysis)
- pandas 2.3.3 (time-series analysis)
- numpy 2.3.5 (numerical operations)

**Frontend:**
- Vanilla JavaScript
- Chart.js 4.4.0 (visualizations)
- HTML5/CSS3

**API:**
- Riot Games API (Match-V5, Summoner-V4, Account-V1)

## 📋 Prerequisites

- Python 3.11 or higher
- Riot Games Developer API Key
- Modern web browser (Chrome, Firefox, Edge)

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/NicholasmooreWU/lol-insights.git
cd lol-insights
```

### 2. Create Virtual Environment
```bash
python -m venv .venv

# Windows
.venv\\Scripts\\activate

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
3. Create a new application
4. Copy your API key

### 5. Configure Environment
Create a `.env` file in the project root:
```env
RIOT_API_KEY=your_api_key_here
```

### 6. Run the Server
```bash
python api/app.py
```

Server will start on `http://localhost:5000`

### 7. Open Dashboard
Open `analytics_dashboard.html` in your browser

## 📊 Usage

1. Enter summoner name and tag (e.g., `Faker#KR1`)
2. Select "Ranked Only" for competitive matches or leave unchecked for all modes
3. Click "Analyze Performance"
4. View comprehensive analytics dashboard
5. Export data using CSV or JSON buttons

## 🔧 API Endpoints

### Performance Trends
```http
POST /api/user/performance-trends
Content-Type: application/json

{
  "summoner_name": "PlayerName",
  "tag": "NA1",
  "ranked_only": true
}
```

**Response includes:**
- Timeline data (moving averages)
- Summary statistics
- Role performance breakdown
- Champion statistics
- Statistical analysis (confidence intervals, significance tests)
- Playstyle clustering results

### Export to CSV
```http
POST /api/user/export-csv
```

### Export to JSON
```http
POST /api/user/export-json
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
- **Smart Caching** - 10-minute TTL with separate keys for ranked/all modes
- **Parallel Processing** - 10 concurrent workers for match fetching
- **Retry Logic** - Up to 3 retries for failed requests
- **Rate Limit Handling** - Automatic retry with backoff

**Typical Performance:**
- First request: 1-2 minutes (100+ matches with full analysis)
- Cached request: <50ms
- Export operations: Instant (uses cached data)

## 📁 Project Structure

```
lol-insights/
├── api/
│   └── app.py                 # Flask API server
├── data/
│   ├── champions.json         # Champion ID mappings
│   └── raw_matches/          # Cached match data
├── scripts/
│   ├── __init__.py
│   └── utils.py              # Environment utilities
├── analytics_dashboard.html  # Main dashboard UI
├── requirements.txt          # Python dependencies
├── .env                      # API key (not in repo)
├── .gitignore
├── LICENSE
└── README.md
```

## 🔒 Security Notes

- Never commit your `.env` file or API key
- Riot API keys are rate-limited (20 requests/second, 100 requests/2 minutes)
- Production keys available through Riot's production application process

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Riot Games API](https://developer.riotgames.com/) for providing comprehensive League of Legends data
- [Chart.js](https://www.chartjs.org/) for beautiful, responsive charts
- [scikit-learn](https://scikit-learn.org/) for machine learning capabilities

## ⚠️ Disclaimer

This project is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

## 👤 Author

**Nicholas Moore**

Project Link: [https://github.com/NicholasmooreWU/lol-insights](https://github.com/NicholasmooreWU/lol-insights)
