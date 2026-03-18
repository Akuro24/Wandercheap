-- ═══════════════════════════════════════════════════════
--  WANDERCHEAP — Seed Data
-- ═══════════════════════════════════════════════════════

-- ── SETTINGS ──────────────────────────────────────────
INSERT OR IGNORE INTO settings(key, value) VALUES
    ('site_name',        'WanderCheap'),
    ('site_tagline',     'Budget Travel for Real People'),
    ('author_name',      'Brandon'),
    ('author_email',     'hello@wandercheap.com'),
    ('ga_tracking_id',   'G-XXXXXXXXXX'),
    ('emailjs_service',  'YOUR_EMAILJS_SERVICE_ID'),
    ('emailjs_template', 'YOUR_EMAILJS_TEMPLATE_ID'),
    ('emailjs_public',   'YOUR_EMAILJS_PUBLIC_KEY'),
    ('kiwi_api_key',     'YOUR_KIWI_API_KEY'),
    ('kiwi_partner_id',  'wandercheap'),
    ('posts_per_page',   '10'),
    ('cache_ttl_hours',  '6');

-- ── DESTINATIONS ──────────────────────────────────────
INSERT OR IGNORE INTO destinations(slug,name,country_code,region,emoji,daily_budget,budget_usd,description,guide_count,featured) VALUES
    ('thailand',      'Thailand',       'TH','asia',     '🇹🇭','~$30/day', 30,'The classic backpacker circuit — temples, islands, incredible food.',      14,1),
    ('vietnam',       'Vietnam',        'VN','asia',     '🇻🇳','~$25/day', 25,'From Hanoi to Ho Chi Minh on a shoestring. Street pho at every corner.',  12,1),
    ('indonesia',     'Indonesia',      'ID','asia',     '🇮🇩','~$35/day', 35,'Bali, Lombok, and beyond without the resort prices.',                       9,0),
    ('cambodia',      'Cambodia',       'KH','asia',     '🇰🇭','~$20/day', 20,'Angkor Wat at sunrise. The most affordable country in SEA.',                6,0),
    ('portugal',      'Portugal',       'PT','europe',   '🇵🇹','~$55/day', 55,'Western Europe cheapest gem. Pastel de nata and free beaches.',             8,1),
    ('albania',       'Albania',        'AL','europe',   '🇦🇱','~$30/day', 30,'Europe last hidden gem. Stunning Riviera, zero crowds, ultra cheap.',        5,0),
    ('north-macedonia','North Macedonia','MK','europe',   '🇲🇰','~$28/day', 28,'Lake Ohrid, Ottoman bazaars, cheapest food in Europe.',                     3,0),
    ('georgia',       'Georgia',        'GE','caucasus', '🇬🇪','~$22/day', 22,'Wine, mountains, legendary hospitality. Europe best-kept secret.',           5,1),
    ('armenia',       'Armenia',        'AM','caucasus', '🇦🇲','~$25/day', 25,'Ancient monasteries, apricot brandy, and hiking trails nobody talks about.', 3,0),
    ('colombia',      'Colombia',       'CO','americas', '🇨🇴','~$35/day', 35,'Vibrant cities, coffee farms, Caribbean beaches without the price tag.',    10,1),
    ('bolivia',       'Bolivia',        'BO','americas', '🇧🇴','~$18/day', 18,'South America cheapest country. Salt flats, jungle, $4 meals.',              4,0),
    ('morocco',       'Morocco',        'MA','africa',   '🇲🇦','~$40/day', 40,'Ancient medinas, Sahara sunsets, cheap tagines on every corner.',             8,1),
    ('tanzania',      'Tanzania',       'TZ','africa',   '🇹🇿','~$50/day', 50,'Budget safari is possible. Zanzibar beaches included.',                      5,0);

-- ── BLOG POSTS ────────────────────────────────────────
INSERT OR IGNORE INTO posts(slug,title,subtitle,category,region,country,emoji,read_minutes,excerpt,daily_budget,featured,thumbnail_url) VALUES
    ('thailand-on-30-dollars',    'Thailand on $30 a Day',                     'The Full Honest Breakdown',                      'budget', 'asia',     'Thailand', '🇹🇭', 8,  'Three weeks, every expense tracked — street food to island hopping.','$30/day',1,''),
    ('how-i-find-200-flights',    'How I Find $200 Flights to Asia Every Time', 'Kiwi.com alerts, booking windows & routing tricks','flights','',         '',         '✈️',  6,  'The exact setup that saves me $100–300 on every long-haul booking.', NULL,     1),
    ('lisbon-under-55',           'Lisbon Under $55/Day',                      'Neighbourhoods, Hostels & Hidden Eats',           'city',   'europe',   'Portugal', '🇵🇹', 7,  'The cheapest way to do Lisbon properly — markets over restaurants.',  '$55/day',1),
    ('colombia-on-35',            'Colombia on $35 a Day',                     'Medellín, Coffee Region & Cartagena',             'budget', 'americas', 'Colombia', '🇨🇴', 10, 'Three destinations back-to-back without tourist-tax hotels.',         '$35/day',1),
    ('georgia-22-dollars',        'Georgia at $22 a Day',                      'Europe Best-Kept Secret',                        'budget', 'caucasus', 'Georgia',  '🇬🇪', 8,  'Wine, mountains, strangers who feed you dinner. For $22 a day.',      '$22/day',0),
    ('travel-insurance-2025',     'Travel Insurance for Backpackers 2025',     'What You Actually Need',                         'tips',   '',         '',         '🛡️',  9,  'Tested 6 providers across real claims. The honest ranking.',          NULL,     0),
    ('airalo-esim-vs-local-sim',  'Airalo eSIM vs Local SIM',                  'Which Saves More Money Abroad?',                 'tips',   '',         '',         '📱',  5,  'Tested across 12 countries. The answer depends on trip length.',      NULL,     0);

