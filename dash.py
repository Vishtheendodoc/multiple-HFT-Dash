# frontend/dash.py - COMPLETE dashboard with ALL features
import streamlit as st
import pandas as pd
import requests
import time
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import numpy as np
import pytz

# ---------------- CONFIG ----------------
BACKEND_URL = st.secrets.get("BACKEND_URL", "https://your-backend-service.onrender.com")
DEFAULT_REFRESH = 60
IST = pytz.timezone("Asia/Kolkata")

# Initialize session state
if "alerts" not in st.session_state:
    st.session_state.alerts = []

# Sentiment color mapping
def sentiment_color(score):
    if score >= 3:
        return '#006400'
    elif score >= 1:
        return '#90EE90'
    elif score <= -3:
        return '#8B0000'
    elif score <= -1:
        return '#FF6347'
    else:
        return 'gray'

# ---------------- API CALLS ----------------
@st.cache_data(ttl=60)
def fetch_stocks():
    try:
        r = requests.get(f"{BACKEND_URL}/api/stocks", timeout=10)
        if r.status_code == 200:
            return r.json()
        return []
    except Exception as e:
        st.error(f"Error fetching stocks: {e}")
        return []

def fetch_latest_analysis(symbol: str):
    try:
        r = requests.get(f"{BACKEND_URL}/api/analysis/{symbol}", timeout=20)
        if r.status_code == 200:
            return r.json()
        return None
    except Exception as e:
        return None

def fetch_sentiment_history(symbol: str, limit: int = 500):
    try:
        r = requests.get(f"{BACKEND_URL}/api/sentiment_history/{symbol}?limit={limit}", timeout=20)
        if r.status_code == 200:
            return pd.DataFrame(r.json())
        return pd.DataFrame()
    except Exception as e:
        return pd.DataFrame()

def fetch_alerts(symbol: str, limit: int = 50):
    try:
        r = requests.get(f"{BACKEND_URL}/api/alerts/{symbol}?limit={limit}", timeout=10)
        if r.status_code == 200:
            return pd.DataFrame(r.json())
        return pd.DataFrame()
    except Exception as e:
        return pd.DataFrame()

def fetch_expiry_analysis(symbol: str):
    try:
        r = requests.get(f"{BACKEND_URL}/api/expiry_analysis/{symbol}", timeout=10)
        if r.status_code == 200:
            return r.json()
        return None
    except Exception as e:
        return None

def fetch_flow_summary(symbol: str):
    try:
        r = requests.get(f"{BACKEND_URL}/api/flow_summary/{symbol}", timeout=10)
        if r.status_code == 200:
            return pd.DataFrame(r.json())
        return pd.DataFrame()
    except Exception as e:
        return pd.DataFrame()

# ---------------- UI COMPONENTS ----------------
def render_sentiment_gauges(ce_sentiment, pe_sentiment):
    """Render CE/PE sentiment gauges - EXACTLY as in original"""
    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "indicator"}, {"type": "indicator"}]],
        subplot_titles=("Call Sentiment", "Put Sentiment")
    )
    
    fig.add_trace(go.Indicator(
        mode="gauge+number+delta",
        value=ce_sentiment,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "Calls"},
        gauge={
            'axis': {'range': [-5, 5]},
            'bar': {'color': "green" if ce_sentiment > 0 else "red"},
            'steps': [
                {'range': [-5, -3], 'color': "red"},
                {'range': [-3, -1], 'color': "orange"},
                {'range': [-1, 1], 'color': "gray"},
                {'range': [1, 3], 'color': "lightgreen"},
                {'range': [3, 5], 'color': "green"}
            ],
        }
    ), row=1, col=1)
    
    fig.add_trace(go.Indicator(
        mode="gauge+number+delta",
        value=pe_sentiment,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "Puts"},
        gauge={
            'axis': {'range': [-5, 5]},
            'bar': {'color': "green" if pe_sentiment > 0 else "red"},
            'steps': [
                {'range': [-5, -3], 'color': "red"},
                {'range': [-3, -1], 'color': "orange"},
                {'range': [-1, 1], 'color': "gray"},
                {'range': [1, 3], 'color': "lightgreen"},
                {'range': [3, 5], 'color': "green"}
            ],
        }
    ), row=1, col=2)
    
    fig.update_layout(height=300, margin=dict(t=40, b=0))
    return fig

