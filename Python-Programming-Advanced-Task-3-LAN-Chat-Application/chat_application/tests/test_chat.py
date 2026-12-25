import os
import socket
import sys
import tempfile
import threading
import time
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from server.auth import hash_password, verify_password
from server.repository import ChatRepository
from server.server import ChatServer
from shared.protocol import decode_message, encode_message, replace_emojis, validate_room


def recv_payload(sock: socket.socket, timeout: float = 2.0) -> dict:
    sock.settimeout(timeout)
    buf = bytearray()
    while b"\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise RuntimeError("socket closed")
        buf.extend(chunk)
    line, _, _ = buf.partition(b"\n")
    return decode_message(line)


def send_payload(sock: socket.socket, payload: dict) -> None:
    sock.sendall(encode_message(payload))


class ChatUnitTests(unittest.TestCase):
    def test_password_hash_and_verify(self):
        ph = hash_password("StrongPass123")
        self.assertTrue(verify_password("StrongPass123", ph.salt, ph.password_hash, ph.iterations))
        self.assertFalse(verify_password("wrongpass", ph.salt, ph.password_hash, ph.iterations))

    def test_repository_register_duplicate_and_auth(self):
        with tempfile.TemporaryDirectory() as td:
            repo = ChatRepository(os.path.join(td, "chat.db"))
            repo.create_user("alice", "password123")
            with self.assertRaises(Exception):
                repo.create_user("alice", "password123")
            self.assertTrue(repo.authenticate_user("alice", "password123"))
            self.assertFalse(repo.authenticate_user("alice", "badpass"))
            self.assertFalse(repo.authenticate_user("missing", "password123"))

    def test_message_persistence_and_room_filter(self):
        with tempfile.TemporaryDirectory() as td:
            repo = ChatRepository(os.path.join(td, "chat.db"))
            repo.create_user("alice", "password123")
            repo.save_message("lobby", "alice", "hello lobby")
            repo.save_message("dev", "alice", "hello dev")
            lobby = repo.get_recent_messages("lobby")
            dev = repo.get_recent_messages("dev")
            self.assertEqual([m.body for m in lobby], ["hello lobby"])
            self.assertEqual([m.body for m in dev], ["hello dev"])

    def test_validation_and_emoji(self):
        self.assertTrue(validate_room("room_1").ok)
        self.assertFalse(validate_room("bad room!").ok)
        self.assertEqual(replace_emojis("hi :smile: :heart:"), "hi 😄 ❤️")


class ChatServerIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.td.name, "chat.db")
        self.server = ChatServer(host="127.0.0.1", port=0, db_path=self.db_path)
        self.thread = threading.Thread(target=self.server.start, daemon=True)
        self.thread.start()
        # wait for bind
        for _ in range(50):
            if self.server.port != 0:
                break
            time.sleep(0.02)
        self.addr = (self.server.host, self.server.port)

    def tearDown(self):
        self.server.stop()
        self.thread.join(timeout=2)
        self.td.cleanup()

    def _connect(self):
        sock = socket.create_connection(self.addr, timeout=2)
        sock.settimeout(2)
        return sock

    def _register_and_login(self, username, password, room=None):
        sock = self._connect()
        send_payload(sock, {"type": "register", "username": username, "password": password})
        reg = recv_payload(sock)
        self.assertTrue(reg.get("ok"))
        send_payload(sock, {"type": "login", "username": username, "password": password})
        login = recv_payload(sock)
        self.assertTrue(login.get("ok"))
        # may receive history/system; drain non-blocking
        if room and room != "lobby":
            send_payload(sock, {"type": "join_room", "room": room})
            # read until room_joined
            for _ in range(10):
                msg = recv_payload(sock)
                if msg.get("type") == "room_joined":
                    break
        return sock

    def _drain(self, sock, seconds=0.2):
        msgs = []
        end = time.time() + seconds
        while time.time() < end:
            try:
                msgs.append(recv_payload(sock, timeout=0.1))
            except Exception:
                break
        return msgs

    def test_register_login_and_invalid_login(self):
        sock = self._connect()
        send_payload(sock, {"type": "register", "username": "alice", "password": "password123"})
        self.assertTrue(recv_payload(sock)["ok"])
        send_payload(sock, {"type": "login", "username": "alice", "password": "wrongpass"})
        bad = recv_payload(sock)
        self.assertFalse(bad["ok"])
        sock.close()

        sock2 = self._connect()
        send_payload(sock2, {"type": "login", "username": "alice", "password": "password123"})
        ok = recv_payload(sock2)
        self.assertTrue(ok["ok"])
        sock2.close()

    def test_duplicate_username_rejected(self):
        sock = self._connect()
        send_payload(sock, {"type": "register", "username": "bob", "password": "password123"})
        self.assertTrue(recv_payload(sock)["ok"])
        send_payload(sock, {"type": "register", "username": "bob", "password": "password123"})
        dup = recv_payload(sock)
        self.assertFalse(dup["ok"])
        sock.close()

    def test_multiple_clients_and_room_message_exchange(self):
        a = self._register_and_login("alice", "password123", room="room1")
        b = self._register_and_login("bobxx", "password123", room="room1")
        self._drain(a)
        self._drain(b)
        send_payload(a, {"type": "chat_message", "body": "hello :smile:"})
        # sender receives confirmation
        got_a = None
        got_b = None
        for _ in range(10):
            msg = recv_payload(a)
            if msg.get("type") == "chat_message":
                got_a = msg
                break
        for _ in range(10):
            msg = recv_payload(b)
            if msg.get("type") == "chat_message":
                got_b = msg
                break
        self.assertIsNotNone(got_a)
        self.assertIsNotNone(got_b)
        self.assertIn("😄", got_a["body"])
        self.assertEqual(got_b["body"], got_a["body"])
        a.close()
        b.close()

    def test_invalid_message_and_unauthenticated_send(self):
        sock = self._connect()
        send_payload(sock, {"type": "chat_message", "body": "hi"})
        err = recv_payload(sock)
        self.assertEqual(err["type"], "error")
        sock.close()

    def test_disconnect_does_not_crash_server(self):
        a = self._register_and_login("alice2", "password123")
        b = self._register_and_login("bob222", "password123")
        a.close()  # abrupt disconnect
        time.sleep(0.1)
        # server should still serve b
        send_payload(b, {"type": "chat_message", "body": "still alive"})
        seen = False
        for _ in range(10):
            msg = recv_payload(b)
            if msg.get("type") == "chat_message" and msg.get("body") == "still alive":
                seen = True
                break
        self.assertTrue(seen)
        b.close()

    def test_message_persisted_and_history_returned(self):
        a = self._register_and_login("hist1", "password123", room="histroom")
        self._drain(a)
        send_payload(a, {"type": "chat_message", "body": "persist me"})
        for _ in range(10):
            msg = recv_payload(a)
            if msg.get("type") == "chat_message" and msg.get("body") == "persist me":
                break
        a.close()
        time.sleep(0.1)
        b = self._connect()
        send_payload(b, {"type": "register", "username": "hist2", "password": "password123"})
        self.assertTrue(recv_payload(b).get("ok"))
        send_payload(b, {"type": "login", "username": "hist2", "password": "password123"})
        self.assertTrue(recv_payload(b).get("ok"))
        send_payload(b, {"type": "join_room", "room": "histroom"})
        found = False
        for _ in range(15):
            msg = recv_payload(b)
            if msg.get("type") == "chat_message" and msg.get("body") == "persist me":
                found = True
                self.assertTrue(msg.get("history"))
                break
        self.assertTrue(found)
        b.close()


if __name__ == "__main__":
    unittest.main()
