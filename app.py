from flask import Flask, request, jsonify, render_template
from db import db_cursor, init_db
from urlutils import normalize_url
from fetcher import fetch_page
app = Flask(__name__)
init_db()  # runs when gunicorn imports the module

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/links")
def list_links():
    # Optional filters: /links?unread=true or /links?dead=true
    sql = """SELECT id, url, title, summary, is_read, is_dead,
                    status_code, last_checked, created_at FROM links"""
    conditions = []
    if request.args.get("unread") == "true":
        conditions.append("is_read = FALSE")
    if request.args.get("dead") == "true":
        conditions.append("is_dead = TRUE")
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC"

    with db_cursor(dict_rows=True) as cur:
        cur.execute(sql)
        return jsonify(cur.fetchall())

@app.post("/links")
@app.post("/links")
def add_link():
    data = request.get_json(silent=True) or {}
    raw_url = (data.get("url") or "").strip()
    if not raw_url:
        return jsonify(error="url is required"), 400

    norm = normalize_url(raw_url)

    with db_cursor(dict_rows=True) as cur:
        cur.execute("SELECT id, url, title FROM links WHERE normalized_url = %s", (norm,))
        existing = cur.fetchone()
    if existing:
        return jsonify(error="duplicate", existing=existing), 409

    page = fetch_page(norm)
    title = data.get("title") or page["title"] or norm

    with db_cursor(dict_rows=True) as cur:
        cur.execute(
            """INSERT INTO links (url, normalized_url, title, summary,
                                  status_code, is_dead, last_checked)
               VALUES (%s, %s, %s, %s, %s, %s, NOW()) RETURNING id""",
            (norm, norm, title, page["summary"], page["status_code"], page["is_dead"]),
        )
        new_id = cur.fetchone()["id"]

    return jsonify(id=new_id, title=title, summary=page["summary"], is_dead=page["is_dead"]), 201
@app.post("/links/<int:link_id>/read")
def mark_read(link_id):
    with db_cursor() as cur:
        cur.execute("UPDATE links SET is_read = TRUE WHERE id = %s", (link_id,))
        if cur.rowcount == 0:
            return jsonify(error="not found"), 404
    return jsonify(ok=True)

@app.delete("/links/<int:link_id>")
def delete_link(link_id):
    with db_cursor() as cur:
        cur.execute("DELETE FROM links WHERE id = %s", (link_id,))
        if cur.rowcount == 0:
            return jsonify(error="not found"), 404
    return jsonify(ok=True)

def _check(link_id):
    with db_cursor(dict_rows=True) as cur:
        cur.execute("SELECT normalized_url FROM links WHERE id = %s", (link_id,))
        row = cur.fetchone()
    if not row:
        return None
    result = fetch_page(row["normalized_url"])
    with db_cursor() as cur:
        cur.execute(
            """UPDATE links SET status_code = %s, is_dead = %s, last_checked = NOW()
               WHERE id = %s""",
            (result["status_code"], result["is_dead"], link_id),
        )
    return result

@app.post("/links/<int:link_id>/check")
def check_link(link_id):
    result = _check(link_id)
    if result is None:
        return jsonify(error="not found"), 404
    return jsonify(status_code=result["status_code"], is_dead=result["is_dead"])

@app.post("/check-all")
def check_all():
    with db_cursor(dict_rows=True) as cur:
        cur.execute("SELECT id FROM links")
        ids = [row["id"] for row in cur.fetchall()]
    dead = [i for i in ids if (_check(i) or {}).get("is_dead")]
    return jsonify(checked=len(ids), dead_ids=dead)