-- ── GEAR ITEMS ────────────────────────────────────────
INSERT OR IGNORE INTO gear_items(name,category,emoji,price_range,description,affiliate_url,affiliate_partner,rating,badge,badge_class,sort_order) VALUES
    ('Osprey Farpoint 40',     'bags',    '🎒','~$160',    'The gold standard carry-on. Hip belt tucks away, fits every gauge.',          'https://www.rei.com',                    'REI',     5.0,'My Pick', 'bp',1),
    ('Tortuga Setout 35L',     'bags',    '🧳','~$130',    'Opens like a suitcase. Great for mixing work and travel.',                    'https://www.amazon.com',                 'Amazon',  4.0,'Budget',  'bb',2),
    ('Tom Bihn Daylight',      'bags',    '👜','~$75',     'Packs flat inside your main bag. Lightweight and indestructible.',            'https://www.tombihn.com',                'TomBihn', 5.0,NULL,      NULL,3),
    ('Eagle Creek Packing Cubes','bags',  '🗜️','~$35',    'Three cubes for clothes, accessories, cables. Never dig again.',             'https://www.amazon.com',                 'Amazon',  5.0,'Budget',  'bb',4),
    ('Pacsafe Coversafe X75',  'bags',    '🔒','~$30',     'Hidden waist wallet worn under clothes. Pickpocket-proof.',                  'https://www.amazon.com',                 'Amazon',  4.0,NULL,      NULL,5),
    ('Anker 65W Nano Charger', 'tech',    '🔌','~$28',     'Charges laptop, phone, tablet from one plug. Tiny, reliable.',               'https://www.amazon.com',                 'Amazon',  5.0,'My Pick', 'bp',1),
    ('Airalo eSIM',            'tech',    '🌍','From $4',  'Connected the moment you land. 190+ countries, no SIM queue.',               'https://airalo.tpo.lu/fCHtQrfe',         'Airalo',  5.0,'My Pick', 'bp',2),
    ('Anker PowerCore 10000',  'tech',    '🔋','~$22',     'Two full phone charges. Airline-safe. Never failed in 4 years.',             'https://www.amazon.com',                 'Amazon',  5.0,NULL,      NULL,3),
    ('Sony WH-1000XM5',        'tech',    '🎧','~$280',    'Transforms overnight buses. Worth it if you travel twice a year.',           'https://www.amazon.com',                 'Amazon',  5.0,'Premium', 'bpr',4),
    ('NordVPN',                'tech',    '🌐','~$3.50/mo','Encrypt hostel WiFi, access home streaming. 2-year plan best value.',        'https://nordvpn.tpo.lu/3EEjmiyF',        'NordVPN', 4.0,'My Pick', 'bp',5),
    ('SafetyWing Insurance',   'health',  '🛡️','~$42/mo', 'Monthly subscription, cancel anytime, covers 180+ countries.',               'https://safetywing.com',                 'SafetyWing',4.0,'My Pick','bp',1),
    ('AirHelp',                'health',  '⚖️','Free check','Auto-claims flight delay compensation. I recovered $400+ total.',          'https://airhelp.tpo.lu/W5fXJWaH',        'AirHelp', 5.0,'Free',    'bb',2),
    ('Sawyer Squeeze Filter',  'health',  '💧','~$30',     'Filter tap water anywhere. Paid back in 3 days vs buying bottles.',          'https://www.amazon.com',                 'Amazon',  5.0,'Budget',  'bb',3),
    ('Kiwi.com',               'booking', '✈️','Free',     'Multi-airline routing — saves $100–300 vs standard search engines.',         'https://kiwi.tpo.lu/x91Fgm03',           'Kiwi',    5.0,'My Pick', 'bp',1),
    ('Trip.com',               'booking', '🏨','Free',     'Best for budget hotels in Asia. Flash deals beat Booking.com often.',        'https://www.trip.com/t/D7h96HY9wT2',     'Trip',    4.0,NULL,      NULL,2),
    ('Klook',                  'booking', '🎡','Free',     '15–25% cheaper than guesthouse desk prices. Instant vouchers.',              'https://klook.tpo.lu/xh2cAmGk',          'Klook',   4.0,NULL,      NULL,3),
    ('Airalo eSIM',            'booking', '📱','From $4',  'Buy before you fly, connected immediately on landing. 190+ countries.',      'https://airalo.tpo.lu/fCHtQrfe',         'Airalo',  5.0,'My Pick', 'bp',4);
