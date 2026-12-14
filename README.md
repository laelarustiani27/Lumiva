# Lumiva

**Create More. Explore More.**

Lumiva is an all-in-one AI creative workspace: ten focused tools, one calm
chatbot, and a bright, uncluttered home for writing, translating, summarizing,
designing and studying. This repository contains the complete **UI/UX phase** —
every screen is designed, responsive and interactive, with demo responses in
place of live AI calls.

Built with Django, Tailwind CSS and vanilla JavaScript.

---

## A quick look

| Area | What is inside |
| --- | --- |
| Public | Landing page, creator page, sign in, sign up |
| Workspace | Overview dashboard, AI tools library, 10 tool workspaces, AI chatbot |
| Personal | Profile, history, settings (account, appearance, language, notifications, security) |

Design language: lavender `#8B7CF6`, soft blue `#DCEBFF`, sky `#55B8F5`,
off-white canvas `#F8FAFF`, ink `#25304A`, slate `#78849A`, hairline border
`#E8ECF4`. Type is Plus Jakarta Sans; icons are Lucide. No dark mode, no black
backgrounds — everything stays light, soft and generous with whitespace.

---

## Demo credentials

The prototype uses a lightweight session account so the UI is explorable with
zero database setup.

- **Email:** `alya@lumiva.app`
- **Password:** `lumiva123`

Any email/username and any password of 6+ characters also work, and registration
creates a temporary in-session account. This is intentionally demo-only;
`django.contrib.auth` is the planned production swap.

---

## Getting started

### Requirements

- Python 3.12+
- Node.js 20+ (only needed to rebuild CSS)
- Optional: MySQL 8+ (SQLite is the default)

### Install and run

```powershell
# 1. Python environment
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Front-end tooling (only for CSS builds)
npm install

# 3. (Optional) local configuration
Copy-Item .env.example .env

# 4. Run
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The compiled stylesheet is committed, so the
site runs without a Node build.

### Useful npm scripts

```powershell
npm run css:build   # compile + minify Tailwind once
npm run css:watch   # rebuild on change while designing
npm run dev         # python manage.py runserver
npm run check       # python manage.py check
```

Tailwind scans templates and JavaScript, so after editing markup run
`npm run css:build` (or keep `css:watch` running).

### Docker

The repository ships with a production-style Docker setup: Gunicorn + WhiteNoise
for the Django app and MySQL 8 for the database.

```powershell
# 1. (Optional) create local configuration; Docker has safe defaults
Copy-Item .env.example .env

# 2. Build and start the app + database
docker compose up --build -d

# 3. Follow logs
docker compose logs -f web

