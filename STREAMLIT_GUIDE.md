# Streamlit Dashboard Guide

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the Flask API
Open a terminal and run:
```bash
python api/app.py
```
The API will start on `http://localhost:5000`

### 3. Start the Streamlit Dashboard
Open another terminal and run:
```bash
streamlit run streamlit_dashboard.py
```
The dashboard will open automatically in your browser (typically `http://localhost:8501`)

## 📊 Features

### Champion Recommendations
- Enter your summoner name (format: `Name#TAG`)
- Get AI-powered champion recommendations based on:
  - Your champion pool and performance
  - Current meta trends
  - Win rate predictions
  - Your playstyle analysis

### Performance Trends
- Visualize your KDA over recent matches
- Track win/loss patterns
- Analyze performance by role
- Identify improvement areas

### Data Export
- Export match history as CSV
- Export detailed match data as JSON
- Ideal for further analysis or record keeping

## ⚙️ Configuration

### API URL
If your Flask API runs on a different port, edit `streamlit_dashboard.py`:
```python
API_BASE_URL = "http://localhost:YOUR_PORT"
```

### Match Analysis Settings
- **Number of Matches**: 10-100 (default: 20)
- **Ranked Only**: Toggle to filter ranked games only
- More matches = better accuracy but slower analysis

## 💡 Tips

1. **First Time Setup**: Make sure your `.env` file has a valid `RIOT_API_KEY`
2. **Performance**: Start with 20 matches for quick results
3. **Accuracy**: Use 50+ matches for more accurate recommendations
4. **Ranked Analysis**: Enable "Ranked Games Only" for competitive insights
5. **Export**: Download data before closing to save your analysis

## 🐛 Troubleshooting

### API Not Connected
- Make sure Flask API is running: `python api/app.py`
- Check if port 5000 is available
- Verify your Riot API key is valid

### Slow Loading
- Reduce the number of matches to analyze
- Check your internet connection
- Riot API rate limits may apply

### Invalid Summoner Name
- Use format: `Name#TAG` (e.g., `HideOnBush#KR1`)
- Names are case-sensitive
- Include the full tagline

## 📝 Example Usage

1. Enter: `HideOnBush#KR1`
2. Set matches: `20`
3. Enable: `Ranked Games Only`
4. Click: `🚀 Analyze`
5. View recommendations and trends
6. Export data if needed

## 🎯 What's Next?

You can enhance this dashboard by:
- Adding real-time game tracking
- Implementing champion mastery displays
- Creating comparison features (compare with other players)
- Adding historical data storage
- Implementing match predictions

Enjoy analyzing your League of Legends performance! 🎮
