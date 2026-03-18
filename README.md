# WanderCheap — Full Stack Travel Blog

Budget travel blog with Python/Flask backend, SQLite database, and free API integrations.

---

## Project Structure

```
wandercheap-backend/
├── app.py                    ← Flask entry point
├── requirements.txt
├── .env.example              ← Copy to .env and fill in keys
├── .gitignore
│
├── api/                      ← Blueprint modules (one per feature)
│   ├── posts.py              ← Blog posts CRUD + SEO meta
│   ├── destinations.py       ← Destinations filter/search
│   ├── flights.py            ← Kiwi.com flight search + cache
│   ├── contact.py            ← Contact form → DB + EmailJS
│   ├── newsletter.py         ← Subscriber management
│   ├── analytics.py          ← GA4 config + internal tracking
│   ├── settings.py           ← Site settings + gear items
│   └── pages.py              ← HTML page serving + sitemap.xml
│
├── database/
│   ├── schema.sql            ← Full SQLite schema (8 tables)
│   ├── seed.sql              ← All initial data
│   ├── init_db.py            ← Run once to create the database
│   └── wandercheap.db        ← Created by init_db.py (gitignored)
│
└── static/                   ← All frontend files
    ├── css/style.css
    ├── js/
    │   ├── main.js           ← Navigation, filters, UI
    │   └── api.js            ← GA4, EmailJS, Kiwi, Newsletter
    ├── index.html
    ├── blog.html
    ├── destinations.html
    ├── gear.html
    ├── about.html
    └── pages/
        ├── post-thailand.html
        ├── post-flights.html
        ├── post-lisbon.html
        ├── post-colombia.html
        ├── post-georgia.html
        ├── post-insurance.html
        └── post-esim.html
```

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set up environment variables
```bash
cp .env.example .env
# Edit .env with your actual API keys
```

### 3. Initialise the database
```bash
python database/init_db.py
# Output: ✅ Database ready (7 posts, 13 destinations, 17 gear items)
```

### 4. Run the development server
```bash
python app.py
# → http://localhost:5000
```

---

## API Keys Setup (all free tiers)

### Google Analytics 4
| Step | Action |
|------|--------|
| 1 | Go to [analytics.google.com](https://analytics.google.com) |
| 2 | Create a new **Web** property |
| 3 | Copy your **Measurement ID** (format: `G-XXXXXXXXXX`) |
| 4 | Add to `.env` → `GA_TRACKING_ID=G-XXXXXXXXXX` |
| 5 | Also update in DB: `UPDATE settings SET value='G-XXXXXXXXXX' WHERE key='ga_tracking_id'` |

The frontend loads GA4 automatically via `/api/analytics/ga-config`.

---

### EmailJS (Contact Form)
Free tier: **200 emails/month**

| Step | Action |
|------|--------|
| 1 | Sign up at [emailjs.com](https://emailjs.com) |
| 2 | **Email Services** → Add Gmail or Outlook |
| 3 | **Email Templates** → Create template with variables: `{{from_name}}`, `{{from_email}}`, `{{subject}}`, `{{message}}` |
| 4 | Copy **Service ID**, **Template ID**, **Public Key** |
| 5 | Update `.env` and run: |

```bash
python - <<'EOF'
import sqlite3
conn = sqlite3.connect('database/wandercheap.db')
conn.execute("UPDATE settings SET value=? WHERE key='emailjs_service'",  ('service_xxxxx',))
conn.execute("UPDATE settings SET value=? WHERE key='emailjs_template'", ('template_xxxxx',))
conn.execute("UPDATE settings SET value=? WHERE key='emailjs_public'",   ('your_public_key',))
conn.commit(); conn.close(); print("EmailJS keys saved.")
EOF
```

---

### Kiwi.com Tequila API (Flight Search)
Free tier: **500 API calls/day** — we cache results for 6 hours so this goes far.

| Step | Action |
|------|--------|
| 1 | Register at [tequila.kiwi.com/portal](https://tequila.kiwi.com/portal) |
| 2 | Create a new API key |
| 3 | Add to `.env` → `KIWI_API_KEY=your_key` |
| 4 | Update in DB: `UPDATE settings SET value='your_key' WHERE key='kiwi_api_key'` |

Without a key the flight widget shows **realistic mock data** so the frontend works during development.

---

## API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/posts` | List posts (filter: category, region, featured, q) |
| GET | `/api/posts/<slug>` | Single post + SEO meta + related posts |
| POST | `/api/posts/<slug>/view` | Increment view counter |
| GET | `/api/posts/sitemap` | All slugs for sitemap |
| GET | `/api/destinations` | List destinations (filter: region, max_budget, q) |
| GET | `/api/destinations/<slug>` | Single destination + related posts |
| GET | `/api/destinations/regions` | Region list with counts |
| GET | `/api/flights/search` | Search flights via Kiwi (cached 6h) |
| GET | `/api/flights/popular` | Curated popular routes |
| GET | `/api/flights/cache` | Cache stats |
| POST | `/api/contact/send` | Save contact form message |
| GET | `/api/contact/messages` | Admin: list messages |
| POST | `/api/newsletter/subscribe` | Add subscriber |
| POST | `/api/newsletter/unsubscribe` | Remove subscriber |
| GET | `/api/newsletter/count` | Public subscriber count |
| GET | `/api/analytics/ga-config` | GA4 tracking ID for frontend |
| POST | `/api/analytics/track` | Record internal page view |
| GET | `/api/analytics/summary` | Admin: top pages + daily views |
| GET | `/api/settings/public` | Public settings (author, GA ID etc.) |
| GET | `/api/settings/gear` | All gear items grouped by category |
| GET | `/api/settings/gear/<cat>` | Gear for one category |
| GET | `/sitemap.xml` | Auto-generated XML sitemap |
| GET | `/robots.txt` | Robots.txt |

---

## Database Tables

| Table | Purpose |
|-------|---------|
| `posts` | Blog posts with full content, SEO, view counts |
| `destinations` | Countries with region, budget, description |
| `subscribers` | Newsletter emails with confirmation tracking |
| `contact_messages` | Contact form submissions |
| `flight_cache` | Kiwi API response cache (6h TTL) |
| `page_views` | Internal analytics (supplement to GA4) |
| `gear_items` | Products/tools with affiliate URLs |
| `settings` | Key/value site config (API keys, GA ID etc.) |

---

## SEO Features

Every page includes:
- `<title>` — unique, keyword-rich
- `<meta name="description">` — 150–160 chars
- `<meta name="keywords">`
- `<link rel="canonical">`
- Open Graph tags (`og:title`, `og:description`, `og:url`, `og:image`, `og:type`)
- Twitter Card tags
- JSON-LD structured data (WebSite schema on all pages, BlogPosting on posts)
- `/sitemap.xml` — auto-generated, includes all posts + destinations
- `/robots.txt` — allows all, discloses sitemap, blocks `/api/`

---

## Deployment

### Option A — Railway (recommended, free tier)
```bash
# Install Railway CLI, then:
railway init
railway up
railway domain   # get your public URL
```

### Option B — Render (free tier)
```
Build command:  pip install -r requirements.txt && python database/init_db.py
Start command:  gunicorn app:app
```

### Option C — VPS / Self-hosted
```bash
pip install gunicorn
gunicorn app:app --bind 0.0.0.0:5000 --workers 2
```

---

## Resetting the Database

```bash
python database/init_db.py --reset
# ⚠ Drops all data and re-seeds from seed.sql
```

---

*Built with Flask 3 · SQLite · Kiwi Tequila API · EmailJS · Google Analytics 4*
