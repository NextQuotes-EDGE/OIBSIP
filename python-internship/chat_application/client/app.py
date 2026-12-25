"""Tkinter chat client.

Connects to the educational TCP chat server. Traffic is plaintext and intended
only for trusted local networks.
"""
from __future__ import annotations

import json
import queue
import socket
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from shared.protocol import MAX_LINE_BYTES, decode_message, encode_message, replace_emojis, validate_room
from shared_ui.theme import apply_theme, create_scrollbar


class ChatClientApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("LAN Chat Application (Educational)")
        self.geometry("1120x860")
        self.minsize(820, 720)
        self.theme_colors = apply_theme(self, "indigo")

        self.host_var = tk.StringVar(value="127.0.0.1")
        self.port_var = tk.StringVar(value="5050")
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.room_var = tk.StringVar(value="lobby")
        self.message_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Disconnected.")
        self.room_header_var = tk.StringVar(value="# lobby")
        self.current_room = "lobby"
        self._empty_state = True

        self._socket: socket.socket | None = None
        self._reader_thread: threading.Thread | None = None
        self._events: queue.Queue[dict] = queue.Queue()
        self._stop = threading.Event()

        self._build_ui()
        self.after(100, self._drain_events)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=22)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=0, minsize=250)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)

        heading = ttk.Frame(root)
        heading.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 20))
        heading.columnconfigure(0, weight=1)
        ttk.Label(heading, text="Conversations", style="Title.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            heading,
            text="Private rooms on your trusted local network",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.connection_dot = ttk.Label(
            heading, text="●", foreground=self.theme_colors["offline"],
            font=("TkDefaultFont", 12),
        )
        self.connection_dot.grid(row=0, column=1, sticky="e", padx=(12, 6))
        self.connection_label = ttk.Label(
            heading, text="Offline", style="Muted.TLabel",
        )
        self.connection_label.grid(row=0, column=2, sticky="e")

        # Connection, account, and room navigation stay grouped in the sidebar.
        sidebar = ttk.LabelFrame(root, text="  Account & rooms  ", padding=16)
        sidebar.grid(row=1, column=0, sticky="nsew", padx=(0, 18))
        sidebar.columnconfigure(0, weight=1)
        sidebar.columnconfigure(1, weight=1)

        ttk.Label(sidebar, text="SERVER", style="CardMuted.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        ttk.Label(sidebar, text="Host", style="CardMuted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(2, 4)
        )
        ttk.Entry(sidebar, textvariable=self.host_var).grid(row=2, column=0, sticky="ew", padx=(0, 5))
        ttk.Label(sidebar, text="Port", style="CardMuted.TLabel").grid(
            row=1, column=1, sticky="w", pady=(2, 4), padx=(5, 0)
        )
        ttk.Entry(sidebar, textvariable=self.port_var).grid(row=2, column=1, sticky="ew", padx=(5, 0))
        ttk.Button(
            sidebar, text="Connect to server", style="Accent.TButton", command=self.connect
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 5))
        ttk.Button(sidebar, text="Disconnect", command=self.disconnect).grid(
            row=4, column=0, columnspan=2, sticky="ew"
        )

        ttk.Separator(sidebar).grid(row=5, column=0, columnspan=2, sticky="ew", pady=12)
        ttk.Label(sidebar, text="YOUR ACCOUNT", style="CardMuted.TLabel").grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        ttk.Label(sidebar, text="Username", style="CardMuted.TLabel").grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(2, 4)
        )
        ttk.Entry(sidebar, textvariable=self.username_var).grid(
            row=8, column=0, columnspan=2, sticky="ew"
        )
        ttk.Label(sidebar, text="Password", style="CardMuted.TLabel").grid(
            row=9, column=0, columnspan=2, sticky="w", pady=(8, 4)
        )
        ttk.Entry(sidebar, textvariable=self.password_var, show="*").grid(
            row=10, column=0, columnspan=2, sticky="ew"
        )
        account_actions = ttk.Frame(sidebar, style="Card.TFrame")
        account_actions.grid(row=11, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        account_actions.columnconfigure(0, weight=1)
        account_actions.columnconfigure(1, weight=1)
        ttk.Button(account_actions, text="Register", command=self.register).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(account_actions, text="Log in", style="Secondary.TButton", command=self.login).grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

        ttk.Separator(sidebar).grid(row=12, column=0, columnspan=2, sticky="ew", pady=12)
        ttk.Label(sidebar, text="ROOM NAVIGATION", style="CardMuted.TLabel").grid(
            row=13, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        ttk.Label(sidebar, text="Room name", style="CardMuted.TLabel").grid(
            row=14, column=0, columnspan=2, sticky="w", pady=(2, 4)
        )
        ttk.Entry(sidebar, textvariable=self.room_var).grid(
            row=15, column=0, sticky="ew", padx=(0, 5)
        )
        ttk.Button(sidebar, text="Join room", command=self.join_room).grid(
            row=15, column=1, sticky="ew", padx=(5, 0)
        )
        ttk.Label(
            sidebar,
            text="Messages travel as plaintext over TCP. Use only on a trusted LAN.",
            wraplength=220, style="CardMuted.TLabel",
        ).grid(row=16, column=0, columnspan=2, sticky="w", pady=(18, 0))

        # Conversation view and composer expand with the window.
        chat = ttk.Frame(root, style="Card.TFrame", padding=18)
        chat.grid(row=1, column=1, sticky="nsew")
        chat.columnconfigure(0, weight=1)
        chat.rowconfigure(1, weight=1)

        conversation_header = ttk.Frame(chat, style="Card.TFrame")
        conversation_header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        conversation_header.columnconfigure(0, weight=1)
        ttk.Label(
            conversation_header, textvariable=self.room_header_var,
            style="Card.TLabel", font=("TkDefaultFont", 15, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            conversation_header, text="Room conversation",
            style="CardMuted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

        self.chat_text = tk.Text(
            chat, wrap="word", state="normal", height=20,
            bg=self.theme_colors["card"], fg=self.theme_colors["text"],
            insertbackground=self.theme_colors["text"],
            selectbackground=self.theme_colors["accent"],
            highlightthickness=1, highlightbackground=self.theme_colors["border"],
            highlightcolor=self.theme_colors["accent"], relief="flat",
            borderwidth=0, padx=14, pady=14, font=("TkDefaultFont", 11),
            spacing1=5, spacing3=8,
        )
        self.chat_text.grid(row=1, column=0, sticky="nsew")
        scroll = create_scrollbar(chat, self.theme_colors, "vertical", self.chat_text.yview)
        scroll.grid(row=1, column=1, sticky="ns")
        self.chat_text.configure(yscrollcommand=scroll.set)
        self.chat_text.tag_configure(
            "system", foreground=self.theme_colors["muted"],
            font=("TkDefaultFont", 10, "italic"),
        )
        self.chat_text.tag_configure(
            "error", foreground=self.theme_colors["danger"],
            font=("TkDefaultFont", 10, "bold"),
        )
        self.chat_text.tag_configure(
            "empty", foreground=self.theme_colors["muted"],
            justify="center", spacing1=16, spacing3=8,
        )
        self.chat_text.tag_configure(
            "self_meta", foreground=self.theme_colors["own_message_meta"], justify="right",
            font=("TkDefaultFont", 9, "bold"), rmargin=12, lmargin1=100,
        )
        self.chat_text.tag_configure(
            "other_meta", foreground=self.theme_colors["muted"],
            font=("TkDefaultFont", 9, "bold"), lmargin1=12,
        )
        self.chat_text.tag_configure(
            "self_bubble", foreground=self.theme_colors["white"],
            background=self.theme_colors["own_message"],
            justify="right", lmargin1=100, lmargin2=100, rmargin=12,
            spacing1=4, spacing3=8,
        )
        self.chat_text.tag_configure(
            "other_bubble", foreground=self.theme_colors["text"],
            background=self.theme_colors["other_message"],
            justify="left", lmargin1=12, lmargin2=12, rmargin=100,
            spacing1=4, spacing3=8,
        )
        self.chat_text.insert(
            "end",
            "Welcome to your conversation\nConnect to a server and log in, or register a new account.",
            "empty",
        )
        self.chat_text.configure(state="disabled")

        bottom = ttk.Frame(chat, style="Card.TFrame")
        bottom.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        bottom.columnconfigure(0, weight=1)
        self.msg_entry = ttk.Entry(bottom, textvariable=self.message_var)
        self.msg_entry.grid(row=0, column=0, sticky="ew", ipady=4)
        self.msg_entry.bind("<Return>", lambda _e: self.send_message())
        ttk.Button(
            bottom, text="Send message", style="Accent.TButton", command=self.send_message
        ).grid(row=0, column=1, padx=(10, 0))

        emoji_row = ttk.Frame(chat, style="Card.TFrame")
        emoji_row.grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(emoji_row, text="Quick emoji", style="CardMuted.TLabel").pack(side="left", padx=(0, 8))
        for code in [":smile:", ":heart:", ":thumbsup:", ":laugh:", ":sad:", ":fire:"]:
            ttk.Button(
                emoji_row, text=replace_emojis(code), width=3,
                command=lambda c=code: self._insert_emoji(c),
            ).pack(side="left", padx=2)

        ttk.Label(root, textvariable=self.status_var, style="Muted.TLabel").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(12, 0)
        )

    def _insert_emoji(self, code: str) -> None:
        self.message_var.set(self.message_var.get() + code)
        self.msg_entry.icursor(tk.END)
        self.msg_entry.focus_set()

    def _append(self, text: str, tag: str | None = None) -> None:
        self.chat_text.configure(state="normal")
        self._clear_empty_state()
        if tag:
            self.chat_text.insert("end", text + "\n", tag)
        else:
            self.chat_text.insert("end", text + "\n")
        self.chat_text.see("end")
        self.chat_text.configure(state="disabled")

    def _clear_empty_state(self) -> None:
        if self._empty_state:
            self.chat_text.delete("1.0", "end")
            self._empty_state = False

    def _append_chat_message(
        self, username: str, body: str, timestamp: str, mine: bool, history: bool
    ) -> None:
        self.chat_text.configure(state="normal")
        self._clear_empty_state()
        meta_tag = "self_meta" if mine else "other_meta"
        bubble_tag = "self_bubble" if mine else "other_bubble"
        sender = "You" if mine else username
        time_label = timestamp[:16].replace("T", " ")
        history_label = "  ·  history" if history else ""
        self.chat_text.insert("end", f"{sender}  ·  {time_label}{history_label}\n", meta_tag)
        self.chat_text.insert("end", f"  {body}  \n", bubble_tag)
        self.chat_text.insert("end", "\n")
        self.chat_text.see("end")
        self.chat_text.configure(state="disabled")

    def _set_status(self, text: str) -> None:
        self.status_var.set(text)
        connected = self._socket is not None
        self.connection_dot.configure(
            foreground=self.theme_colors["online"] if connected else self.theme_colors["offline"]
        )
        self.connection_label.configure(text="Online" if connected else "Offline")

    def connect(self) -> None:
        if self._socket is not None:
            messagebox.showinfo("Connected", "Already connected.", parent=self)
            return
        host = self.host_var.get().strip() or "127.0.0.1"
        try:
            port = int(self.port_var.get().strip())
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid port", "Port must be a number between 1 and 65535.", parent=self)
            return
        try:
            sock = socket.create_connection((host, port), timeout=5)
            sock.settimeout(1.0)
        except OSError as exc:
            messagebox.showerror("Connection failed", f"Could not connect: {exc}", parent=self)
            return
        self._socket = sock
        self._stop.clear()
        self._reader_thread = threading.Thread(target=self._reader_loop, args=(sock,), daemon=True)
        self._reader_thread.start()
        self._append(f"* Connected to {host}:{port}", "system")
        self._set_status(f"Connected to {host}:{port}. Please register or log in.")

    def _send(self, payload: dict) -> None:
        if self._socket is None:
            messagebox.showerror("Not connected", "Connect to the server first.", parent=self)
            return
        try:
            self._socket.sendall(encode_message(payload))
        except (OSError, ValueError) as exc:
            self._events.put({"type": "_local_error", "message": f"Send failed: {exc}"})
            self.disconnect()

    def register(self) -> None:
        self._send({"type": "register", "username": self.username_var.get().strip(), "password": self.password_var.get()})

    def login(self) -> None:
        self._send({"type": "login", "username": self.username_var.get().strip(), "password": self.password_var.get()})

    def join_room(self) -> None:
        room = self.room_var.get().strip()
        check = validate_room(room)
        if not check.ok:
            messagebox.showerror("Invalid room", check.error, parent=self)
            return
        self._send({"type": "join_room", "room": room})

    def send_message(self) -> None:
        body = self.message_var.get()
        if not body.strip():
            return
        self._send({"type": "chat_message", "body": body})
        self.message_var.set("")

    def disconnect(self) -> None:
        self._stop.set()
        sock = self._socket
        self._socket = None
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
        self._set_status("Disconnected.")

    def _reader_loop(self, sock: socket.socket) -> None:
        buffer = bytearray()
        try:
            while not self._stop.is_set():
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if not chunk:
                    break
                buffer.extend(chunk)
                if len(buffer) > MAX_LINE_BYTES * 4:
                    self._events.put({"type": "_local_error", "message": "Server sent oversized data. Disconnecting."})
                    break
                while b"\n" in buffer:
                    line, _, rest = buffer.partition(b"\n")
                    buffer = bytearray(rest)
                    if not line.strip():
                        continue
                    try:
                        payload = decode_message(line)
                    except Exception as exc:
                        self._events.put({"type": "_local_error", "message": f"Invalid data from server: {exc}"})
                        continue
                    self._events.put(payload)
        finally:
            self._events.put({"type": "_disconnected"})

    def _drain_events(self) -> None:
        try:
            while True:
                event = self._events.get_nowait()
                self._handle_event(event)
        except queue.Empty:
            pass
        self.after(100, self._drain_events)

    def _handle_event(self, event: dict) -> None:
        kind = event.get("type")
        if kind == "register_result":
            ok = event.get("ok")
            msg = event.get("message", "")
            self._append(("✓ " if ok else "✗ ") + msg, "system" if ok else "error")
            if ok:
                self._set_status("Registered. Now log in.")
        elif kind == "login_result":
            ok = event.get("ok")
            msg = event.get("message", "")
            self._append(("✓ " if ok else "✗ ") + msg, "system" if ok else "error")
            if ok:
                self.current_room = str(event.get("room", "lobby"))
                self.room_var.set(self.current_room)
                self.room_header_var.set(f"# {self.current_room}")
                self._set_status(f"Logged in as {self.username_var.get().strip()} in room '{self.current_room}'.")
        elif kind == "room_joined":
            self.current_room = str(event.get("room", self.current_room))
            self.room_var.set(self.current_room)
            self.room_header_var.set(f"# {self.current_room}")
            self._append(f"* {event.get('message', 'Joined room.')}", "system")
            self._set_status(f"Room: {self.current_room}")
        elif kind == "chat_message":
            room = event.get("room", "")
            user = event.get("username", "?")
            body = event.get("body", "")
            ts = event.get("created_at", "")
            mine = user == self.username_var.get().strip()
            self._append_chat_message(user, body, ts, mine, bool(event.get("history")))
            if not event.get("history") and not mine and not self.focus_displayof():
                self._notify_new_message(user, room)
        elif kind == "system":
            self._append(f"* {event.get('message', '')}", "system")
        elif kind == "error":
            self._append(f"! {event.get('message', 'Error')}", "error")
        elif kind == "_local_error":
            self._append(f"! {event.get('message', 'Local error')}", "error")
        elif kind == "_disconnected":
            was = self._socket is not None
            self._socket = None
            if was or not self._stop.is_set():
                self._append("* Disconnected from server.", "system")
                self._set_status("Disconnected.")

    def _notify_new_message(self, user: str, room: str) -> None:
        # In-app notification (portable). OS desktop notifications vary by platform.
        self._set_status(f"New message from {user} in {room}")
        try:
            self.bell()
        except tk.TclError:
            pass
        # Also show a small transient in-app toast label.
        toast = tk.Toplevel(self)
        toast.title("New message")
        toast.geometry("280x80+{}+{}".format(self.winfo_rootx() + 40, self.winfo_rooty() + 40))
        ttk.Label(toast, text=f"New message from {user}\nRoom: {room}", padding=12).pack(fill="both", expand=True)
        toast.after(2500, toast.destroy)

    def on_close(self) -> None:
        self.disconnect()
        self.destroy()


def run() -> None:
    app = ChatClientApp()
    app.mainloop()
