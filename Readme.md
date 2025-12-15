# League of Legends Stats & Recommendations API

A Flask API that provides personalized champion recommendations based on your match history using the Riot Games API.

## Features

- 🎮 Real-time champion recommendations by role
- 📊 Detailed stats: Winrate, KDA, CS, Damage, Vision Score
- ⚡ Fast performance with caching (1-2s first request, <50ms cached)
- 🔄 Fetches live data from any summoner
- 🌐 REST API with CORS support

## Screenshots

*(Optional: Add screenshots of your test pages)*

## Installation

### Prerequisites

- Python 3.8 or higher
- A Riot Games Developer API key

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/lol-stats-api.git
   cd lol-stats-api
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Mac/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Get your Riot API key**
   - Go to https://developer.riotgames.com/
   - Sign in with your Riot account
   - Create a new app and copy your API key

5. **Configure environment variables**
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env and add your API key
   RIOT_API_KEY=your_actual_api_key_here
   ```

## Usage

### Start the API Server

```bash
python api/app.py
```

The server will start at `http://localhost:5000`

### API Endpoints

#### Health Check
```bash
GET /health
```

#### Get Champion List
```bash
GET /api/champions
```

#### Get Champion Metadata
```bash
GET /api/champ_meta
```

#### Get User Recommendations
```bash
POST /api/user/recommendations
Content-Type: application/json

{
  "summoner_name": "YourName",
  "tag": "NA1"
}
```

### Test Pages

Open these HTML files in your browser:

- `test_api.html` - Basic recommendation viewer
- `test_full_api.html` - Complete API test suite
- `live_overlay.html` - Lightweight overlay for in-game use

## Project Structure

```
lol-stats-api/
├── api/
│   └── app.py              # Main Flask API server
├── scripts/
│   ├── utils.py            # Utility functions
│   ├── fetch_matches.py    # Match data fetching
│   └── analyze_stats.py    # Statistical analysis
├── data/
│   ├── champions.json      # Champion ID mapping
│   └── champ_meta.json     # Champion metadata
├── test_api.html           # Basic test page
├── test_full_api.html      # Full test suite
├── live_overlay.html       # In-game overlay
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

## Performance

- **First request**: ~1-2 seconds (fetches 5 recent ranked matches)
- **Cached requests**: <50ms (10-minute cache)
- **Parallel processing**: 20 concurrent workers
- **Connection pooling**: Persistent HTTP sessions

## API Rate Limits

- **Development Key**: 20 requests/second, 100 requests/2 minutes
- **Personal Key**: Same as development
- **Production Key**: Apply at https://developer.riotgames.com/

The API automatically caches results for 10 minutes to minimize API calls.

## Technologies Used

- **Flask** - Web framework
- **Requests** - HTTP client
- **Flask-CORS** - Cross-origin support
- **Pandas** - Data analysis (optional)
- **ThreadPoolExecutor** - Concurrent API requests

## Legal Notice

This project uses the Riot Games API but is **not endorsed or sponsored by Riot Games**.

"League of Legends" and all related marks are trademarks of Riot Games, Inc.

This is a **personal project** for educational purposes. Not for commercial use.

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

If you encounter any issues:
1. Make sure your API key is valid
2. Check that the server is running
3. Verify your summoner name and tag are correct
4. Check the Riot API status: https://status.riotgames.com/

## Roadmap

- [ ] Add more game modes (ARAM, Ranked Flex, etc.)
- [ ] Champion-specific builds and runes
- [ ] Match history visualization
- [ ] Comparison between summoners
- [ ] Desktop overlay application (Electron)
- [ ] Mobile app version

## Author

Your Name - [Your GitHub Profile](https://github.com/yourusername)

## Acknowledgments

- Riot Games for the API
- League of Legends community
- Flask documentation and community
