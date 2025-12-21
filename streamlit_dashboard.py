import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="LoL Analytics Dashboard",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Base URL (adjust if your Flask API runs on a different port)
API_BASE_URL = "http://localhost:5000"

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #C89B3C;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #1e1e2e;
        padding: 1rem;
        border-radius: 10px;
        border: 2px solid #C89B3C;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown('<div class="main-header">⚔️ League of Legends Analytics Dashboard</div>', unsafe_allow_html=True)

# Sidebar for user input
with st.sidebar:
    st.header("🔍 Player Lookup")
    summoner_name_raw = st.text_input("Summoner Name", placeholder="Player#TAG")
    # Clean up the input - remove extra spaces
    summoner_name = summoner_name_raw.strip().replace(" #", "#").replace("# ", "#") if summoner_name_raw else ""
    
    # Region info
    st.info("🌎 **Region:** Americas (NA, BR, LAN, LAS)")
    st.caption("Note: API is currently configured for Americas region only. Players from EU, KR, or other regions won't be found.")
    
    st.markdown("---")
    st.header("⚙️ Settings")
    match_count = st.slider("Number of Matches to Analyze", 10, 100, 20, 5)
    ranked_only = st.checkbox("Ranked Games Only", value=True)
    
    st.markdown("---")
    st.markdown("### About")
    st.info("This dashboard provides comprehensive League of Legends player analytics including champion recommendations, performance trends, and match statistics.")

# Check API health
def check_api_health():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

