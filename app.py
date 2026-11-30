import os
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", secrets.token_hex(32))
DB_PATH = os.environ.get("DATABASE_PATH", "keys.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_hash TEXT NOT NULL UNIQUE,
                key_preview TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0
            )
        """)

def hash_key(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/generate")
def generate():
    # Keys are valid for 24 hours from creation.
    raw = "AMAN-" + secrets.token_urlsafe(18).replace("-", "").replace("_", "")[:20].upper()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=24)
    with db() as conn:
        conn.execute(
            "INSERT INTO keys (key_hash, key_preview, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (hash_key(raw), raw[:9] + "••••", now.isoformat(), expires.isoformat())
        )
    return render_template("index.html", new_key=raw, expiry=expires.strftime("%d %b %Y, %I:%M %p UTC"))

@app.post("/api/verify")
def verify():
    data = request.get_json(silent=True) or request.form
    key = (data.get("key") or "").strip()
    if not key:
        return jsonify(valid=False, message="Key required"), 400
    with db() as conn:
        row = conn.execute(
            "SELECT expires_at, revoked FROM keys WHERE key_hash = ?",
            (hash_key(key),)
        ).fetchone()
    if not row:
        return jsonify(valid=False, message="Invalid key"), 200
    expires = datetime.fromisoformat(row["expires_at"])
    if row["revoked"]:
        return jsonify(valid=False, message="Key revoked"), 200
    if datetime.now(timezone.utc) >= expires:
        return jsonify(valid=False, message="Key expired"), 200
    return jsonify(valid=True, expires_at=row["expires_at"]), 200

@app.get("/admin/login")
def admin_login():
    return render_template("login.html")

@app.post("/admin/login")
def admin_login_post():
    if not ADMIN_PASSWORD:
        flash("ADMIN_PASSWORD is not configured on the hosting service.")
        return redirect(url_for("admin_login"))
    if request.form.get("password", "") == ADMIN_PASSWORD:
        session["admin"] = True
        return redirect(url_for("admin"))
    flash("Password galat hai.")
    return redirect(url_for("admin_login"))

@app.post("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.get("/admin")
@admin_required
def admin():
    with db() as conn:
        rows = conn.execute("SELECT * FROM keys ORDER BY id DESC").fetchall()
    return render_template("admin.html", keys=rows)

@app.post("/admin/revoke/<int:key_id>")
@admin_required
def revoke(key_id):
    with db() as conn:
        conn.execute("UPDATE keys SET revoked = 1 WHERE id = ?", (key_id,))
    return redirect(url_for("admin"))

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
