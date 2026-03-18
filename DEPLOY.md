# WanderCheap — Deploy to Railway (Step-by-Step)

Railway is the recommended host: free tier, persistent filesystem (database survives deploys), automatic HTTPS, and deploys straight from GitHub.

---

## Prerequisites

- Your code pushed to a GitHub repository
- A Railway account (free) — sign up at **railway.app**
- Python 3.11+ (already in your repo)

---

## Step 1 — Prepare your GitHub repo

Make sure these files are committed and pushed:

```
wandercheap-backend/
├── app.py
├── requirements.txt       ← must include flask & gunicorn
├── Procfile               ← created in Step 2
├── .gitignore             ← database/*.db must be listed here
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   └── init_db.py
└── setup_admin.py
```

**Check your `.gitignore` includes:**
```
database/wandercheap.db
*.pyc
__pycache__/
.env
```

---

## Step 2 — Add a Procfile

Create a file called `Procfile` (no extension) in your project root:

```
web: gunicorn app:app --workers 2 --bind 0.0.0.0:$PORT
```

This tells Railway how to start your server.

---

## Step 3 — Deploy on Railway

1. Go to **railway.app** → New Project → Deploy from GitHub repo
2. Select your repository
3. Railway detects Python automatically
4. Click **Deploy** — it installs dependencies from `requirements.txt`

Your site will be live in ~60 seconds at a URL like `https://wandercheap-production.up.railway.app`

---

## Step 4 — Set environment variables

In Railway dashboard → your project → **Variables**, add:

| Variable | Value |
|----------|-------|
| `SECRET_KEY` | A long random string (generate at: `python -c "import secrets; print(secrets.token_hex(32))"`) |
| `FLASK_ENV` | `production` |
| `FLASK_DEBUG` | `false` |

Optional but recommended:
| Variable | Value |
|----------|-------|
| `GA_TRACKING_ID` | Your Google Analytics 4 ID (G-XXXXXXXXXX) |
| `KIWI_API_KEY` | Your Kiwi Tequila API key |

---

## Step 5 — Create the database

Railway gives you a **shell** to run commands. In Railway dashboard → your project → **Shell** tab:

```bash
# Create database and seed initial data
python database/init_db.py

# Create your admin login
python setup_admin.py
```

The database is stored at `database/wandercheap.db` and **persists between deploys** on Railway's filesystem.

---

## Step 6 — Add a custom domain (optional)

Railway dashboard → Settings → Domains → Add Custom Domain

Point your domain's DNS:
```
CNAME  www   your-app.up.railway.app
```

Railway handles HTTPS automatically via Let's Encrypt.

---

## Step 7 — Verify everything works

Visit these URLs after deployment:

| URL | Expected |
|-----|----------|
| `https://yoursite.com` | Homepage loads with posts |
| `https://yoursite.com/admin` | Admin login page |
| `https://yoursite.com/api/health` | `{"status":"ok"}` |
| `https://yoursite.com/sitemap.xml` | XML sitemap |

---

## Updating your blog after deployment

**To publish a new post:** Go to `/admin` → Blog Posts → New Post → Publish.
No redeploy needed. The database updates instantly.

**To update code** (CSS, JS, Python changes): Push to GitHub → Railway auto-redeploys in ~60 seconds.

**Database backup:** Admin dashboard → Settings → Download DB Backup.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError: flask` | Run `pip install -r requirements.txt` |
| `sqlite3.OperationalError: no such table` | Run `python database/init_db.py` in Railway shell |
| Admin login fails | Run `python setup_admin.py` in Railway shell |
| Static files 404 | Check `static_folder='static'` in `app.py` |
| Database resets on deploy | Railway Hobby plan ($5/mo) gives persistent volumes. Free tier works if you don't redeploy often. |

---

## Alternative hosts

| Host | Free tier | Notes |
|------|-----------|-------|
| **Railway** ✅ | $5 credit/month | Best for Flask + SQLite. Persistent filesystem. |
| **Render** | 750 hrs/month | Free but filesystem resets on deploy — use Render Disk ($1/mo) |
| **Fly.io** | 3 shared VMs | Good for Flask, needs `fly.toml` config |
| **PythonAnywhere** | 1 web app | Easy but limited free tier |
| **VPS (DigitalOcean)** | $6/month | Full control, use nginx + gunicorn |

---

*Generated for WanderCheap — Budget Travel Blog*
