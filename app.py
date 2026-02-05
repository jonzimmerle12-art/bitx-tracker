import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import pytz

# Page config for mobile
st.set_page_config(
    page_title="BITX 1% Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Dark mode CSS
st.markdown("""
<style>
    /* Force dark mode */
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    .main {
        padding: 0.5rem;
        background-color: #0e1117;
    }
    
    /* Metric cards */
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
        color: #fafafa;
    }
    
    [data-testid="stMetricLabel"] {
        color: #9ca3af;
    }
    
    div[data-testid="stMetric"] {
        background-color: #1e1e2e;
        padding: 12px;
        border-radius: 10px;
        border: 1px solid #2d2d3d;
    }
    
    /* Headers */
    h1 {
        font-size: 1.5rem !important;
        margin-bottom: 0.5rem !important;
        color: #fafafa !important;
    }
    
    h2 {
        font-size: 1.2rem !important;
        margin-top: 1rem !important;
        color: #fafafa !important;
    }
    
    /* Button */
    .stButton > button {
        background-color: #1e1e2e;
        color: #fafafa;
        border: 1px solid #3b82f6;
        border-radius: 8px;
        padding: 10px;
        font-size: 1rem;
        width: 100%;
    }
    
    .stButton > button:hover {
        background-color: #2d2d3d;
        border-color: #60a5fa;
    }
    
    /* Dataframes */
    .stDataFrame {
        background-color: #1e1e2e;
        border-radius: 10px;
    }
    
    [data-testid="stDataFrame"] > div {
        background-color: #1e1e2e;
    }
    
    .stDataFrame [data-testid="StyledLinkIconContainer"] {
        display: none;
    }
    
    /* Tables */
    table {
        background-color: #1e1e2e !important;
        color: #fafafa !important;
    }
    
    th {
        background-color: #262730 !important;
        color: #9ca3af !important;
    }
    
    td {
        background-color: #1e1e2e !important;
        color: #fafafa !important;
        border-color: #2d2d3d !important;
    }
    
    /* Dividers */
    hr {
        border-color: #2d2d3d;
    }
    
    /* Caption */
    .stCaption {
        color: #6b7280 !important;
    }
    
    /* Warning/Info boxes */
    .stAlert {
        background-color: #1e1e2e;
        color: #fafafa;
    }
    
    /* Spinner */
    .stSpinner > div {
        color: #fafafa;
    }
    
    /* Success rate highlight */
    .success-high {
        color: #10b981;
        font-weight: bold;
    }
    
    .success-low {
        color: #ef4444;
        font-weight: bold;
    }
    
    /* Custom metric styling */
    .metric-container {
        background: linear-gradient(135deg, #1e1e2e 0%, #262730 100%);
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #2d2d3d;
        margin: 5px 0;
    }
    
    .metric-label {
        color: #9ca3af;
        font-size: 0.85rem;
        margin-bottom: 4px;
    }
    
    .metric-value {
        color: #fafafa;
        font-size: 1.5rem;
        font-weight: 600;
    }
    
    .metric-value-green {
        color: #10b981;
        font-size: 1.5rem;
        font-weight: 600;
    }
    
    .metric-value-blue {
        color: #3b82f6;
        font-size: 1.5rem;
        font-weight: 600;
    }
    
    /* Summary section */
    .summary-box {
        background: linear-gradient(135deg, #0f2922 0%, #1a3d35 100%);
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #10b981;
        text-align: center;
    }
    
    /* Cheat sheet box */
    .cheat-box {
        background: linear-gradient(135deg, #1e1e2e 0%, #2d2d3d 100%);
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #3b82f6;
        margin: 10px 0;
    }
    
    /* Remove Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=60)  # Cache for 1 minute
def get_bitx_data():
    """Fetch today's BITX data including pre-market and after-hours"""
    
    # Try using download() with prepost=True
    eastern = pytz.timezone('US/Eastern')
    today = datetime.now(eastern).date()
    
    # Download with extended hours
    data = yf.download(
        "BITX", 
        start=today,
        interval="1m", 
        prepost=True,
        progress=False
    )
    
    if data.empty:
        # Fallback to Ticker method
        ticker = yf.Ticker("BITX")
        data = ticker.history(period="1d", interval="1m", prepost=True)
    
    if data.empty:
        return None, None, None
    
    # Flatten MultiIndex columns if present (from yf.download)
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    
    # Convert to Eastern Time if needed
    if data.index.tz is None:
        data.index = data.index.tz_localize('UTC').tz_convert(eastern)
    else:
        data.index = data.index.tz_convert(eastern)
    
    # Get the full data range for debug
    first_time = data.index[0].strftime('%I:%M %p')
    last_time = data.index[-1].strftime('%I:%M %p')
    debug_info = f"Data range: {first_time} - {last_time} ({len(data)} candles)"
    
    # Filter for 7am-8pm EST
    filtered_data = data.between_time('07:00', '20:00')
    
    return filtered_data, debug_info, len(data)

def calculate_opportunities(data):
    """Calculate 1% gain opportunities"""
    if data is None or len(data) == 0:
        return None, None, None
    
    opportunities = []
    
    for i in range(len(data)):
        buy_price = data['Close'].iloc[i]
        target_price = buy_price * 1.01
        
        # Check if target was hit in subsequent candles
        future_data = data.iloc[i+1:]
        if len(future_data) > 0:
            hit_target = (future_data['High'] >= target_price).any()
            if hit_target:
                # Find when target was hit
                hit_index = future_data[future_data['High'] >= target_price].index[0]
                opportunities.append({
                    'buy_time': data.index[i],
                    'buy_price': buy_price,
                    'sell_price': target_price,
                    'sell_time': hit_index
                })
    
    return opportunities, len(data), data

def group_by_timeframe(opportunities, data):
    """Group opportunities by hour and 15-min intervals from 7am-8pm EST"""
    
    # Create complete time slots for 7am-8pm EST
    hours = list(range(7, 21))  # 7am to 8pm (20:00)
    hour_labels = [f"{h}:00" for h in hours]
    
    # Create 15-minute slots
    fifteen_min_labels = []
    for h in hours:
        for m in [0, 15, 30, 45]:
            fifteen_min_labels.append(f"{h:02d}:{m:02d}")
    
    # Initialize empty dataframes with all time slots
    hourly = pd.DataFrame(index=hour_labels, columns=['Avg Buy', 'Count', 'Avg Sell', 'Success %'])
    hourly['Avg Buy'] = '-'
    hourly['Count'] = 0
    hourly['Avg Sell'] = '-'
    hourly['Success %'] = '-'
    
    fifteen_min = pd.DataFrame(index=fifteen_min_labels, columns=['Avg Buy', 'Count', 'Avg Sell', 'Success %'])
    fifteen_min['Avg Buy'] = '-'
    fifteen_min['Count'] = 0
    fifteen_min['Avg Sell'] = '-'
    fifteen_min['Success %'] = '-'
    
    # Count total candles per hour and 15-min slot from data
    if data is not None and len(data) > 0:
        data_df = data.copy()
        data_df['hour'] = data_df.index.hour
        data_df['minute_group'] = (data_df.index.minute // 15) * 15
        
        # Count candles per hour
        hourly_candles = data_df.groupby('hour').size()
        for hour, count in hourly_candles.items():
            label = f"{int(hour)}:00"
            if label in hourly.index:
                hourly.loc[label, 'Total'] = count
        
        # Count candles per 15-min slot
        data_df['time_label'] = data_df.apply(lambda x: f"{int(x['hour']):02d}:{int(x['minute_group']):02d}", axis=1)
        fifteen_candles = data_df.groupby('time_label').size()
        for label, count in fifteen_candles.items():
            if label in fifteen_min.index:
                fifteen_min.loc[label, 'Total'] = count
    
    if not opportunities:
        return hourly.drop(columns=['Total'], errors='ignore'), fifteen_min.drop(columns=['Total'], errors='ignore')
    
    df = pd.DataFrame(opportunities)
    df['hour'] = df['buy_time'].dt.hour
    df['minute_group'] = (df['buy_time'].dt.minute // 15) * 15
    
    # Aggregate hourly data
    hourly_data = df.groupby('hour').agg({
        'buy_price': ['mean', 'count'],
        'sell_price': 'mean'
    }).round(2)
    
    # Fill in hourly data
    for hour in hourly_data.index:
        label = f"{hour}:00"
        if label in hourly.index:
            count = int(hourly_data.loc[hour, ('buy_price', 'count')])
            hourly.loc[label, 'Avg Buy'] = f"${hourly_data.loc[hour, ('buy_price', 'mean')]:.2f}"
            hourly.loc[label, 'Count'] = count
            hourly.loc[label, 'Avg Sell'] = f"${hourly_data.loc[hour, ('sell_price', 'mean')]:.2f}"
            # Calculate success rate
            if 'Total' in hourly.columns and hourly.loc[label, 'Total'] > 0:
                total = hourly.loc[label, 'Total']
                success_rate = (count / total) * 100
                hourly.loc[label, 'Success %'] = f"{success_rate:.0f}%"
    
    # Aggregate 15-minute data
    df['time_label'] = df.apply(lambda x: f"{x['hour']:02d}:{x['minute_group']:02d}", axis=1)
    fifteen_data = df.groupby('time_label').agg({
        'buy_price': ['mean', 'count'],
        'sell_price': 'mean'
    }).round(2)
    
    # Fill in 15-minute data
    for label in fifteen_data.index:
        if label in fifteen_min.index:
            count = int(fifteen_data.loc[label, ('buy_price', 'count')])
            fifteen_min.loc[label, 'Avg Buy'] = f"${fifteen_data.loc[label, ('buy_price', 'mean')]:.2f}"
            fifteen_min.loc[label, 'Count'] = count
            fifteen_min.loc[label, 'Avg Sell'] = f"${fifteen_data.loc[label, ('sell_price', 'mean')]:.2f}"
            # Calculate success rate
            if 'Total' in fifteen_min.columns and fifteen_min.loc[label, 'Total'] > 0:
                total = fifteen_min.loc[label, 'Total']
                success_rate = (count / total) * 100
                fifteen_min.loc[label, 'Success %'] = f"{success_rate:.0f}%"
    
    # Remove the Total column before returning
    hourly = hourly.drop(columns=['Total'], errors='ignore')
    fifteen_min = fifteen_min.drop(columns=['Total'], errors='ignore')
    
    return hourly, fifteen_min

# Main app
st.markdown("## 📈 BITX 1% Tracker")

# Auto-refresh button
if st.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

# Fetch data
with st.spinner("Loading BITX data..."):
    data, debug_info, total_raw = get_bitx_data()

if data is None or len(data) == 0:
    st.warning("⚠️ No data available. Market may be closed.")
    eastern = pytz.timezone('US/Eastern')
    st.info(f"Current time: {datetime.now(eastern).strftime('%I:%M %p ET')}")
    st.caption("Market hours: 7:00 AM - 8:00 PM ET")
    
    # Show cheat sheet even when market is closed
    st.markdown("---")
    st.markdown("### 🎯 Trading Cheat Sheet")
    st.markdown("""
    <div class="cheat-box">
        <div class="metric-label">🚫 DON'T TRADE</div>
        <p>• Thursdays (47.8% loss rate)<br>
        • Fridays (36% loss rate)<br>
        • Gap down >2% at open<br>
        • BTC down >3% in 24h</p>
    </div>
    <div class="cheat-box">
        <div class="metric-label">✅ BEST CONDITIONS</div>
        <p>• Monday or Wednesday<br>
        • Gap up or small gap at open<br>
        • Always use 2.5% stop-loss</p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# Show debug info
if debug_info:
    st.caption(f"📊 {debug_info}")

# Calculate opportunities
opportunities, total_candles, price_data = calculate_opportunities(data)

# Current price and stats
current_price = data['Close'].iloc[-1]
target_price = current_price * 1.01
last_update = data.index[-1].strftime('%I:%M %p ET')
success_rate = (len(opportunities) / total_candles * 100) if total_candles > 0 else 0

# Display metrics using columns
col1, col2 = st.columns(2)

with col1:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">Current Price</div>
        <div class="metric-value">${current_price:.2f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">1% Target</div>
        <div class="metric-value-blue">${target_price:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    rate_class = "metric-value-green" if success_rate >= 50 else "metric-value"
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">Success Rate</div>
        <div class="{rate_class}">{success_rate:.1f}%</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">Opportunities</div>
        <div class="metric-value">{len(opportunities)}/{total_candles}</div>
    </div>
    """, unsafe_allow_html=True)

st.caption(f"📍 Last updated: {last_update}")

# Day of week indicator
eastern = pytz.timezone('US/Eastern')
today_dow = datetime.now(eastern).strftime('%A')
if today_dow in ['Thursday', 'Friday']:
    st.warning(f"⚠️ Today is {today_dow} - historically higher loss rate. Consider reduced position.")

# Group data
hourly, fifteen_min = group_by_timeframe(opportunities, data)

# Display breakdowns
st.markdown("---")
st.markdown("### 📊 Hourly Breakdown")
if not hourly.empty:
    st.dataframe(
        hourly,
        use_container_width=True,
        hide_index=False
    )
else:
    st.info("No opportunities found yet today")

st.markdown("---")
st.markdown("### ⏱️ 15-Minute Breakdown")
if not fifteen_min.empty:
    st.dataframe(
        fifteen_min,
        use_container_width=True,
        hide_index=False
    )
else:
    st.info("No opportunities found yet today")

# Summary stats at bottom
st.markdown("---")
if len(opportunities) > 0:
    avg_buy = sum(o['buy_price'] for o in opportunities) / len(opportunities)
    avg_sell = sum(o['sell_price'] for o in opportunities) / len(opportunities)
    avg_gain = avg_sell - avg_buy
    
    st.markdown("### 📈 Today's Summary")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="summary-box">
            <div class="metric-label">Avg Buy</div>
            <div class="metric-value-green">${avg_buy:.2f}</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="summary-box">
            <div class="metric-label">Avg Sell</div>
            <div class="metric-value-green">${avg_sell:.2f}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="summary-box">
            <div class="metric-label">Avg Gain</div>
            <div class="metric-value-green">${avg_gain:.2f}</div>
        </div>
        """, unsafe_allow_html=True)

# Cheat sheet at bottom
st.markdown("---")
st.markdown("### 🎯 Quick Reference")
st.markdown("""
<div class="cheat-box">
    <div class="metric-label">🚫 AVOID</div>
    <p style="margin: 5px 0; color: #fafafa;">Thu (47.8% loss) • Fri (36% loss) • Gap down >2% • BTC down >3%</p>
</div>
<div class="cheat-box">
    <div class="metric-label">✅ BEST</div>
    <p style="margin: 5px 0; color: #fafafa;">Mon/Wed • Gap up at open • After 3-day BTC dip (78% win) • 2.5% stop-loss</p>
</div>
""", unsafe_allow_html=True)

# Tip at bottom
st.markdown("---")
st.caption("💡 Add to home screen for app-like experience • Tap Refresh to update")
