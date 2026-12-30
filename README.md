# mnq-bias-dashboard

## Setup

The dashboard needs a [Finnhub](https://finnhub.io) API key. Never commit it. Either set the `FINNHUB_API_KEY` environment variable, or create `.streamlit/secrets.toml` (ignored by git):

```toml
FINNHUB_API_KEY = "your-key"
```

On Streamlit Community Cloud, add the same line under the app's Secrets settings.

```sh
pip install -r requirements.txt
streamlit run app.py
```