def render_hft_scanner(log_df, underlying_prices):
    """Render HFT Algo Scanner - EXACTLY as in original"""
    if log_df.empty:
        st.warning("No data available for HFT scanner")
        return None
    
    # Time aggregation
    log_df['timestamp'] = pd.to_datetime(log_df['timestamp'])
    log_df['TimeSlot'] = log_df['timestamp'].dt.floor('1min').dt.strftime('%H:%M')
    
    # Aggregate flows
    flow_agg = log_df.groupby(['TimeSlot', 'flow_type']).agg({
        'activity_metric': 'sum',
        'mfi': 'mean'
    }).reset_index()
    
    # Get colors for each flow type
    flow_colors = {
        'Aggressive Call Buy': '#006400',
        'Heavy Call Short': '#DC143C',
        'Call Buy': '#2E8B57',
        'Call Short': '#FF6B6B',
        'Aggressive Put Buy': '#8B0000',
        'Heavy Put Write': '#228B22',
        'Put Buy': '#8B0000',
        'Put Write': '#90EE90',
        'Dark Pool CE': '#800080',
        'Dark Pool PE': '#800080'
    }
    
    # Create chart
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.6, 0.1, 0.3],
        subplot_titles=("📈 Spot Price", "💹 MFI", "🔍 HFT Algo Scanner")
    )
    
    # Price chart
    if underlying_prices is not None and not underlying_prices.empty:
        fig.add_trace(go.Scatter(
            x=underlying_prices.index,
            y=underlying_prices.values,
            mode='lines',
            name='Spot',
            line=dict(color='#00BFFF', width=2)
        ), row=1, col=1)
    
    # MFI chart
    mfi_data = log_df.groupby('TimeSlot')['mfi'].mean()
    fig.add_trace(go.Scatter(
        x=mfi_data.index,
        y=mfi_data.values,
        mode='lines',
        name='MFI',
        line=dict(color='#FFD700', width=2),
        fill='tonexty',
        fillcolor='rgba(255, 215, 0, 0.1)'
    ), row=2, col=1)
    
    fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.5, row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.5, row=2, col=1)
    
    # Flow bars - exclude low activity flows
    excluded = ['Call Activity', 'Put Activity', 'Call Buy', 'Put Buy', 'Low Activity']
    
    for flow_type in flow_agg['flow_type'].unique():
        if flow_type in excluded or flow_type not in flow_colors:
            continue
        
        flow_data = flow_agg[flow_agg['flow_type'] == flow_type]
        if not flow_data.empty:
            fig.add_trace(go.Bar(
                x=flow_data['TimeSlot'],
                y=flow_data['activity_metric'],
                name=flow_type,
                marker_color=flow_colors[flow_type],
                opacity=0.8
            ), row=3, col=1)
    
    fig.update_layout(
        title="🚀 Enhanced HFT Algo Scanner — Institutional Flow Detection with MFI",
        barmode='stack',
        height=900,
        showlegend=True,
        plot_bgcolor='white',
        paper_bgcolor='white'
    )
    
    # Remove scrollbar, allow pan
    for row in [1, 2, 3]:
        fig.update_xaxes(rangeslider_visible=False, fixedrange=False, row=row, col=1)
        fig.update_yaxes(fixedrange=False, row=row, col=1)
    
    return fig