# 4. Open http://localhost:8000
```

The demo account is created automatically on first boot
(`alya@lumiva.app` / `lumiva123`). Set `SEED_DEMO=0` in `.env` to skip it.

Useful commands:

```powershell
docker compose ps
docker compose exec web python manage.py createsuperuser
docker compose exec db mysql -ulumiva -plumiva lumiva
docker compose down            # stop, keep MySQL + media data
docker compose down -v         # stop and delete all Docker data
```

Data persistence:

- `mysql_data` volume — MySQL database
- `media_data` volume — uploaded images/audio

The container runs with `DJANGO_DEBUG=0`, so static files are collected and
served by WhiteNoise. Media files are served by Django from the mounted volume;
for high-traffic deployments put nginx/CDN in front.

---

## Routes

| Route | Page |
| --- | --- |
| `/` | Landing page |
| `/about-creator/` | About the creator (Laela Rustiani) |
| `/accounts/login/` | Sign in |
| `/accounts/register/` | Create account |
| `/dashboard/` | Workspace overview |
| `/tools/` | Tool library (search + category filters) |
| `/tools/<slug>/` | Tool workspace (10 tools) |
| `/chatbot/` | AI chatbot |
| `/history/` | Generation history, filters and detail modal |
| `/profile/` | My profile |
| `/settings/` | Settings tabs |
| `/accounts/logout/` | Log out |

Tool slugs: `audio-to-text`, `text-to-audio`, `translator`, `image-to-text`,
`text-to-image`, `auto-caption`, `ai-summarizer`, `grammar-checker`,
`ai-paraphraser`. The AI Chatbot is reachable at `/chatbot/` (and
`/tools/ai-chatbot/` redirects there).

Authenticated routes redirect to `/accounts/login/?next=…` when no demo session
is present.

---

## Project structure

```text
Lumiva/
├─ config/                  # settings, URLs, WSGI/ASGI
├─ apps/
│  ├─ core/                 # landing + creator page
│  ├─ accounts/             # demo auth, profile, settings, context processors
│  ├─ dashboard/            # workspace overview
│  ├─ tools/                # catalogue, library, workspaces, history
│  └─ chatbot/              # chat page
├─ templates/
│  ├─ base.html             # public shell
│  ├─ base_app.html         # workspace shell (sidebar + header)
│  ├─ partials/             # logo, navs, sidebar, header, cards, messages
│  ├─ accounts/             # auth, profile, settings
│  ├─ core/                 # landing, creator
│  ├─ dashboard/
│  ├─ tools/                # library, workspace dispatcher, 6 workspace types, history
│  └─ chatbot/
├─ src/input.css            # design system + component layer (source)
├─ static/
│  ├─ css/app.css           # compiled Tailwind output
│  ├─ js/lumiva.js          # all interactions
│  ├─ js/lucide.min.js      # vendored icon runtime
│  ├─ fonts/                # vendored Plus Jakarta Sans
│  └─ images/               # bloom art, favicon, portrait
├─ tailwind.config.js
├─ package.json
└─ requirements.txt
```

Interactive behaviour lives in `static/js/lumiva.js`: sidebar drawer, dropdowns,
toasts, password reveal and strength, demo autofill, tool filtering, chips,
character counters, uploads/drop zones, simulated generation, copy buttons,
history modal and deletion, settings tabs, avatar preview, chatbot demo replies,
sticky navigation and ⌘K / Ctrl K search focus.

Tool content is centralised in `apps/tools/catalog.py`. Replace the demo
handlers there (and in `static/js/lumiva.js`) with real API calls when the AI
phase begins.

---

## Configuration

`.env` is read automatically at startup (no extra dependency). All keys are
optional.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | dev key | Signing key — change in production |
| `DJANGO_DEBUG` | `1` | Set `0` for production behaviour |
| `DJANGO_ALLOWED_HOSTS` | `*` | Comma-separated hosts |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | localhost origins | Comma-separated origins |
| `DB_ENGINE` | `sqlite` | `sqlite` or `mysql` |
| `DB_NAME` | `lumiva` | MySQL database |
| `DB_USER` / `DB_PASSWORD` | `root` / empty | MySQL credentials |
| `DB_HOST` / `DB_PORT` | `127.0.0.1` / `3306` | MySQL host and port |
| `GEMINI_API_KEY` | empty | Reserved for the live AI phase |

### MySQL

```powershell
mysql -u root -p -e "CREATE DATABASE lumiva CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
pip install "mysqlclient>=2.2,<3"
```

Then set `DB_ENGINE=mysql` plus the `DB_*` values in `.env` and restart the
server. The UI phase does not require `migrate`; models and migrations arrive
with the production data layer.

---

## Phase status

- **Now:** complete responsive UI, navigation, demo auth, dashboard, profiles,
  settings, history and portfolio. Interactions are functional in the browser.
- **Next:** Django auth + models, persistent history, live Google Gemini calls
  for the tool workspaces and chatbot, then production deployment behind MySQL.

The interface is deliberately built so the AI layer can be added without
redesigning a single screen: every tool page already has input, options,
loading, result, error and history states.

---

## Notes

- Local fonts, icons and CSS are vendored/compiled, so the UI works offline and
  does not depend on a CDN.
- Screenshots and QA scaffolding from development are intentionally excluded
  from the repository.
- `python manage.py check` should stay clean before any hand-off.
