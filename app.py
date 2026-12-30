import os
import time

import pandas as pd
import requests
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="MNQ Trading Bias Dashboard", layout="wide")
st.title("📊 MNQ Intraday Bias Dashboard")

# 🔄 AUTOMATIC REFRESH LOOP (Every 60 Seconds)
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = time.time()

# 🔑 Finnhub API key: set FINNHUB_API_KEY as an environment variable or Streamlit secret
def load_api_key():
    key = os.environ.get("FINNHUB_API_KEY")
    if key:
        return key
    try:
        return st.secrets["FINNHUB_API_KEY"]
    except (KeyError, FileNotFoundError):
        return None

API_KEY = load_api_key()
if not API_KEY:
    st.error("Finnhub API key missing. Set FINNHUB_API_KEY as described in the README.")
    st.stop()

# 1. Macro Indicators Section
st.header("🌐 Global Macro Sentiment")

@st.cache_data(ttl=60)
def fetch_macro_data():
    # US 10-Year Treasury Yield from Yahoo Finance (index quotes are not on Finnhub's free plan)
    try:
        info = yf.Ticker("^TNX").fast_info
        price_now = float(info["lastPrice"])
        prev_close = float(info["previousClose"])
    except Exception:
        return None, None
    if not (price_now > 0 and prev_close > 0):
        return None, None
    return price_now, ((price_now - prev_close) / prev_close) * 100

curr_yield, yield_chg = fetch_macro_data()

if curr_yield is not None:
    st.metric(label="US 10-Year Treasury Yield", value=f"{curr_yield:.2f}%", delta=f"{yield_chg:+.2f}%")
else:
    st.warning("Treasury yield data unavailable.")

# 2. Big Tech Watchlist Section
st.header("🍏 Big Tech Market Weight (Nasdaq-100 Drivers)")

tech_tickers = {
    "MSFT": "Microsoft",
    "AAPL": "Apple",
    "NVDA": "Nvidia",
    "AMZN": "Amazon",
    "GOOG": "Alphabet",
    "META": "Meta Platforms"
}

def fetch_quote(ticker):
    """Return (price, % change from previous close), or (None, None) if unavailable."""
    try:
        res = requests.get(
            "https://finnhub.io/api/v1/quote",
            params={"symbol": ticker},
            headers={"X-Finnhub-Token": API_KEY},
            timeout=10,
        )
        res.raise_for_status()
        quote = res.json()
        price_now = float(quote["c"])
        prev_close = float(quote["pc"])
    except (requests.RequestException, KeyError, TypeError, ValueError):
        return None, None
    # Finnhub returns zeros when it has no quote for a symbol
    if not (price_now > 0 and prev_close > 0):
        return None, None
    return price_now, ((price_now - prev_close) / prev_close) * 100

@st.cache_data(ttl=60)
def fetch_stock_data():
    data_list = []
    green_count = 0
    red_count = 0
    missing = []
    
    for ticker, name in tech_tickers.items():
        price_now, pct_change = fetch_quote(ticker)
        available = price_now is not None

        if not available:
            missing.append(ticker)
        elif pct_change > 0:
            green_count += 1
        elif pct_change < 0:
            red_count += 1

        data_list.append({
            "Ticker": ticker,
            "Company": name,
            "Price": f"${price_now:.2f}" if available else "Unavailable",
            "Daily Change (%)": f"{pct_change:+.2f}%" if available else "Unavailable",
            "raw_pct": pct_change
        })
    return pd.DataFrame(data_list), green_count, red_count, missing

df, green_count, red_count, missing = fetch_stock_data()

# Render table layout without the annoying left-side index numbers (0, 1, 2...)
if not df.empty:
    st.dataframe(df[["Ticker", "Company", "Price", "Daily Change (%)"]], use_container_width=True, hide_index=True)
else:
    st.error("Market data feed unavailable.")

# 3. Market Bias System Execution Output
st.header("⚡ Intraday MNQ Directional Bias")
if missing:
    st.error(f"NO BIAS: Quotes unavailable for {', '.join(missing)}. A bias needs all 6 Tech giants.")
elif green_count == 6:
    st.success("🟢 STRONGLY BULLISH: All 6 Tech giants are green. Focus strictly on MNQ long setups.")
elif red_count == 6:
    st.error("🔴 STRONGLY BEARISH: All 6 Tech giants are red. Focus strictly on MNQ short setups.")
elif green_count >= 4:
    st.info("🟡 MILDLY BULLISH: Tech heavily favors upside. Look for long entries at support.")
elif red_count >= 4:
    st.info("🟡 MILDLY BEARISH: Tech heavily favors downside. Look for short entries at resistance.")
else:
    st.warning("⚪ CHOPPY / RANGE-BOUND: Mixed market signals. Scalp the ranges or stand aside.")

# 🔄 Background continuous 60-second page rerun loop
time.sleep(60)
st.rerun()
