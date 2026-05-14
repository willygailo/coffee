# Coffee Shop Web Application

A full-stack coffee shop ordering and reservation system built with Flask, SQLAlchemy, and server-rendered HTML templates.

## Features

### Customer Features
- User registration, login, and logout
- Home page with hero section, featured items, and testimonials
- Menu browsing by category, search, price filter, and sorting
- **Reviews & Ratings** - Rate and review menu items
- **Order Tracking** - Visual tracking timeline (Placed → Preparing → Ready)
- **Reorder** - One-click reorder from order history
- Cart management and checkout flow
- Order history with cancel functionality
- Reservation booking and reservation history
- **User Dashboard** - Stats (total orders, pending, completed, total spent)
- **Faster Image Loading** - Lazy-loading images on list pages with async decoding

### Admin Features
- **Admin Dashboard** with analytics:
  - Total orders, pending, completed
  - Total revenue, today's revenue
  - Order status breakdown (pie chart)
  - Category performance (bar chart)
  - Top selling items
  - Last 7 days revenue
  - Recent orders
- **Auto-refresh** every 30 seconds
- Menu management (add, edit, delete items)
- Order management (update status, delete)
- Reservation management (update status)
- Menu image support via local static file or uploaded image
- Automatic image fallback placeholders

### Technical Features
- Beautiful home page with hero section and background image
- Responsive layout tuned for laptop and mobile
- Real-time cart updates
- Flash notifications
- Modal dialogs for editing
- Chart.js integration for analytics
- Static image caching for faster repeat visits

## Tech Stack

- **Backend**: Flask
- **Database**: SQLite with Flask-SQLAlchemy
- **Frontend**: HTML, CSS, JavaScript, Jinja templates
- **Auth**: Flask-Login
- **Charts**: Chart.js

## Project Structure

```text
coffee/
├── backend/
│   ├── app/
│   │   ├── models/          # Database models (User, MenuItem, Order, Review, etc.)
│   │   ├── routes/          # Route handlers (auth, menu, order, reservation, admin, api)
│   │   ├── utils/           # Utility functions (image handling)
│   │   ├── config.py        # App configuration
│   │   ├── extensions.py    # Flask extensions
│   │   └── __init__.py      # App factory
│   ├── database/
│   │   └── db.sqlite3       # SQLite database
│   ├── requirements.txt
│   ├── run.py               # App entry point
│   └── venv/                # Virtual environment
└── frontend/
    ├── static/
    │   ├── css/             # Stylesheets
    │   ├── images/          # Static images
    │   └── js/              # JavaScript
    └── templates/
        ├── admin/           # Admin templates (dashboard, manage_menu, manage_orders, manage_reservations)
        ├── auth/            # Auth templates (login, register)
        ├── components/      # Reusable components (navbar, footer)
        ├── user/            # User templates (menu, cart, orders, dashboard, etc.)
        └── home.html        # Home page with hero section
```

## Requirements

- Python 3.10+

## Setup

1. Go to the backend folder:

```bash
cd backend
```

2. Create a virtual environment:

```bash
python3 -m venv venv
```

3. Activate it:

```bash
source venv/bin/activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run The Server

Start the app with:

```bash
python run.py
```

The server runs on:

- Local: `http://127.0.0.1:5000`
- LAN: `http://<your-local-ip>:5000`

`backend/run.py` already does the following automatically on startup:

- creates the SQLite database if it does not exist
- creates the default admin account if missing
- seeds categories, tables, and sample menu items if the database is empty

## Share A Public Link Without A Token

If you want a real shareable public URL that works outside your Wi-Fi, use the included script:

```bash
cd backend
chmod +x share.sh
./share.sh
```

What it does:

- starts the Flask app if it is not already running
- tries a public tunnel automatically
- uses Cloudflare Quick Tunnel first
- falls back to `localhost.run` if Cloudflare cannot return a URL
- can also use `ngrok` if you set `NGROK_AUTHTOKEN`
- prints the first working public URL

Example output:

```text
Local URL : http://127.0.0.1:5000
Public URL: https://random-name.trycloudflare.com
Provider  : cloudflared
```

Notes:

- Keep the terminal open while the link is being used.
- The public URL changes each time you run the script.
- Stop it with `Ctrl+C`.
- If Cloudflare times out while requesting a Quick Tunnel, `share.sh` now retries automatically and then falls back to `localhost.run`.
- You can force a specific provider with `TUNNEL_PROVIDER=cloudflared ./share.sh`, `TUNNEL_PROVIDER=localhost-run ./share.sh`, or `TUNNEL_PROVIDER=ngrok ./share.sh`.
- You can also pass extra Cloudflare flags with `CLOUDFLARED_ARGS`, for example `CLOUDFLARED_ARGS="--loglevel debug --transport-loglevel debug" ./share.sh`.
- The link is public and anyone can open it while the script is running, but free tunnel providers can still rate-limit or disconnect idle sessions. For a stable no-expiry public URL, use real hosting or a named tunnel on your own domain.