def render_expiry_dashboard(analysis, expiry_data):
    """Render expiry day analysis dashboard - EXACTLY as in original"""
    st.markdown("---")
    
    expiry_date = analysis.get('expiry')
    is_expiry = analysis.get('is_expiry_day', False)
    
    if is_expiry:
        st.subheader("🔥 EXPIRY DAY SPECIAL ANALYSIS")
        st.markdown("⚠️ **TODAY IS EXPIRY DAY - ENHANCED FEATURES ACTIVE**")
    else:
        try:
            exp_date = datetime.strptime(expiry_date, "%Y-%m-%d").date()
            days_to_expiry = (exp_date - datetime.now(IST).date()).days
            st.subheader(f"📅 EXPIRY ANALYSIS ({days_to_expiry} days to expiry)")
        except:
            st.subheader("📅 EXPIRY ANALYSIS")
    
    # Time to expiry countdown
    try:
        expiry_time = datetime.strptime(f"{expiry_date} 15:30", "%Y-%m-%d %H:%M")
        expiry_time = IST.localize(expiry_time)
        current_time = datetime.now(IST)
        time_left = expiry_time - current_time
        
        if time_left.total_seconds() > 0:
            days_left = time_left.days
            hours_left = int((time_left.total_seconds() % 86400) // 3600)
            minutes_left = int((time_left.total_seconds() % 3600) // 60)
            st.markdown(f"⏰ **Time to Expiry: {days_left}d {hours_left}h {minutes_left}m**")
        else:
            st.markdown("🔥 **EXPIRED**")
    except:
        pass
    
    # Expiry metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if expiry_data and 'pin_probability' in expiry_data:
            st.metric("Pin Risk", f"{expiry_data['pin_probability']:.0f}%",
                     help=f"Pin strike: {expiry_data.get('pin_strike', 'N/A')}")
        else:
            st.metric("Pin Risk", "N/A")
    
    with col2:
        if expiry_data and 'reversal_score' in expiry_data:
            st.metric("Reversal Score", f"{expiry_data['reversal_score']:.0f}/100")
        else:
            st.metric("Reversal Score", "N/A")
    
    with col3:
        if expiry_data and 'gamma_wall' in expiry_data:
            st.metric("Gamma Wall", f"{expiry_data['gamma_wall']:.0f}")
        else:
            st.metric("Gamma Wall", "N/A")

def render_oi_distribution(options_data, underlying_price):
    """Render OI distribution - EXACTLY as in original"""
    df = pd.DataFrame(options_data)
    pivot_df = df.pivot(index='StrikePrice', columns='Type', values='OI').fillna(0)
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Call OI',
        x=pivot_df.index,
        y=pivot_df.get('CE', []),
        marker_color='#EF4444'
    ))
    
    fig.add_trace(go.Bar(
        name='Put OI',
        x=pivot_df.index,
        y=pivot_df.get('PE', []),
        marker_color='#3B82F6'
    ))
    
    # Mark current price
    fig.add_vline(x=underlying_price, line_dash="dash", line_color="blue",
                  annotation_text="Current Price")
    
    fig.update_layout(
        title="📊 Open Interest Distribution",
        xaxis_title="Strike Price",
        yaxis_title="Open Interest",
        barmode='group',
        height=400
    )
    
    return fig

def render_iv_analysis(options_data):
    """Render IV skew analysis - EXACTLY as in original"""
    df = pd.DataFrame(options_data)
    ce_df = df[df['Type'] == 'CE']
    pe_df = df[df['Type'] == 'PE']
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=ce_df['StrikePrice'],
        y=ce_df['IV'],
        mode='lines+markers',
        name='Call IV',
        line=dict(color='#3B82F6', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=pe_df['StrikePrice'],
        y=pe_df['IV'],
        mode='lines+markers',
        name='Put IV',
        line=dict(color='#EF4444', width=2)
    ))
    
    fig.update_layout(
        title="📈 Implied Volatility Skew",
        xaxis_title="Strike Price",
        yaxis_title="IV (%)",
        height=400
    )
    
    return fig

def render_greeks_analysis(options_data):
    """Render Greeks analysis"""
    df = pd.DataFrame(options_data)
    ce_df = df[df['Type'] == 'CE']
    pe_df = df[df['Type'] == 'PE']
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Delta Profile
        fig_delta = go.Figure()
        fig_delta.add_trace(go.Scatter(
            x=ce_df['StrikePrice'],
            y=ce_df['Delta'],
            mode='lines+markers',
            name='Call Delta',
            line=dict(color='#3B82F6', width=2)
        ))
        fig_delta.add_trace(go.Scatter(
            x=pe_df['StrikePrice'],
            y=pe_df['Delta'],
            mode='lines+markers',
            name='Put Delta',
            line=dict(color='#EF4444', width=2)
        ))
        fig_delta.update_layout(title="Delta Profile", height=300)
        st.plotly_chart(fig_delta, use_container_width=True)
    
    with col2:
        # Gamma Profile
        fig_gamma = go.Figure()
        fig_gamma.add_trace(go.Scatter(
            x=ce_df['StrikePrice'],
            y=ce_df['Gamma'],
            mode='lines+markers',
            name='Call Gamma',
            line=dict(color='#10B981', width=2)
        ))
        fig_gamma.add_trace(go.Scatter(
            x=pe_df['StrikePrice'],
            y=pe_df['Gamma'],
            mode='lines+markers',
            name='Put Gamma',
            line=dict(color='#F59E0B', width=2)
        ))
        fig_gamma.update_layout(title="Gamma Profile", height=300)
        st.plotly_chart(fig_gamma, use_container_width=True)

