# League of Legends Analytics Dashboard - Quick Start Guide

## 🚀 Easy Launch (Recommended)

Simply **double-click** `start_dashboard.bat` and it will:
1. Start the Flask API server
2. Start the Streamlit dashboard
3. Open your browser automatically
4. Display all service URLs

That's it! Everything starts automatically.

## 📊 Playstyle Analysis Features

The dashboard includes advanced playstyle analysis:

### What It Analyzes
- **Damage per minute** - How aggressive you are
- **CS per minute** - Your farming efficiency
- **Vision per minute** - Map control contribution
- **KDA** - Kill/Death/Assist ratio
- **Kill Participation** - How involved you are in team fights

### Playstyle Types
1. **Aggressive** - High damage, high kill participation
2. **Farming-Focused** - High CS, scales for late game
3. **Vision-Control** - High vision score, map awareness
4. **Team-Fighter** - Balanced stats, teamplay focused

The analysis uses K-means clustering to identify your dominant playstyle across all your matches!

## 🎮 Dashboard Features

### Champion Recommendations Tab
- Summary statistics (games, win rate, KDA)
- Champion performance by role
- Visual charts and tables
- Sorted by win rate and games played

### Performance Trends Tab
- KDA trends with moving averages
- Win rate progression
- Match-by-match results
- Role performance breakdown
- Top champions statistics
- Statistical significance testing
- **Playstyle analysis with distribution charts**

### Export Data Tab
- Download match history as CSV
- Export detailed data as JSON

## ⚙️ Settings

- **Match Count Slider**: 10-100 matches (affects analysis accuracy)
- **Ranked Games Only**: Filter for ranked solo/duo games only
- **Region**: Currently set to Americas (NA, BR, LAN, LAS)

## 🛑 Stopping Services

To stop the dashboard:
1. Close the Flask API window
2. Close the Streamlit Dashboard window
3. Or press Ctrl+C in each window

## 💡 Tips

- **First analysis takes longer** (~30-60 seconds for 20 matches)
- **Subsequent analyses are cached** (instant results!)
- **More matches = better accuracy** but slower processing
- **Watch the Flask window** to see detailed API logs
- **Different match counts are cached separately**

## 🔧 Manual Start (Alternative)

If you prefer to start manually:

### Terminal 1 - Flask API:
```bash
python api/app.py
```

### Terminal 2 - Streamlit Dashboard:
```bash
streamlit run streamlit_dashboard.py
```

Then open: http://localhost:8501

## 📝 Configuration

Edit `.env` file to change:
- API Key: `RIOT_API_KEY`
- Region: Change `REGION_ROUTING` in `api/app.py` (americas, europe, asia)

## ❓ Troubleshooting

**Dashboard won't load?**
- Make sure both services are running
- Check Flask window for errors
- Verify API key in `.env` file

**Summoner not found?**
- Verify name format: `Name#TAG`
- Check region setting (must match player's region)
- Remove spaces around the # symbol

**Analysis times out?**
- Increase match count slider value
- Check internet connection
- Verify API key is valid

Enjoy analyzing your League of Legends performance! 🎮