# Load champions
@st.cache_data
def load_champions():
    try:
        response = requests.get(f"{API_BASE_URL}/api/champions", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {}
    except:
        return {}

# Get champion recommendations
def get_recommendations(summoner_name, count, ranked_only):
    with st.spinner("🔄 Fetching player data and analyzing matches..."):
        try:
            # Split summoner name and tag
            parts = summoner_name.split('#')
            if len(parts) != 2:
                st.error("Invalid format. Use: Name#TAG")
                return None
            
            payload = {
                "summoner_name": parts[0],
                "tag": parts[1],
                "count": count,
                "ranked_only": ranked_only
            }
            response = requests.post(
                f"{API_BASE_URL}/api/user/recommendations",
                json=payload,
                timeout=120
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"Error: {response.status_code} - {response.text}")
                return None
        except requests.exceptions.Timeout:
            st.error("⏱️ Request timed out. The API might be analyzing a large dataset.")
            return None
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
            return None

# Get performance trends
def get_performance_trends(summoner_name, count, ranked_only):
    with st.spinner("📊 Analyzing performance trends..."):
        try:
            # Split summoner name and tag
            parts = summoner_name.split('#')
            if len(parts) != 2:
                st.error("Invalid format. Use: Name#TAG")
                return None
            
            payload = {
                "summoner_name": parts[0],
                "tag": parts[1],
                "count": count,
                "ranked_only": ranked_only
            }
            response = requests.post(
                f"{API_BASE_URL}/api/user/performance-trends",
                json=payload,
                timeout=120
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return None
        except Exception as e:
            st.error(f"Error fetching trends: {str(e)}")
            return None

# Main content
api_healthy = check_api_health()

if not api_healthy:
    st.error("⚠️ API is not reachable. Please make sure the Flask API is running on http://localhost:5000")
    st.code("python api/app.py", language="bash")
    st.stop()

st.success("✅ API Connected")

# Display champion pool
champions = load_champions()
if champions:
    with st.expander("📚 View Champion Pool"):
        champ_df = pd.DataFrame(list(champions.items()), columns=["Champion ID", "Champion Name"])
        st.dataframe(champ_df, use_container_width=True)

# Main analysis section
if summoner_name:
    if "#" not in summoner_name:
        st.warning("⚠️ Please use format: Name#TAG (e.g., Doublelift#NA1)")
    else:
        # Show cleaned input
        parts = summoner_name.split('#')
        if len(parts) == 2:
            st.caption(f"🔍 Searching for: **{parts[0]}** with tag **#{parts[1]}**")
        st.markdown("---")
        
        # Create tabs for different analyses
        tab1, tab2, tab3 = st.tabs(["📊 Champion Recommendations", "📈 Performance Trends", "💾 Export Data"])
        
        with tab1:
            st.header("Champion Recommendations")
            
            if st.button("🚀 Analyze", key="recommend_btn"):
                data = get_recommendations(summoner_name, match_count, ranked_only)
                
                if data:
                    st.session_state['recommendations'] = data
            
            if 'recommendations' in st.session_state:
                data = st.session_state['recommendations']
                
                # The API returns a dict with roles as keys, each containing champion lists
                # Let's flatten this and calculate summary stats
                all_champions = []
                total_games = 0
                total_wins = 0
                
                for role, champs in data.items():
                    for champ in champs:
                        champ['role'] = role
                        all_champions.append(champ)
                        total_games += champ['games']
                        total_wins += champ['wins']
                
                # Display summary stats
                st.subheader("📌 Player Summary")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Champions Played", len(all_champions))
                with col2:
                    st.metric("Total Games", total_games)
                with col3:
                    winrate = (total_wins / total_games * 100) if total_games > 0 else 0
                    st.metric("Overall Win Rate", f"{winrate:.1f}%")
                with col4:
                    avg_kda = sum(c['avg_kda'] * c['games'] for c in all_champions) / total_games if total_games > 0 else 0
                    st.metric("Avg KDA", f"{avg_kda:.2f}")
                
                # Champion pool by role
                st.subheader("🎯 Your Champion Pool by Role")
                
                for role in sorted(data.keys()):
                    with st.expander(f"**{role.upper()}** ({len(data[role])} champions)"):
                        role_champs = data[role]
                        if role_champs:
                            role_df = pd.DataFrame(role_champs)
                            role_df['winrate_pct'] = role_df['winrate'] * 100
                            
                            # Create visualization
                            fig = px.bar(
                                role_df,
                                x='champion',
                                y='games',
                                color='winrate_pct',
                                hover_data=['avg_kda', 'avg_cs', 'avg_damage'],
                                title=f"{role.upper()} Champions",
                                labels={'games': 'Games Played', 'champion': 'Champion', 'winrate_pct': 'Win Rate (%)'},
                                color_continuous_scale='RdYlGn',
                                range_color=[0, 100]
                            )
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # Display table
                            display_df = role_df[['champion', 'games', 'wins', 'winrate_pct', 'avg_kda', 'avg_cs', 'avg_damage', 'avg_vision']].copy()
                            display_df.columns = ['Champion', 'Games', 'Wins', 'WR%', 'KDA', 'CS/min', 'Damage', 'Vision']
                            display_df['WR%'] = display_df['WR%'].round(1)
                            st.dataframe(
                                display_df,
                                use_container_width=True,
                                hide_index=True
                            )
        
        with tab2:
            st.header("Performance Trends")
            
            if st.button("📈 Analyze Trends", key="trends_btn"):
                trends = get_performance_trends(summoner_name, match_count, ranked_only)
                
                if trends:
                    st.session_state['trends'] = trends
            
            if 'trends' in st.session_state:
                trends = st.session_state['trends']
                
                # Display summary stats
                if trends.get('summary'):
                    summary = trends['summary']
                    st.subheader("📊 Overall Performance")
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total Games", summary.get('total_games', 0))
                    with col2:
                        st.metric("Win Rate", f"{summary.get('overall_winrate', 0):.1f}%")
                    with col3:
                        st.metric("Avg KDA", f"{summary.get('avg_kda', 0):.2f}")
                    with col4:
                        st.metric("Avg CS", f"{summary.get('avg_cs', 0):.1f}")
                
                # Performance over time
                if trends.get('timeline'):
                    timeline = trends['timeline']
                    history_df = pd.DataFrame(timeline)
                    
                    # KDA Trend with moving averages
                    st.subheader("📈 KDA Trend Over Time")
                    fig_kda = go.Figure()
                    fig_kda.add_trace(go.Scatter(
                        y=history_df['kda'],
                        mode='markers',
                        name='KDA',
                        marker=dict(color='lightgray', size=6),
                        opacity=0.5
                    ))
                    fig_kda.add_trace(go.Scatter(
                        y=history_df['kda_7game'],
                        mode='lines',
                        name='7-Game Average',
                        line=dict(color='#C89B3C', width=2)
                    ))
                    fig_kda.add_trace(go.Scatter(
                        y=history_df['kda_14game'],
                        mode='lines',
                        name='14-Game Average',
                        line=dict(color='#0BC5EA', width=2)
                    ))
                    fig_kda.update_layout(
                        xaxis_title="Match Number",
                        yaxis_title="KDA",
                        hovermode='x unified'
                    )
                    st.plotly_chart(fig_kda, use_container_width=True)
                    
                    # Win Rate Trend
                    st.subheader("🏆 Win Rate Trend")
                    fig_wr = go.Figure()
                    fig_wr.add_trace(go.Scatter(
                        y=history_df['winrate_7game'],
                        mode='lines',
                        name='7-Game Win Rate',
                        line=dict(color='#48BB78', width=2)
                    ))
                    fig_wr.add_trace(go.Scatter(
                        y=history_df['winrate_14game'],
                        mode='lines',
                        name='14-Game Win Rate',
                        line=dict(color='#38A169', width=2)
                    ))
                    fig_wr.update_layout(
                        xaxis_title="Match Number",
                        yaxis_title="Win Rate (%)",
                        hovermode='x unified'
                    )
                    st.plotly_chart(fig_wr, use_container_width=True)
                    
                    # Win/Loss visualization with champion info
                    st.subheader("⚔️ Match Results")
                    history_df['result_text'] = history_df['win'].apply(lambda x: 'Win' if x else 'Loss')
                    fig_wins = px.scatter(
                        history_df,
                        y='kda',
                        color='result_text',
                        size='gold',
                        hover_data=['champion', 'role', 'cs', 'damage', 'vision'],
                        title="Match Performance (bubble size = gold earned)",
                        color_discrete_map={'Win': '#48BB78', 'Loss': '#F56565'}
                    )
                    st.plotly_chart(fig_wins, use_container_width=True)
                    
                # Statistics by role
                if trends.get('role_performance'):
                    st.subheader("📊 Performance by Role")
                    role_perf = trends['role_performance']
                    
                    if role_perf:
                        role_df = pd.DataFrame([
                            {
                                'Role': role.upper(),
                                'Games': data['games'],
                                'Win Rate (%)': data['winrate'],
                                'Avg KDA': data['avg_kda'],
                                'Avg CS': data['avg_cs'],
                                'Avg Damage': data['avg_damage'],
                                'Avg Vision': data['avg_vision']
                            }
                            for role, data in role_perf.items()
                        ])
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            fig_role_wr = px.bar(
                                role_df,
                                x='Role',
                                y='Win Rate (%)',
                                title="Win Rate by Role",
                                color='Win Rate (%)',
                                color_continuous_scale='RdYlGn',
                                range_color=[0, 100]
                            )
                            st.plotly_chart(fig_role_wr, use_container_width=True)
                        
                        with col2:
                            fig_role_kda = px.bar(
                                role_df,
                                x='Role',
                                y='Avg KDA',
                                title="Average KDA by Role",
                                color='Avg KDA',
                                color_continuous_scale='Blues'
                            )
                            st.plotly_chart(fig_role_kda, use_container_width=True)
                        
                        # Display detailed table
                        st.dataframe(role_df, use_container_width=True, hide_index=True)
                
                # Champion statistics
                if trends.get('champion_stats'):
                    st.subheader("🏆 Top Champions")
                    champ_stats = trends['champion_stats'][:10]  # Top 10
                    champ_df = pd.DataFrame(champ_stats)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        fig_champ_games = px.bar(
                            champ_df,
                            x='champion',
                            y='games',
                            title="Most Played Champions",
                            color='winrate',
                            color_continuous_scale='RdYlGn'
                        )
                        st.plotly_chart(fig_champ_games, use_container_width=True)
                    
                    with col2:
                        fig_champ_kda = px.scatter(
                            champ_df,
                            x='games',
                            y='avg_kda',
                            size='winrate',
                            color='champion',
                            title="Champion Performance",
                            hover_data=['wins', 'avg_cs', 'avg_damage']
                        )
                        st.plotly_chart(fig_champ_kda, use_container_width=True)
                
                # Statistical Analysis
                if trends.get('statistical_analysis'):
                    st.subheader("📈 Statistical Analysis")
                    stats = trends['statistical_analysis']
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("### Overall Performance")
                        overall = stats.get('overall', {})
                        st.metric("Win Rate", f"{overall.get('winrate', 0):.1f}%")
                        st.caption(f"95% Confidence: {overall.get('winrate_ci_lower', 0):.1f}% - {overall.get('winrate_ci_upper', 0):.1f}%")
                        
                    with col2:
                        st.markdown("### Recent Trend")
                        trend = stats.get('trend_analysis', {})
                        improvement = trend.get('improvement', 0)
                        st.metric(
                            "Win Rate Change",
                            f"{improvement:+.1f}%",
                            delta=f"Last {trend.get('recent_games', 0)} games"
                        )
                        if trend.get('statistically_significant'):
                            st.success("✓ Statistically significant improvement!")
                        
                # Playstyle Analysis
                if trends.get('playstyle_clustering'):
                    st.subheader("🎮 Playstyle Analysis")
                    playstyle = trends['playstyle_clustering']
                    
                    st.info(f"**Dominant Playstyle:** {playstyle.get('dominant_playstyle', 'Unknown')}")
                    
                    if playstyle.get('playstyle_distribution'):
                        dist_df = pd.DataFrame(playstyle['playstyle_distribution'])
                        
                        fig_playstyle = px.pie(
                            dist_df,
                            values='count',
                            names='playstyle',
                            title="Playstyle Distribution",
                            hole=0.4
                        )
                        st.plotly_chart(fig_playstyle, use_container_width=True)
                        
                        # Show characteristics
                        for style in playstyle['playstyle_distribution']:
                            with st.expander(f"{style['playstyle']} ({style['percentage']:.1f}%)"):
                                chars = style['characteristics']
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Damage/min", f"{chars.get('damage_per_min', 0):.0f}")
                                    st.metric("CS/min", f"{chars.get('cs_per_min', 0):.1f}")
                                with col2:
                                    st.metric("Vision/min", f"{chars.get('vision_per_min', 0):.2f}")
                                    st.metric("Avg KDA", f"{chars.get('avg_kda', 0):.2f}")
                                with col3:
                                    st.metric("Kill Participation", f"{chars.get('kill_participation_rate', 0)*100:.1f}%")
        
        with tab3:
            st.header("Export Match Data")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📄 Export as CSV")
                if st.button("Download CSV", key="csv_btn"):
                    with st.spinner("Generating CSV..."):
                        try:
                            parts = summoner_name.split('#')
                            payload = {
                                "summoner_name": parts[0],
                                "tag": parts[1],
                                "count": match_count,
                                "ranked_only": ranked_only
                            }
                            response = requests.post(
                                f"{API_BASE_URL}/api/user/export-csv",
                                json=payload,
                                timeout=120
                            )
                            
                            if response.status_code == 200:
                                st.download_button(
                                    label="💾 Download CSV File",
                                    data=response.text,
                                    file_name=f"{summoner_name.replace('#', '_')}_matches.csv",
                                    mime="text/csv"
                                )
                            else:
                                st.error(f"Error: {response.status_code}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
            
            with col2:
                st.subheader("📋 Export as JSON")
                if st.button("Download JSON", key="json_btn"):
                    with st.spinner("Generating JSON..."):
                        try:
                            parts = summoner_name.split('#')
                            payload = {
                                "summoner_name": parts[0],
                                "tag": parts[1],
                                "count": match_count,
                                "ranked_only": ranked_only
                            }
                            response = requests.post(
                                f"{API_BASE_URL}/api/user/export-json",
                                json=payload,
                                timeout=120
                            )
                            
                            if response.status_code == 200:
                                st.download_button(
                                    label="💾 Download JSON File",
                                    data=json.dumps(response.json(), indent=2),
                                    file_name=f"{summoner_name.replace('#', '_')}_matches.json",
                                    mime="application/json"
                                )
                            else:
                                st.error(f"Error: {response.status_code}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")

else:
    # Welcome screen
    st.markdown("---")
    st.markdown("""
    ## 👋 Welcome to the LoL Analytics Dashboard!
    
    ### Getting Started:
    1. Enter your **Summoner Name** in the format `Name#TAG` in the sidebar
    2. **Important:** Your account must be in the **Americas region** (NA, BR, LAN, LAS)
    3. Adjust the number of matches to analyze (more = better accuracy)
    4. Choose whether to analyze ranked games only
    5. Click the analyze button to get insights!
    
    ### Features:
    - 🎯 **Champion Recommendations**: AI-powered suggestions based on your playstyle and current meta
    - 📊 **Performance Trends**: Track your KDA, win rate, and performance over time
    - 💾 **Data Export**: Download your match history in CSV or JSON format
    
    ### Region Note:
    - ⚠️ Currently supports **Americas** region only (NA, BR, LAN, LAS)
    - EU, KR, SEA, and OCE players won't be found
    - To support other regions, update `REGION_ROUTING` in `api/app.py`
    
    ### Tips:
    - For ranked analysis, use "Ranked Games Only" filter
    - Analyze at least 20 matches for accurate recommendations
    - Check performance trends to identify improvement areas
    """)
    
    # Example usage
    with st.expander("💡 Example"):
        st.code("Doublelift#NA1")
        st.caption("Format: Name#TAG (case sensitive, no spaces around #)")
        st.caption("Try also: C9 Sneaky#NA1, TL CoreJJ#NA1")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #888;'>
        Made with ❤️ for League of Legends players | 
        Powered by Riot Games API
    </div>
    """,
    unsafe_allow_html=True
)