## Share The Link On The Same Network

This app binds to `0.0.0.0:5000`, so other devices on the same Wi-Fi or LAN can open it.

1. Start the server:

```bash
cd backend
source venv/bin/activate
python run.py
```

2. Find your machine IP:

```bash
hostname -I
```

3. Share:

```text
http://YOUR_LOCAL_IP:5000
```

Example:

```text
http://192.168.1.23:5000
```

Notes:

- The terminal must stay open while others are using the app.
- The other device must be on the same network unless you use a tunneling service like `ngrok` or `cloudflared`.
- If the link does not open, check your firewall settings.

## Fallback Public Link With ngrok

If Cloudflare Quick Tunnel keeps timing out, you can use ngrok instead.

```bash
cd backend
chmod +x share-ngrok.sh
NGROK_AUTHTOKEN=YOUR_TOKEN ./share-ngrok.sh
```

Notes:

- `ngrok` is already installed on this machine, but it still needs an auth token.
- You can save the token once with `ngrok config add-authtoken YOUR_TOKEN`.
- After that, you can run `./share-ngrok.sh` without passing the token each time.
- `share.sh` in auto mode will also use ngrok if an auth token is already configured.

## No-Token Public Link With localhost.run

If you want another public link option without a token, use the SSH-based localhost.run tunnel.

```bash
cd backend
chmod +x share-localhost-run.sh
./share-localhost-run.sh
```

Notes:

- This still uses your Python app locally, but the public URL comes from an SSH tunnel.
- Keep the terminal open while the tunnel is active.
- If your network blocks outbound SSH, this method will fail too.

## Default Admin Account

The app creates this admin user automatically on first run:

- Email: `admin@restaurant.com`
- Password: `admin123`

## Menu Images

In the admin menu page, an item image can come from any of these:

- a local static filename like `latte.jpg`
- a static path like `images/menu/latte.png`
- an uploaded image file from the admin form

Uploaded menu images are saved under:

```text
frontend/static/images/menu/
```

External image URLs are intentionally disabled so menu images load from local static files instead of slower third-party hosts.

If an image is missing, invalid, or fails to load, the app shows a generated placeholder image instead.

### Image Performance Notes

- Menu grid and card images use `loading="lazy"` and `decoding="async"` to reduce initial page load cost.
- The menu detail hero image uses eager loading with high fetch priority for better LCP on detail pages.
- Static images under `/static/images/*` are served with long-lived browser cache headers (`max-age=2592000`, `immutable`).

## Main Routes

### Public

| Endpoint | Description |
|----------|-------------|
| `/` | Home page with hero section |
| `/menu/` | Browse menu items |
| `/reservation/` | Reservation page |
| `/api/menu` | Menu JSON API |
| `/api/categories` | Categories JSON API |

### Authentication

| Endpoint | Description |
|----------|-------------|
| `/login` | Login page |
| `/register` | Registration page |
| `/logout` | Logout current user |

### User

| Endpoint | Description |
|----------|-------------|
| `/order/dashboard` | User dashboard with stats |
| `/order/cart` | View shopping cart |
| `/order/add-to-cart` | Add item to cart |
| `/order/update-cart` | Update cart quantity |
| `/order/checkout` | Checkout page |
| `/order/my-orders` | User's order history |
| `/order/reorder/<id>` | Reorder previous order |
| `/order/cancel/<id>` | Cancel pending order |
| `/reservation/` | Create a reservation |
| `/reservation/my` | User's reservations |
| `/reservation/cancel/<id>` | Cancel pending reservation |

### Admin

| Endpoint | Description |
|----------|-------------|
| `/admin/` | Admin analytics dashboard |
| `/admin/menu` | Manage menu items (add, edit, delete) |
| `/admin/orders` | Manage customer orders |
| `/admin/order/update/<id>` | Update order status |
| `/admin/order/delete/<id>` | Delete order |
| `/admin/reservations` | Manage reservations |

### API

| Endpoint | Description |
|----------|-------------|
| `/api/menu` | Menu items JSON |
| `/api/categories` | Categories JSON |
| `/api/cart` | Cart contents |
| `/api/menu/<id>/rating` | Get item rating |
| `/api/menu/<id>/reviews` | Get/Add reviews |
| `/api/order/<id>/track` | Track order status |

## Development Notes

- Database file: `backend/database/db.sqlite3`
- Default Flask debug mode is enabled in `backend/run.py`
- Static assets are served from `frontend/static`
- Templates are loaded from `frontend/templates`
- Static file default cache age is configured in `backend/app/config.py` (`SEND_FILE_MAX_AGE_DEFAULT = 30 days`)

## Quick Start

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
```

For a no-token public link:

```bash
cd backend
source venv/bin/activate
chmod +x share.sh
./share.sh
```