def render_writer_buyer_strength(options_data):
    """Render writer vs buyer strength - EXACTLY as in original"""
    df = pd.DataFrame(options_data)
    grouped = df.groupby(['StrikePrice', 'Type', 'SentimentBias'])['SentimentScore'].sum().reset_index()
    
    def filter_bias(df, bias_keyword):
        return df[df['SentimentBias'].str.contains(bias_keyword, case=False, na=False)]
    
    ce_buy = filter_bias(grouped[grouped['Type'] == 'CE'], 'Buying')
    ce_write = filter_bias(grouped[grouped['Type'] == 'CE'], 'Writing')
    pe_buy = filter_bias(grouped[grouped['Type'] == 'PE'], 'Buying')
    pe_write = filter_bias(grouped[grouped['Type'] == 'PE'], 'Writing')
    
    fig = go.Figure()
    fig.add_trace(go.Bar(x=ce_buy['StrikePrice'], y=ce_buy['SentimentScore'], 
                         name="CE Buy", marker_color="green"))
    fig.add_trace(go.Bar(x=ce_write['StrikePrice'], y=ce_write['SentimentScore'], 
                         name="CE Write", marker_color="red"))
    fig.add_trace(go.Bar(x=pe_buy['StrikePrice'], y=pe_buy['SentimentScore'], 
                         name="PE Buy", marker_color="lightgreen"))
    fig.add_trace(go.Bar(x=pe_write['StrikePrice'], y=pe_write['SentimentScore'], 
                         name="PE Write", marker_color="orange"))
    
    fig.update_layout(
        title="📊 Net Writer vs Buyer Strength by Strike (Split by CE/PE)",
        xaxis_title="Strike Price",
        yaxis_title="Sentiment Score",
        barmode="group",
        height=450
    )
    
    return fig

# ---------------- MAIN APP ----------------
st.set_page_config(page_title="Complete Options Dashboard", layout="wide")

st.title("🚀 COMPLETE NIFTY OPTIONS DASHBOARD")
st.caption(f"Backend: {BACKEND_URL}")

# Sidebar
with st.sidebar:
    st.header("⚙️ Dashboard Settings")
    
    stocks = fetch_stocks()
    if not stocks:
        st.error("Failed to load stocks")
        st.stop()
    
    symbol = st.selectbox("Select Symbol", [s['symbol'] for s in stocks])
    
    st.markdown("---")
    st.markdown("**⏱️ Refresh Settings**")
    refresh_interval = st.slider("Interval (seconds)", 30, 300, DEFAULT_REFRESH, 10)
    history_limit = st.number_input("History Limit", 100, 2000, 500, 100)
    
    auto_refresh = st.checkbox("Auto Refresh", value=True)
    manual_refresh = st.button("🔄 Refresh Now")
    
    st.markdown("---")
    st.markdown("**📊 Display Options**")
    show_hft_scanner = st.checkbox("HFT Scanner", value=True)
    show_expiry_analysis = st.checkbox("Expiry Analysis", value=True)
    show_greeks = st.checkbox("Greeks Analysis", value=True)
    show_writer_buyer = st.checkbox("Writer/Buyer Strength", value=True)

# Main content
placeholder = st.empty()

