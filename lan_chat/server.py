"""Threaded TCP chat server with local accounts and message history.

Educational LAN demo. Traffic is plaintext; do not expose this service publicly.
"""
import hashlib
import hmac
import json
import secrets
import socket
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

HOST, PORT = "0.0.0.0", 5050
DB = Path(__file__).parent / "chat.db"
MAX_LINE = 8192
clients = {}  # socket -> (username, room)
clients_lock = threading.RLock()


def db():
    conn = sqlite3.connect(DB, timeout=5)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            username TEXT PRIMARY KEY, salt BLOB NOT NULL, password_hash BLOB NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL,
            username TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_messages_room_id ON messages(room, id)")


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)


def send(sock, payload):
    data = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
    sock.sendall(data)


def recv_line(file_obj):
    line = file_obj.readline(MAX_LINE + 1)
    if len(line) > MAX_LINE:
        raise ValueError("Message too large.")
    if not line:
        return None
    return json.loads(line.decode("utf-8"))


def authenticate(username, password, register):
    if not isinstance(username, str) or not (3 <= len(username) <= 24):
        return False, "Username must be 3–24 characters."
    if not username.replace("_", "").isalnum():
        return False, "Username may contain letters, numbers and underscores only."
    if not isinstance(password, str) or not (10 <= len(password) <= 128):
        return False, "Password must be 10–128 characters."
    with db() as c:
        row = c.execute("SELECT salt, password_hash FROM users WHERE username=?", (username,)).fetchone()
        if register:
            if row:
                return False, "Username already exists."
            salt = secrets.token_bytes(16)
            c.execute("INSERT INTO users VALUES (?, ?, ?)", (username, salt, password_hash(password, salt)))
            return True, "Registered."
        if not row:
            return False, "Invalid username or password."
        return hmac.compare_digest(password_hash(password, row[0]), row[1]), "Logged in." if hmac.compare_digest(password_hash(password, row[0]), row[1]) else "Invalid username or password."


def broadcast(room, payload):
    dead = []
    with clients_lock:
        targets = [sock for sock, (_, user_room) in clients.items() if user_room == room]
    for sock in targets:
        try:
            send(sock, payload)
        except OSError:
            dead.append(sock)
    for sock in dead:
        with clients_lock:
            clients.pop(sock, None)


def client_thread(sock, address):
    username = None
    try:
        sock.settimeout(300)
        stream = sock.makefile("r", encoding="utf-8", newline="\n")
        request = recv_line(stream)
        if not isinstance(request, dict) or request.get("action") not in ("register", "login"):
            send(sock, {"type": "error", "message": "Expected register or login."})
            return
        ok, message = authenticate(request.get("username"), request.get("password"), request["action"] == "register")
        send(sock, {"type": "auth", "ok": ok, "message": message})
        if not ok:
            return
        username = request["username"]
        room = "lobby"
        with clients_lock:
            clients[sock] = (username, room)
        with db() as c:
            history = c.execute("SELECT username, body, created_at FROM messages WHERE room=? ORDER BY id DESC LIMIT 50", (room,)).fetchall()
        for user, body, created in reversed(history):
            send(sock, {"type": "message", "username": user, "body": body, "created_at": created, "room": room})
        broadcast(room, {"type": "system", "message": f"{username} joined {room}."})

        while True:
            request = recv_line(stream)
            if request is None:
                break
            if not isinstance(request, dict):
                continue
            action = request.get("action")
            if action == "join":
                new_room = request.get("room")
                if not isinstance(new_room, str) or not (1 <= len(new_room) <= 32) or not new_room.replace("_", "").isalnum():
                    send(sock, {"type": "error", "message": "Room names must be 1–32 alphanumeric/underscore characters."})
                    continue
                with clients_lock:
                    clients[sock] = (username, new_room)
                room = new_room
                send(sock, {"type": "system", "message": f"Joined room {room}."})
            elif action == "message":
                body = request.get("body")
                if not isinstance(body, str) or not body.strip() or len(body) > 2000:
                    send(sock, {"type": "error", "message": "Message must contain 1–2000 characters."})
                    continue
                created = datetime.now(timezone.utc).isoformat(timespec="seconds")
                with db() as c:
                    c.execute("INSERT INTO messages(room, username, body, created_at) VALUES (?, ?, ?, ?)",
                              (room, username, body.strip(), created))
                broadcast(room, {"type": "message", "username": username, "body": body.strip(),
                                 "created_at": created, "room": room})
            else:
                send(sock, {"type": "error", "message": "Unknown action."})
    except (OSError, ValueError, json.JSONDecodeError, UnicodeDecodeError, sqlite3.Error) as exc:
        print(f"[client {address}] connection error: {type(exc).__name__}")
    finally:
        with clients_lock:
            clients.pop(sock, None)
        try:
            sock.close()
        except OSError:
            pass
        if username:
            broadcast("lobby", {"type": "system", "message": f"{username} disconnected."})


def main():
    init_db()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(50)
        print(f"Chat server listening on {HOST}:{PORT}")
        while True:
            sock, address = server.accept()
            threading.Thread(target=client_thread, args=(sock, address), daemon=True).start()


if __name__ == "__main__":
    main()
