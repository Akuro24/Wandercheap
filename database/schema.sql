-- ═══════════════════════════════════════════════════════
--  WANDERCHEAP — SQLite Database Schema
--  Engine : SQLite 3
--  Created: 2025
-- ═══════════════════════════════════════════════════════

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;   -- better concurrent reads

-- ── 1. BLOG POSTS ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS posts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    slug         TEXT    NOT NULL UNIQUE,          -- URL-safe identifier
    title        TEXT    NOT NULL,
    subtitle     TEXT,
    category     TEXT    NOT NULL DEFAULT 'tips',  -- budget|flights|gear|tips|city
    region       TEXT,                             -- asia|europe|americas|africa|caucasus
    country      TEXT,
    emoji        TEXT    DEFAULT '✈️',
    author       TEXT    NOT NULL DEFAULT 'Brandon',
    read_minutes INTEGER DEFAULT 5,
    excerpt      TEXT,
    body_html    TEXT,                             -- stored rendered HTML
    daily_budget TEXT,                             -- e.g. "$30/day"
    published    INTEGER NOT NULL DEFAULT 1,       -- 0=draft, 1=live
    featured     INTEGER NOT NULL DEFAULT 0,
    thumbnail_url TEXT    NOT NULL DEFAULT '',          -- URL or /static/uploads/posts/filename
    cover_video   TEXT    NOT NULL DEFAULT '',          -- optional short video URL
    views        INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── 2. DESTINATIONS ───────────────────────────────────
CREATE TABLE IF NOT EXISTS destinations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    slug         TEXT    NOT NULL UNIQUE,
    name         TEXT    NOT NULL,
    country_code TEXT,                             -- ISO 3166-1 alpha-2
    region       TEXT    NOT NULL,                 -- asia|europe|americas|africa|caucasus
    emoji        TEXT    DEFAULT '🌍',
    daily_budget TEXT,
    budget_usd   INTEGER,                          -- numeric for sorting/filtering
    description  TEXT,
    guide_count  INTEGER DEFAULT 0,
    image_url    TEXT    DEFAULT '',                   -- hero image for destination card
    featured     INTEGER DEFAULT 0,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── 3. NEWSLETTER SUBSCRIBERS ─────────────────────────
CREATE TABLE IF NOT EXISTS subscribers (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    email        TEXT    NOT NULL UNIQUE,
    name         TEXT,
    source       TEXT    DEFAULT 'website',        -- which page/form
    confirmed    INTEGER DEFAULT 0,                -- email confirmed?
    active       INTEGER DEFAULT 1,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    confirmed_at TEXT
);

-- ── 4. CONTACT FORM MESSAGES ──────────────────────────
CREATE TABLE IF NOT EXISTS contact_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL,
    subject    TEXT,
    message    TEXT    NOT NULL,
    ip_address TEXT,
    read       INTEGER DEFAULT 0,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── 5. FLIGHT SEARCH CACHE ────────────────────────────
-- Caches Kiwi API responses to reduce API calls
CREATE TABLE IF NOT EXISTS flight_cache (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    cache_key    TEXT    NOT NULL UNIQUE,          -- hash of search params
    origin       TEXT    NOT NULL,
    destination  TEXT    NOT NULL,
    depart_date  TEXT,
    return_date  TEXT,
    response_json TEXT   NOT NULL,                 -- raw JSON from Kiwi
    hit_count    INTEGER DEFAULT 1,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    expires_at   TEXT    NOT NULL                  -- TTL: 6 hours
);

-- ── 6. PAGE ANALYTICS ─────────────────────────────────
-- Lightweight internal analytics (supplement to GA)
CREATE TABLE IF NOT EXISTS page_views (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    path       TEXT    NOT NULL,
    referrer   TEXT,
    user_agent TEXT,
    country    TEXT,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── 7. GEAR / PRODUCTS ────────────────────────────────
CREATE TABLE IF NOT EXISTS gear_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL,
    category     TEXT    NOT NULL,                 -- bags|tech|booking|health
    emoji        TEXT    DEFAULT '🎒',
    price_range  TEXT,
    description  TEXT,
    affiliate_url TEXT,
    affiliate_partner TEXT,
    rating       REAL    DEFAULT 4.5,
    badge        TEXT,                             -- "My Pick"|"Budget"|"Premium"
    badge_class  TEXT,                             -- bp|bb|bpr
    image_url    TEXT    DEFAULT '',                   -- product image URL
    sort_order   INTEGER DEFAULT 0,
    active       INTEGER DEFAULT 1
);

-- ── 8. SITE SETTINGS ──────────────────────────────────
CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ══ INDEXES ══════════════════════════════════════════
CREATE INDEX IF NOT EXISTS idx_posts_slug      ON posts(slug);
CREATE INDEX IF NOT EXISTS idx_posts_category  ON posts(category);
CREATE INDEX IF NOT EXISTS idx_posts_published ON posts(published);
CREATE INDEX IF NOT EXISTS idx_posts_featured  ON posts(featured);
CREATE INDEX IF NOT EXISTS idx_dest_region     ON destinations(region);
CREATE INDEX IF NOT EXISTS idx_dest_budget     ON destinations(budget_usd);
CREATE INDEX IF NOT EXISTS idx_subs_email      ON subscribers(email);
CREATE INDEX IF NOT EXISTS idx_cache_key       ON flight_cache(cache_key);
CREATE INDEX IF NOT EXISTS idx_cache_expires   ON flight_cache(expires_at);
CREATE INDEX IF NOT EXISTS idx_views_path      ON page_views(path);
CREATE INDEX IF NOT EXISTS idx_views_date      ON page_views(created_at);

-- ══ TRIGGERS ═════════════════════════════════════════
-- Auto-update updated_at on posts
CREATE TRIGGER IF NOT EXISTS posts_updated_at
    AFTER UPDATE ON posts
    BEGIN
        UPDATE posts SET updated_at = datetime('now') WHERE id = NEW.id;
    END;