while True:
    with placeholder.container():
        # Fetch data
        analysis = fetch_latest_analysis(symbol)
        
        if not analysis:
            st.warning(f"⏳ Waiting for analysis data for {symbol}...")
            st.info("Backend is collecting data. This may take a few minutes on first run.")
            time.sleep(refresh_interval)
            continue
        
        # Header metrics
        st.subheader(f"📊 {symbol} - Live Complete Analysis")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Underlying", f"₹{analysis['underlying_price']:.2f}")
        
        with col2:
            st.metric("ATM Strike", f"{analysis['atm_strike']:.0f}")
        
        with col3:
            pcr = analysis['put_call_ratio']
            pcr_sentiment = "Bearish" if pcr > 1.2 else "Bullish" if pcr < 0.8 else "Neutral"
            st.metric("PCR", f"{pcr:.2f}", pcr_sentiment)
        
        with col4:
            ce_sent = analysis['ce_avg_sentiment']
            st.metric("CE Sentiment", f"{ce_sent:+.2f}")
        
        with col5:
            pe_sent = analysis['pe_avg_sentiment']
            st.metric("PE Sentiment", f"{pe_sent:+.2f}")
        
        # Live Alerts
        if analysis.get('alerts'):
            st.subheader("🚨 LIVE TRADING ALERTS")
            alerts_to_show = analysis['alerts'][:10]
            
            for alert in alerts_to_show:
                if any(word in alert for word in ["BREAKOUT", "EXTREME", "STRONG"]):
                    st.error(alert)
                elif any(word in alert for word in ["WARNING", "RISK"]):
                    st.warning(alert)
                else:
                    st.info(alert)
        
        # Straddle writes detection
        if analysis.get('straddle_writes'):
            st.warning(f"🔗 STRADDLE WRITING DETECTED at strikes: {', '.join(map(str, [int(s) for s in analysis['straddle_writes']]))}")
        
        # Sentiment Gauges
        st.subheader("🧭 CE/PE Zone Sentiment Gauges (ATM ±5)")
        fig_gauges = render_sentiment_gauges(ce_sent, pe_sent)
        st.plotly_chart(fig_gauges, use_container_width=True)
        
        # HFT Scanner
        if show_hft_scanner:
            st.subheader("🔍 HFT Algo Scanner - Multi-Strike Analysis")
            log_df = fetch_sentiment_history(symbol, history_limit)
            
            if not log_df.empty:
                # Get underlying prices
                underlying_prices = log_df.groupby('timestamp')['underlying_value'].first()
                
                fig_hft = render_hft_scanner(log_df, underlying_prices)
                if fig_hft:
                    st.plotly_chart(fig_hft, use_container_width=True, config={
                        "scrollZoom": True,
                        "displayModeBar": True,
                        "displaylogo": False
                    })
                
                # Flow Summary
                flow_summary = fetch_flow_summary(symbol)
                if not flow_summary.empty:
                    st.subheader("📊 Big Money Flow Analysis")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        total_vol = log_df['volume'].sum()
                        st.metric("Total Volume", f"{total_vol:,.0f}")
                    
                    with col2:
                        avg_mfi = log_df['mfi'].mean()
                        mfi_status = "Overbought" if avg_mfi > 70 else "Oversold" if avg_mfi < 30 else "Neutral"
                        st.metric("Avg MFI", f"{avg_mfi:.1f}", mfi_status)
                    
                    with col3:
                        aggressive = len(log_df[log_df['sentiment_bias'].str.contains('Aggressive', na=False)])
                        st.metric("⚡ Aggressive Flows", aggressive)
        
        # Expiry Analysis
        if show_expiry_analysis:
            expiry_data = fetch_expiry_analysis(symbol)
            render_expiry_dashboard(analysis, expiry_data)
        
        # Option Chain Analysis Tabs
        st.subheader("📋 Detailed Option Chain Analysis")
        
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 OI Distribution", 
            "📈 IV Analysis", 
            "🔢 Greeks",
            "📋 Data Table"
        ])
        
        with tab1:
            fig_oi = render_oi_distribution(analysis['options_data'], analysis['underlying_price'])
            st.plotly_chart(fig_oi, use_container_width=True)
        
        with tab2:
            fig_iv = render_iv_analysis(analysis['options_data'])
            st.plotly_chart(fig_iv, use_container_width=True)
        
        with tab3:
            if show_greeks:
                render_greeks_analysis(analysis['options_data'])
        
        with tab4:
            df_display = pd.DataFrame(analysis['options_data'])
            # Style the dataframe
            st.dataframe(df_display.style.applymap(
                lambda x: f'background-color: {sentiment_color(x)}' if isinstance(x, (int, float)) and -5 <= x <= 5 else '',
                subset=['SentimentScore']
            ), use_container_width=True, height=400)
        
        # Writer vs Buyer Strength
        if show_writer_buyer:
            with st.expander("📊 Net Writer vs Buyer Strength by Strike", expanded=False):
                fig_strength = render_writer_buyer_strength(analysis['options_data'])
                st.plotly_chart(fig_strength, use_container_width=True)
        
        # Footer
        st.markdown("---")
        st.caption(f"Last updated: {analysis['timestamp']} | Expiry: {analysis['expiry']}")
        
        # Show backend stats
        with st.expander("ℹ️ System Info"):
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Symbol:** {symbol}")
                st.write(f"**Is Expiry Day:** {'Yes' if analysis.get('is_expiry_day') else 'No'}")
                st.write(f"**Total Options:** {len(analysis['options_data'])}")
            with col2:
                st.write(f"**Total CE OI:** {analysis['total_ce_oi']/1000000:.2f}M")
                st.write(f"**Total PE OI:** {analysis['total_pe_oi']/1000000:.2f}M")
                st.write(f"**Active Alerts:** {len(analysis.get('alerts', []))}")
    
    if not auto_refresh and not manual_refresh:
        break
    
    if auto_refresh:
        time.sleep(refresh_interval)
        st.rerun()
    else:
        break