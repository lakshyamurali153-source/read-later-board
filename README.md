## 📚 Read Later Board

A self-hosted link manager that saves articles and pages, generates short summaries, flags dead links, and stops duplicates before they pile up. It runs as a Flask API with a web interface, backed by PostgreSQL, and packaged with Docker so it starts the same way on any machine.

## Why This Project Matters

Most read-later tools either lock your data inside a third-party service or don't check whether a saved page still exists. This project shows the full path from idea to running service:

- **Practical data handling:** URLs are normalized so `www.example.com/post/?utm_source=x` and `example.com/post` count as the same link.
- **Link health:** Dead pages (404, 410, 5xx, unreachable hosts) are flagged, and blocked pages (401, 403, 429) are marked separately instead of being treated as dead.
- **Useful previews:** Each saved link gets a short summary from the page's meta description or first real paragraph.
- **Deployable by design:** Docker Compose runs the app and database together, and the same setup can go to a cloud host.

## Features

- Save links with an optional title
- Automatic title and summary extraction
- Duplicate detection (returns `409 Conflict` with the existing entry)
- Dead link checking for one link or all links
- Mark links as read
- Filter by All, Unread, or Dead, and search by title, URL, or summary
- Responsive dark UI with live status badges

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Flask 3.0 |
| Web server | Gunicorn |
| Database | PostgreSQL 16 |
| DB driver | psycopg2 |
| Page parsing | requests, BeautifulSoup4 |
| Frontend | HTML, CSS, vanilla JavaScript |
| Containers | Docker, Docker Compose |

## Project Structure

```
read-later-board/
├── app.py              # Flask routes and API
├── db.py               # Database connection and schema
├── urlutils.py         # URL normalization for duplicate detection
├── fetcher.py          # Page fetching, summaries, status checks
├── templates/
│   └── index.html      # Web interface
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example        # Template for your local settings
├── .dockerignore
└── .gitignore
```

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (on Windows, enable WSL 2)
- Git

No Python or PostgreSQL installation is needed on your machine when you use Docker.

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/<your-username>/read-later-board.git
cd read-later-board
```

**2. Create your environment file**

```bash
cp .env.example .env
```

Edit `.env` and set your own values:

```
DB_NAME=links
DB_USER=postgres
DB_PASSWORD=choose-a-strong-password
```

Keep `.env` out of Git. It's listed in `.gitignore`.

**3. Start the app**

```bash
docker compose up --build
```

The first build takes a few minutes. Later starts are much faster.

**4. Open the board**

Go to **http://localhost:5000** in your browser.

## Usage

| Action | How |
|---|---|
| Save a link | Paste a URL in the top form and click **Save link** |
| Mark as read | Click **Mark read** on a card |
| Check one link | Click **Check** on a card |
| Check all links | Click **Check all links** in the toolbar |
| Delete | Click **Delete** on a card |
| Filter | Use the **All / Unread / Dead** chips |
| Search | Type in the search box |

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Web interface |
| `GET` | `/health` | Health check |
| `GET` | `/links` | List links. Optional: `?unread=true`, `?dead=true` |
| `POST` | `/links` | Add a link. Body: `{"url": "...", "title": "..."}` |
| `POST` | `/links/<id>/read` | Mark a link as read |
| `POST` | `/links/<id>/check` | Check one link |
| `POST` | `/check-all` | Check every link |
| `DELETE` | `/links/<id>` | Delete a link |

Example:

```bash
curl -X POST http://localhost:5000/links \
  -H "Content-Type: application/json" \
  -d '{"url": "https://docs.docker.com"}'
```

## Inspecting the Database

Open a SQL shell in the database container:

```bash
docker compose exec db psql -U postgres -d links
```

Then run `SELECT * FROM links;` to see saved entries.

## Useful Docker Commands

```bash
docker compose up              # start (keeps data)
docker compose down            # stop (keeps data)
docker compose down -v         # stop and delete all saved links
docker compose logs -f web     # watch app logs
```

## Limitations and Roadmap

- Link checks run synchronously, so large lists are slow. A background worker (RQ or Celery) is planned.
- Summaries are extractive. An LLM-based summary option is planned.
- Authentication is not included yet. Basic Auth or user accounts are planned.
- Duplicate protection relies on a database unique constraint, so a race condition returns a server error rather than a clean `409`.
- Planned: chapter tracking for serialized stories (e.g., Wattpad), with new-chapter detection.

Built by **Lakshya Murali** as a Docker and Flask learning project.
