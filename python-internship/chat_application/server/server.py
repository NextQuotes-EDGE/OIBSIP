"""Threaded TCP chat server.

Educational LAN demo:
- Messages are newline-delimited JSON over TCP.
- Traffic is NOT encrypted. Use only on trusted local networks.
- For untrusted networks, TLS and stronger session controls are required.
"""
from __future__ import annotations

import argparse
import logging
import socket
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

from server.repository import ChatRepository
from shared.protocol import (
    MAX_HISTORY_LIMIT,
    MAX_LINE_BYTES,
    ProtocolError,
    decode_message,
    encode_message,
    replace_emojis,
    validate_message_body,
    validate_password,
    validate_room,
    validate_username,
)

LOG = logging.getLogger("chat_server")


@dataclass
class ClientSession:
    sock: socket.socket
    address: tuple[str, int]
    username: Optional[str] = None
    room: str = "lobby"
    authenticated: bool = False
    buffer: bytearray = field(default_factory=bytearray)
    last_message_times: list[float] = field(default_factory=list)


class ChatServer:
    def __init__(self, host: str = "127.0.0.1", port: int = 5050, db_path: str | None = None,
                 max_clients: int = 50) -> None:
        self.host = host
        self.port = port
        self.repository = ChatRepository(db_path) if db_path else ChatRepository()
        self.max_clients = max_clients
        self._server_sock: Optional[socket.socket] = None
        self._clients: dict[socket.socket, ClientSession] = {}
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host, self.port))
        sock.listen(20)
        sock.settimeout(1.0)
        self._server_sock = sock
        self.host, self.port = sock.getsockname()
        LOG.info("Chat server listening on %s:%s", self.host, self.port)

        try:
            while not self._stop_event.is_set():
                try:
                    client_sock, addr = sock.accept()
                except socket.timeout:
                    continue
                except OSError:
                    if self._stop_event.is_set():
                        break
                    raise
                if not self._register_client(client_sock, addr):
                    continue
                thread = threading.Thread(target=self._handle_client, args=(client_sock,), daemon=True)
                self._threads.append(thread)
                thread.start()
        finally:
            self.stop()

    def stop(self) -> None:
        self._stop_event.set()
        server_sock = self._server_sock
        self._server_sock = None
        if server_sock is not None:
            try:
                server_sock.close()
            except OSError:
                pass
        with self._lock:
            clients = list(self._clients.keys())
        for sock in clients:
            self._close_client(sock, notify=False)
        for thread in list(self._threads):
            thread.join(timeout=1.0)

    def _register_client(self, sock: socket.socket, addr: tuple[str, int]) -> bool:
        with self._lock:
            if len(self._clients) >= self.max_clients:
                try:
                    self._send(sock, {"type": "error", "message": "Server is at capacity. Try again later."})
                except OSError:
                    pass
                try:
                    sock.close()
                except OSError:
                    pass
                LOG.warning("Rejected connection from %s:%s (capacity)", addr[0], addr[1])
                return False
            self._clients[sock] = ClientSession(sock=sock, address=addr)
        sock.settimeout(300)
        LOG.info("Connection from %s:%s", addr[0], addr[1])
        return True

    def _send(self, sock: socket.socket, payload: dict) -> None:
        sock.sendall(encode_message(payload))

    def _send_to_session(self, session: ClientSession, payload: dict) -> None:
        try:
            self._send(session.sock, payload)
        except OSError:
            self._close_client(session.sock, notify=True)

    def _broadcast(self, room: str, payload: dict, exclude: Optional[socket.socket] = None) -> None:
        with self._lock:
            targets = [
                s for s, sess in self._clients.items()
                if sess.authenticated and sess.room == room and s is not exclude
            ]
        for sock in targets:
            try:
                self._send(sock, payload)
            except OSError:
                self._close_client(sock, notify=True)

    def _close_client(self, sock: socket.socket, notify: bool) -> None:
        with self._lock:
            session = self._clients.pop(sock, None)
        if session is None:
            return
        try:
            sock.close()
        except OSError:
            pass
        if notify and session.authenticated and session.username:
            LOG.info("Disconnected %s", session.username)
            self._broadcast(session.room, {
                "type": "system",
                "room": session.room,
                "message": f"{session.username} left the room.",
            })
            # Also notify lobby only if they weren't in lobby? no, left their room is enough.

    def _handle_client(self, sock: socket.socket) -> None:
        try:
            while not self._stop_event.is_set():
                msg = self._recv_message(sock)
                if msg is None:
                    break
                self._process_message(sock, msg)
        except (ConnectionError, OSError, ProtocolError) as exc:
            LOG.info("Client error: %s", exc)
            self._safe_send_error(sock, "Connection error or invalid message.")
        except Exception:
            LOG.exception("Unexpected server error while handling client")
            self._safe_send_error(sock, "Internal server error.")
        finally:
            self._close_client(sock, notify=True)

    def _safe_send_error(self, sock: socket.socket, message: str) -> None:
        try:
            self._send(sock, {"type": "error", "message": message})
        except OSError:
            pass

    def _recv_message(self, sock: socket.socket) -> Optional[dict]:
        with self._lock:
            session = self._clients.get(sock)
        if session is None:
            return None
        while b"\n" not in session.buffer:
            chunk = sock.recv(4096)
            if not chunk:
                return None
            session.buffer.extend(chunk)
            if len(session.buffer) > MAX_LINE_BYTES:
                raise ProtocolError("Incoming message is too large.")
        line, _, rest = session.buffer.partition(b"\n")
        session.buffer = bytearray(rest)
        if not line.strip():
            return {}
        return decode_message(line)

    def _process_message(self, sock: socket.socket, msg: dict) -> None:
        if not msg:
            return
        if not isinstance(msg, dict):
            self._safe_send_error(sock, "Invalid message format.")
            return
        msg_type = msg.get("type")
        with self._lock:
            session = self._clients.get(sock)
        if session is None:
            return

        if msg_type == "register":
            self._handle_register(session, msg)
        elif msg_type == "login":
            self._handle_login(session, msg)
        elif msg_type == "join_room":
            self._handle_join_room(session, msg)
        elif msg_type == "chat_message":
            self._handle_chat_message(session, msg)
        elif msg_type == "ping":
            self._send_to_session(session, {"type": "pong"})
        else:
            self._send_to_session(session, {"type": "error", "message": "Unknown message type."})

    def _handle_register(self, session: ClientSession, msg: dict) -> None:
        if session.authenticated:
            self._send_to_session(session, {"type": "error", "message": "Already authenticated."})
            return
        username = msg.get("username", "")
        password = msg.get("password", "")
        ucheck = validate_username(username)
        pcheck = validate_password(password)
        if not ucheck.ok:
            self._send_to_session(session, {"type": "register_result", "ok": False, "message": ucheck.error})
            return
        if not pcheck.ok:
            self._send_to_session(session, {"type": "register_result", "ok": False, "message": pcheck.error})
            return
        try:
            self.repository.create_user(username, password)
        except Exception as exc:
            # sqlite3.IntegrityError for duplicate username
            if "UNIQUE" in str(exc).upper():
                self._send_to_session(session, {"type": "register_result", "ok": False, "message": "Username already exists."})
            else:
                LOG.warning("Registration failed for user creation: %s", type(exc).__name__)
                self._send_to_session(session, {"type": "register_result", "ok": False, "message": "Registration failed."})
            return
        LOG.info("User registered: %s", username)
        self._send_to_session(session, {"type": "register_result", "ok": True, "message": "Registration successful. You can now log in."})

    def _handle_login(self, session: ClientSession, msg: dict) -> None:
        if session.authenticated:
            self._send_to_session(session, {"type": "error", "message": "Already authenticated."})
            return
        username = msg.get("username", "")
        password = msg.get("password", "")
        ucheck = validate_username(username)
        if not ucheck.ok or not isinstance(password, str):
            self._send_to_session(session, {"type": "login_result", "ok": False, "message": "Invalid credentials."})
            return
        # Prevent duplicate active login for same username.
        with self._lock:
            for other_sock, other in self._clients.items():
                if other_sock is not session.sock and other.authenticated and other.username == username:
                    self._send_to_session(session, {"type": "login_result", "ok": False, "message": "User is already logged in."})
                    return
        try:
            ok = self.repository.authenticate_user(username, password)
        except Exception:
            LOG.exception("Authentication error")
            self._send_to_session(session, {"type": "login_result", "ok": False, "message": "Authentication failed."})
            return
        if not ok:
            self._send_to_session(session, {"type": "login_result", "ok": False, "message": "Invalid username or password."})
            return

        with self._lock:
            session.authenticated = True
            session.username = username
            session.room = "lobby"
        LOG.info("User logged in: %s", username)
        self._send_to_session(session, {"type": "login_result", "ok": True, "message": "Login successful.", "room": "lobby"})
        self._send_history(session, "lobby")
        self._broadcast("lobby", {"type": "system", "room": "lobby", "message": f"{username} joined the room."}, exclude=session.sock)

    def _send_history(self, session: ClientSession, room: str) -> None:
        try:
            messages = self.repository.get_recent_messages(room, limit=MAX_HISTORY_LIMIT)
        except Exception:
            LOG.exception("Failed to load history")
            self._send_to_session(session, {"type": "error", "message": "Could not load message history."})
            return
        for m in messages:
            self._send_to_session(session, {
                "type": "chat_message",
                "room": m.room,
                "username": m.username,
                "body": m.body,
                "created_at": m.created_at,
                "history": True,
            })

    def _handle_join_room(self, session: ClientSession, msg: dict) -> None:
        if not session.authenticated or not session.username:
            self._send_to_session(session, {"type": "error", "message": "Authenticate before joining rooms."})
            return
        room = msg.get("room", "")
        check = validate_room(room)
        if not check.ok:
            self._send_to_session(session, {"type": "error", "message": check.error})
            return
        old_room = session.room
        if room == old_room:
            self._send_to_session(session, {"type": "system", "room": room, "message": f"You are already in {room}."})
            return
        with self._lock:
            session.room = room
        self._broadcast(old_room, {"type": "system", "room": old_room, "message": f"{session.username} left the room."}, exclude=session.sock)
        self._send_to_session(session, {"type": "room_joined", "room": room, "message": f"Joined room: {room}"})
        self._send_history(session, room)
        self._broadcast(room, {"type": "system", "room": room, "message": f"{session.username} joined the room."}, exclude=session.sock)

    def _handle_chat_message(self, session: ClientSession, msg: dict) -> None:
        if not session.authenticated or not session.username:
            self._send_to_session(session, {"type": "error", "message": "Authenticate before sending messages."})
            return
        body = msg.get("body", "")
        check = validate_message_body(body)
        if not check.ok:
            self._send_to_session(session, {"type": "error", "message": check.error})
            return

        # Rate limit: max 8 messages per 5 seconds.
        now = time.monotonic()
        session.last_message_times = [t for t in session.last_message_times if now - t < 5.0]
        if len(session.last_message_times) >= 8:
            self._send_to_session(session, {"type": "error", "message": "You are sending messages too quickly. Please slow down."})
            return
        session.last_message_times.append(now)

        room = session.room
        body = replace_emojis(body.strip())
        try:
            saved = self.repository.save_message(room, session.username, body)
        except Exception:
            LOG.exception("Failed to persist message")
            self._send_to_session(session, {"type": "error", "message": "Message could not be saved."})
            return

        payload = {
            "type": "chat_message",
            "room": saved.room,
            "username": saved.username,
            "body": saved.body,
            "created_at": saved.created_at,
            "history": False,
        }
        # Send to sender too for confirmation.
        self._send_to_session(session, payload)
        self._broadcast(room, payload, exclude=session.sock)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the educational LAN chat server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5050, help="Port to bind (default: 5050)")
    parser.add_argument("--db-path", default=None, help="Optional SQLite database path")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server = ChatServer(host=args.host, port=args.port, db_path=args.db_path)
    print(f"Chat server starting on {args.host}:{args.port}")
    print("WARNING: This educational server uses plaintext TCP. Use only on a trusted local network.")
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nServer shutting down...")
        server.stop()


if __name__ == "__main__":
    main()
