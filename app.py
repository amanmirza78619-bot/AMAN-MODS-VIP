import os, sqlite3, secrets, string, hashlib, hmac
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import Flask, request, jsonify, render_template, session, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", secrets.token_hex(32))
DB_PATH = os.environ.get("DATABASE_PATH", "keys.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
APP_NAME = os.environ.get("APP_NAME", "AMAN MODS VIP")
DURATIONS = {"1": 1}

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key_hash TEXT UNIQUE NOT NULL,
            key_hint TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            revoked INTEGER NOT NULL DEFAULT 0
        )""")

def hash_key(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def make_key():
    alphabet = string.ascii_uppercase + string.digits
    parts = ["".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3)]
    return "AMAN-" + "-".join(parts)

def now():
    return datetime.now(timezone.utc)

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def home():
    return render_template("index.html", app_name=APP_NAME)

@app.post("/api/keys/create")
def create_key():
    # Basic per-IP throttling; use a reverse-proxy/WAF limit as well in production.
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    with db() as c:
        recent = c.execute(
            "SELECT COUNT(*) n FROM keys WHERE created_at >= ? AND key_hint LIKE ?",
            ((now()-timedelta(hours=1)).isoformat(), ip[-8:] + "%")
        ).fetchone()["n"]
        if recent >= 5:
            return jsonify(ok=False, error="Is network se pichhle 1 ghante mein 5 keys ban chuki hain. Baad mein try karein."), 429
    data = request.get_json(silent=True) or {}
    days = str(data.get("days", "1"))
    if days not in DURATIONS:
        return jsonify(ok=False, error="Invalid duration"), 400
    key = make_key()
    created = now()
    expires = created + timedelta(days=DURATIONS[days])
    # Store only a hash; key is shown once to the user.
    with db() as c:
        c.execute("INSERT INTO keys(key_hash,key_hint,created_at,expires_at) VALUES(?,?,?,?)",
                  (hash_key(key), ip[-8:] + "…" + key[-4:], created.isoformat(), expires.isoformat()))
    return jsonify(ok=True, key=key, expires_at=expires.isoformat())

@app.post("/api/verify")
def verify_key():
    data = request.get_json(silent=True) or {}
    key = str(data.get("key", "")).strip().upper()
    if not key or len(key) > 80:
        return jsonify(valid=False, message="Invalid key")
    with db() as c:
        row = c.execute("SELECT expires_at, revoked FROM keys WHERE key_hash=?", (hash_key(key),)).fetchone()
    if not row:
        return jsonify(valid=False, message="Key not found")
    if row["revoked"]:
        return jsonify(valid=False, message="Key revoked")
    expiry = datetime.fromisoformat(row["expires_at"])
    if now() >= expiry:
        return jsonify(valid=False, message="Key expired")
    return jsonify(valid=True, expires_at=row["expires_at"], message="Key active")

@app.get("/admin/login")
def admin_login():
    return render_template("login.html")

@app.post("/admin/login")
def admin_login_post():
    supplied = request.form.get("password", "")
    if ADMIN_PASSWORD and hmac.compare_digest(supplied, ADMIN_PASSWORD):
        session["admin"] = True
        return redirect(url_for("admin"))
    flash("Password galat hai.")
    return redirect(url_for("admin_login"))

@app.post("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))

@app.get("/admin")
@admin_required
def admin():
    with db() as c:
        rows = c.execute("SELECT id,key_hint,created_at,expires_at,revoked FROM keys ORDER BY id DESC LIMIT 300").fetchall()
    return render_template("admin.html", rows=rows, app_name=APP_NAME)

@app.post("/admin/revoke/<int:key_id>")
@admin_required
def revoke(key_id):
    with db() as c:
        c.execute("UPDATE keys SET revoked=1 WHERE id=?", (key_id,))
    flash("Key revoke kar di gayi.")
    return redirect(url_for("admin"))

@app.get("/health")
def health():
    return {"ok": True, "service": APP_NAME}

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
