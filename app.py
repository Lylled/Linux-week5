import os
import uuid

import pymysql
import requests
from flask import Flask, jsonify, render_template, request, session
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only")
app.config["SESSION_COOKIE_NAME"] = "viikko5_session"
# Nginx sends X-Forwarded-Prefix: /viikko5 so url_for() builds correct sub-path URLs
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:1b")
REVISION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "REVISION")


def get_db():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        database=os.environ.get("DB_NAME"),
        charset="utf8mb4",
        autocommit=True,
    )


def load_history(conv_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT role, content FROM messages "
                "WHERE conversation_id=%s ORDER BY id",
                (conv_id,),
            )
            return [{"role": r, "content": c} for r, c in cur.fetchall()]
    finally:
        conn.close()


def save_message(conv_id, role, content):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO messages (conversation_id, role, content) "
                "VALUES (%s, %s, %s)",
                (conv_id, role, content),
            )
    finally:
        conn.close()


def ask_model(messages):
    r = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={"model": MODEL, "messages": messages, "stream": False},
        timeout=170,
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


def conversation_id():
    if "cid" not in session:
        session["cid"] = str(uuid.uuid4())
    return session["cid"]


@app.get("/")
def index():
    return render_template("index.html", history=load_history(conversation_id()))


@app.post("/api/chat")
def chat():
    text = ((request.get_json(silent=True) or {}).get("message") or "").strip()
    if not text:
        return jsonify(error="Empty message"), 400
    cid = conversation_id()
    save_message(cid, "user", text)
    try:
        reply = ask_model(load_history(cid)[-20:])
    except requests.RequestException:
        return jsonify(error="The model did not respond"), 502
    save_message(cid, "assistant", reply)
    return jsonify(reply=reply)


@app.get("/docs")
def docs():
    return render_template("docs.html")


@app.get("/health")
def health():
    try:
        with open(REVISION_FILE) as f:
            sha = f.read().strip()
    except FileNotFoundError:
        sha = "unknown"
    return jsonify(status="ok", commit=sha)