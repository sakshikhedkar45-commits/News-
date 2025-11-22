# app.py
"""
Streamlit app to fetch news for topics:
 - "Bluechip Fund"
 - "India US Economy"

Supports time windows: 1 day, 1 week, 1 month, 3 months, 6 months.
Backend: NewsAPI by default. Optionally use Google Custom Search JSON API if you provide GOOGLE_API_KEY + CX.
"""

import streamlit as st
import requests
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

# ---------- CONFIG ----------
# Set your API keys as environment variables or paste here (NOT recommended for public repos)
NEWSAPI_KEY = st.secrets.get("NEWSAPI_KEY") or st.text_input("NewsAPI.org API Key (paste or configure in Streamlit secrets)", type="password")
GOOGLE_API_KEY = st.secrets.get("GOOGLE_API_KEY") or ""   # optional
GOOGLE_CX = st.secrets.get("GOOGLE_CX") or ""             # optional (programmable search engine id)

# ---------- HELPERS ----------
def get_date_range(window_label: str):
    today = datetime.utcnow()
    if window_label == "1 day":
        start = today - timedelta(days=1)
    elif window_label == "1 week":
        start = today - timedelta(weeks=1)
    elif window_label == "1 month":
        start = today - relativedelta(months=1)
    elif window_label == "3 months":
        start = today - relativedelta(months=3)
    elif window_label == "6 months":
        start = today - relativedelta(months=6)
    else:
        start = today - timedelta(days=7)
    return start.date().isoformat(), today.date().isoformat()

@st.cache_data(ttl=300)
def fetch_news_newsapi(query, from_date, to_date, page_size=50, api_key=None):
    """Fetch using NewsAPI.org /everything endpoint"""
    if not api_key:
        return {"status": "error", "message": "Missing NewsAPI key."}
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "from": from_date,
        "to": to_date,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": api_key,
    }
    r = requests.get(url, params=params, timeout=15)
    return r.json()

@st.cache_data(ttl=300)
def fetch_google_custom_search(query, from_date, to_date, api_key, cx, num=10):
    """Simple Google Custom Search JSON API usage (search results only).
    Note: Programmable Search Engine must be configured to search news or the whole web.
    """
    if not api_key or not cx:
        return {"error": "Missing GOOGLE_API_KEY or CX"}
    url = "https://www.googleapis.com/customsearch/v1"
    # Google Custom Search doesn't have a direct 'from' param. We pass query with a date hint.
    q = f'{query} after:{from_date} before:{to_date}'
    params = {"q": q, "key": api_key, "cx": cx, "num": num}
    r = requests.get(url, params=params, timeout=15)
    return r.json()

# ---------- UI ----------
st.set_page_config(page_title="News fetcher — Bluechip & India-US Economy", layout="wide")
st.title("News fetcher — Bluechip Fund  / India-US Economy")
st.markdown("Fetch news for time windows: 1 day | 1 week | 1 month | 3 months | 6 months. Uses NewsAPI.org by default.")

col1, col2 = st.columns([1,3])
with col1:
    query_choice = st.selectbox("Choose query", ["Bluechip Fund", "India US Economy"])
    window = st.selectbox("Time window", ["1 day","1 week","1 month","3 months","6 months"])
    provider = st.selectbox("Provider (recommended: NewsAPI.org)", ["NewsAPI.org", "Google Custom Search (advanced)"])
    max_results = st.slider("Max results", 5, 100, 25)
    btn = st.button("Fetch news")

with col2:
    st.info("Notes: NewsAPI.org requires an API key (https://newsapi.org/). If you prefer actual Google News search you can configure a Programmable Search Engine and provide GOOGLE_API_KEY + CX, but Google does not offer a dedicated Google News API.")

if btn:
    from_date, to_date = get_date_range(window)
    st.write(f"Searching **{query_choice}** from **{from_date}** to **{to_date}**")

    if provider == "NewsAPI.org":
        if not NEWSAPI_KEY:
            st.error("Please provide NewsAPI API key.")
        else:
            with st.spinner("Fetching from NewsAPI.org..."):
                res = fetch_news_newsapi(query_choice, from_date, to_date, page_size=max_results, api_key=NEWSAPI_KEY)
            if res.get("status") == "ok":
                articles = res.get("articles", [])
                st.success(f"Found {len(articles)} articles (NewsAPI).")
                for a in articles:
                    st.markdown(f"**[{a.get('source',{}).get('name')}] {a.get('title')}**")
                    st.write(a.get("description") or "")
                    st.write(f"Published at: {a.get('publishedAt')}")
                    st.markdown(f"[Read more]({a.get('url')})")
                    st.markdown("---")
            else:
                st.error(f"NewsAPI error: {res}")

    else:  # Google Custom Search
        if not (GOOGLE_API_KEY and GOOGLE_CX):
            st.error("Provide GOOGLE_API_KEY and GOOGLE_CX in Streamlit secrets to use Google Custom Search.")
        else:
            with st.spinner("Fetching from Google Custom Search..."):
                res = fetch_google_custom_search(query_choice, from_date, to_date, api_key=GOOGLE_API_KEY, cx=GOOGLE_CX, num=max_results)
            items = res.get("items", [])
            st.success(f"Found {len(items)} items (Custom Search).")
            for it in items:
                st.markdown(f"**{it.get('title')}**")
                st.write(it.get("snippet"))
                link = it.get("link")
                if link:
                    st.markdown(f"[Read more]({link})")
                st.markdown("---")

st.markdown("---")
st.markdown("### How to get keys")
st.markdown("- NewsAPI: https://newsapi.org (create free account and get API key).")
st.markdown("- Google Custom Search: Use Google Programmable Search Engine + Cloud API key. See Google Custom Search JSON API docs.")

st.caption("This app returns JSON results from the chosen provider; inspect links and sources before re-publishing content.")
