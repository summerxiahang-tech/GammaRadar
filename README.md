# 📈 Gamma Squeeze Radar

Real-time options analysis dashboard. Detect Gamma Squeeze setups, find the best strikes to sell covered calls, and read price direction from dealer gamma.

**Three ways to run:**
1. 🌐 **Public web app** — deploy free on Streamlit Cloud, get a URL to use from any device
2. 💻 **Local desktop app** — double-click to launch as a native window (Windows / macOS / Linux)
3. 🖥️ **Local browser mode** — `streamlit run app.py`

---

## ✨ Features

| Module | What it shows |
|---|---|
| **Live stock price** | Current price, day high/low, change |
| **Gamma Squeeze score** | 0-100 composite score with signal breakdown |
| **GEX distribution** | Dealer net gamma per strike; spot / Max Pain / Gamma Flip marked |
| **OI & Volume** | Call/put open interest and today's volume by strike |
| **💰 Covered Call optimizer** | Top 5 strikes to sell calls, with premium / prob OTM / yield |
| **Call / Put Walls** | Identify resistance/support zones |
| **Price candles** | 5-day 1-minute K-line |
| **Raw chain** | Full option chain data table |
| **Auto-refresh** | 15 / 30 / 60 second intervals |

---

## 🌐 Option 1: Deploy as Public Web App (Recommended)

Deploy free on Streamlit Cloud in 5 minutes. See **[DEPLOY.md](DEPLOY.md)** for the full walkthrough.

Summary:
1. Fork this repo (or create one and upload files)
2. Sign in to [share.streamlit.io](https://share.streamlit.io) with your GitHub
3. Click **New app** → pick the repo → main file = `streamlit_app.py`
4. Click **Deploy**

You get a URL like `https://your-app.streamlit.app` that works on phone, laptop, anywhere.

---

## 💻 Option 2: Local Desktop App

Windows:
1. Double-click `Setup.bat` (first time only — creates a local Python venv)
2. Double-click `GammaRadar.vbs` (daily use — silent native window)

macOS / Linux:
```bash
chmod +x GammaRadar.command
./GammaRadar.command
```

Requires Python **3.10+**. Installs into a local `.venv` (nothing system-wide).

---

## 🖥️ Option 3: Local Browser Mode

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at `http://localhost:8501`.

---

## 📊 How to Read the Dashboard

**Gamma Squeeze Score**

| Score | Meaning |
|---|---|
| ≥ 50 🔴 | High squeeze risk — watch if spot breaks the nearest Call Wall |
| 25–49 🟡 | Bullish bias with nearby resistance |
| -10 to 24 🟢 | Neutral / range-bound (Max Pain magnet) |
| ≤ -20 | Bearish bias — watch Put Wall support |

**Covered Call Optimizer — "Score" column**

Each OTM call strike is scored by:
```
score = premium × probability_OTM × liquidity_factor
```

The Top 5 strikes are the best risk-adjusted premium for a covered call. Two reco tiers:
- **🛡️ Conservative**: highest premium among strikes with ≥ 75% prob OTM (very unlikely to be called away)
- **⚔️ Aggressive**: highest premium among 60–75% prob OTM (more income, accepts ~25–40% assignment risk)

---

## 📚 Core Concepts

- **GEX**: Dealer hedging exposure. GEX > 0 suppresses vol; GEX < 0 amplifies (squeeze-prone)
- **Max Pain**: Strike where option buyers lose most money — tends to magnet price on expiry
- **Gamma Flip**: Where cumulative dealer gamma flips sign; market regime boundary
- **Call Wall**: Strike with highest call OI — short-term resistance
- **Put Wall**: Strike with highest put OI — short-term support
- **Covered Call**: Hold 100 shares, sell 1 OTM call; collect premium, cap upside at strike

---

## ⚠️ Disclaimers

- Data source: Yahoo Finance (~15 min delayed; OI updated once daily by OCC)
- Scoring is heuristic — **not investment advice**
- Options trading involves substantial risk. Do your own research.

---

## 📝 License

MIT. See [LICENSE](LICENSE).
