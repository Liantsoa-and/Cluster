import json
import os
import uuid
from flask import Flask, jsonify, make_response, request
import redis

app = Flask(__name__)

SERVER_NAME = os.getenv("SERVER_NAME", "app")
SESSION_STORE = os.getenv("SESSION_STORE", "memory")  # "memory" ou "redis"
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
SESSION_TTL = 3600

# Stockage en mémoire locale (propre à chaque instance)
MEMORY_SESSIONS = {}

redis_client = None
if SESSION_STORE == "redis":
    redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


def save_session(session_id: str, data: dict) -> None:
    if SESSION_STORE == "redis":
        redis_client.setex(f"sess:{session_id}", SESSION_TTL, json.dumps(data))
    else:
        MEMORY_SESSIONS[session_id] = data


def load_session(session_id: str):
    if not session_id:
        return None
    if SESSION_STORE == "redis":
        raw = redis_client.get(f"sess:{session_id}")
        return json.loads(raw) if raw else None
    return MEMORY_SESSIONS.get(session_id)


@app.after_request
def add_server_header(response):
    response.headers["X-Server"] = SERVER_NAME
    return response


@app.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    username = body.get("username")
    password = body.get("password")

    if not username or not password:
        return jsonify({"error": "username et password requis", "server": SERVER_NAME}), 400

    session_id = str(uuid.uuid4())
    save_session(session_id, {"username": username})

    resp = make_response(
        jsonify({
            "message": "Connecté",
            "username": username,
            "server": SERVER_NAME,
            "store": SESSION_STORE,
        }),
        200,
    )
    resp.set_cookie("session_id", session_id, httponly=True)
    return resp


@app.get("/profil")
def profil():
    session_id = request.cookies.get("session_id")
    session = load_session(session_id)

    if not session:
        return jsonify({
            "error": "Session inconnue ou expirée",
            "server": SERVER_NAME,
            "store": SESSION_STORE,
        }), 401

    return jsonify({
        "username": session["username"],
        "server": SERVER_NAME,
        "store": SESSION_STORE,
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
