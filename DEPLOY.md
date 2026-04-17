# 🚀 5-Minute Deploy Guide — GitHub + Streamlit Cloud

Goal: turn the `GammaRadar` folder into a public web app with a URL like
`https://gamma-radar-yourname.streamlit.app` that works on any device.

**Total time: ~5 minutes. Cost: $0. No credit card.**

---

## 📋 Prerequisites

- A GitHub account (sign up free at [github.com](https://github.com) if you don't have one)
- The `GammaRadar` folder on your Desktop

---

## Part 1 — Push code to GitHub (2 min)

### Method A: Easiest — web upload (no git needed)

1. Go to [github.com/new](https://github.com/new)
2. Repository name: `gamma-radar` (or any name you like)
3. Set to **Public** (required for free Streamlit Cloud tier)
4. Do NOT tick "Add README" or ".gitignore" (we already have them)
5. Click **Create repository**
6. On the next page, click the link **"uploading an existing file"**
7. Open the `GammaRadar` folder on your Desktop
8. **Select these files and folders** and drag them into the GitHub upload box:
   - `app.py`
   - `streamlit_app.py`
   - `requirements.txt`
   - `README.md`
   - `LICENSE`
   - `.gitignore`
   - `.streamlit/` (whole folder)
   - `DEPLOY.md` (this file)
   - `desktop_app.py` (optional, for desktop users)
   - `Setup.bat`, `GammaRadar.bat`, `GammaRadar.vbs`, `GammaRadar.command`, `Clean.bat`, `run.bat`, `run.sh` (optional)
   - `requirements-desktop.txt` (optional)

   **Do NOT upload:**
   - `.venv/` folder ← big and unnecessary
   - `.installed` ← local marker only
   - `__pycache__/` ← Python cache

9. Scroll down, add a commit message like "Initial commit", click **Commit changes**.

Your code is now on GitHub ✅

### Method B: If you have git installed (one-liner)

```bash
cd C:\Users\summer\Desktop\GammaRadar
git init
git add app.py streamlit_app.py requirements.txt README.md LICENSE .gitignore .streamlit DEPLOY.md
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/summerxiahang-tech/gamma-radar.git
git push -u origin main
```

---

## Part 2 — Deploy to Streamlit Cloud (3 min)

1. Go to **[share.streamlit.io](https://share.streamlit.io)**
2. Click **Sign in with GitHub** (authorize access if asked)
3. Click **New app** (top right)
4. Fill in:
   - **Repository**: `summerxiahang-tech/gamma-radar`
   - **Branch**: `main`
   - **Main file path**: `streamlit_app.py`
   - **App URL** (optional): pick a subdomain like `gamma-radar-yourname`
5. Click **Deploy!**

Wait 1-3 minutes — Streamlit Cloud will:
1. Pull your code from GitHub
2. Install `requirements.txt`
3. Launch the app
4. Give you a public URL

**Your app is now live at `https://<your-subdomain>.streamlit.app` ✨**

Bookmark it on your phone and laptop. Anyone with the URL can use it (read-only — no way for others to see your data since there is no saved state).

---

## 🔄 Updating your app later

After deployment, any time you push changes to GitHub, Streamlit Cloud **auto-redeploys**. No manual step.

To make an update via web:
1. Go to your GitHub repo → click the file you want to edit → pencil icon
2. Edit → Commit changes
3. Wait ~60 seconds — Streamlit Cloud redeploys automatically

---

## 🛠️ Troubleshooting

### Deploy fails with "ModuleNotFoundError"
Check that the missing module is in `requirements.txt`. Edit, commit, and Streamlit Cloud will retry.

### App is slow or times out
- Yahoo Finance rate-limits aggressive polling. Set auto-refresh to 30+ seconds.
- Streamlit Cloud free tier has 1 GB RAM — large tickers with huge option chains may be tight.

### "This app has gone to sleep"
Free-tier apps sleep after 7 days of inactivity. Click **Wake up** — comes back in ~60 seconds.

### Want to keep it private
Streamlit Cloud free tier **requires public repos**. Options:
1. Upgrade to Streamlit Community Cloud paid tier
2. Self-host on a Raspberry Pi / VPS (see [Docker](#docker) below)

### Want to use a custom domain (e.g. `gamma.mysite.com`)
Streamlit Cloud supports custom domains on paid plans. Free tier uses `*.streamlit.app`.

---

## 🐳 Alternative: Docker self-host (optional)

Create `Dockerfile`:
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "streamlit_app.py", "--server.address=0.0.0.0"]
```

Build and run:
```bash
docker build -t gamma-radar .
docker run -p 8501:8501 gamma-radar
```

Works on any server with Docker (AWS, DigitalOcean, your home server, etc.).

---

## ✅ Deploy checklist

- [ ] GitHub repo created (public)
- [ ] Required files uploaded: `app.py`, `streamlit_app.py`, `requirements.txt`, `.streamlit/config.toml`
- [ ] `.venv/` and `__pycache__/` NOT uploaded
- [ ] `streamlit_app.py` set as main file in Streamlit Cloud
- [ ] App URL opens and loads data

Once live, send me the URL (or screenshot) if anything looks off and I'll help debug.
