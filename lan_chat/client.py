"""Tkinter TCP chat client. Requires the educational server.py."""
import json
import socket
import threading
import tkinter as tk
from tkinter import messagebox, ttk


class ChatClient(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LAN Chat")
        self.geometry("650x520")
        self.sock = None
        self.stream = None
        self.room = "lobby"
        self._build()

    def _build(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        self.host = tk.StringVar(value="127.0.0.1")
        self.port = tk.StringVar(value="5050")
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.mode = tk.StringVar(value="login")
        for label, var, width in (("Server", self.host, 16), ("Port", self.port, 6),
                                  ("Username", self.username, 14), ("Password", self.password, 14)):
            ttk.Label(top, text=label).pack(side="left", padx=(3, 2))
            ttk.Entry(top, textvariable=var, width=width, show="*" if label == "Password" else "").pack(side="left")
        ttk.Combobox(top, textvariable=self.mode, values=("login", "register"), width=8, state="readonly").pack(side="left", padx=5)
        ttk.Button(top, text="Connect", command=self.connect).pack(side="left")
        self.output = tk.Text(self, state="disabled", wrap="word")
        self.output.pack(fill="both", expand=True, padx=10, pady=8)
        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill="x")
        self.room_var = tk.StringVar(value="lobby")
        ttk.Label(bottom, text="Room").pack(side="left")
        ttk.Entry(bottom, textvariable=self.room_var, width=12).pack(side="left", padx=5)
        ttk.Button(bottom, text="Join", command=self.join_room).pack(side="left")
        self.message = tk.StringVar()
        entry = ttk.Entry(bottom, textvariable=self.message)
        entry.pack(side="left", fill="x", expand=True, padx=5)
        entry.bind("<Return>", lambda _event: self.send_message())
        ttk.Button(bottom, text="Send", command=self.send_message).pack(side="left")

    def write(self, line):
        self.output.configure(state="normal")
        self.output.insert(tk.END, line + "\n")
        self.output.see(tk.END)
        self.output.configure(state="disabled")

    def send_payload(self, payload):
        if not self.sock:
            messagebox.showerror("Not connected", "Connect to the chat server first.")
            return False
        try:
            self.sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
            return True
        except OSError:
            messagebox.showerror("Connection error", "Could not send data. Reconnect to the server.")
            return False

    def connect(self):
        if self.sock:
            messagebox.showinfo("Connected", "This client is already connected.")
            return
        try:
            port = int(self.port.get())
            if not 1 <= port <= 65535:
                raise ValueError
            sock = socket.create_connection((self.host.get().strip(), port), timeout=5)
            sock.settimeout(None)
            stream = sock.makefile("r", encoding="utf-8")
            request = {"action": self.mode.get(), "username": self.username.get().strip(),
                       "password": self.password.get()}
            sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
            response = json.loads(stream.readline())
            if not response.get("ok"):
                sock.close()
                messagebox.showerror("Authentication failed", response.get("message", "Unable to authenticate."))
                return
            self.sock, self.stream = sock, stream
            self.write(response.get("message", "Connected."))
            threading.Thread(target=self.reader, daemon=True).start()
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            messagebox.showerror("Connection failed", f"Could not connect: {exc}")

    def reader(self):
        try:
            for line in self.stream:
                if not line:
                    break
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if data.get("type") == "message":
                    text = f"[{data.get('created_at', '')}] {data.get('username', '?')}: {data.get('body', '')}"
                elif data.get("type") == "system":
                    text = f"* {data.get('message', '')}"
                else:
                    text = f"! {data.get('message', '')}"
                self.after(0, self.write, text)
        except OSError:
            pass
        self.after(0, self.write, "* Disconnected from server.")
        self.sock = None

    def join_room(self):
        room = self.room_var.get().strip()
        if not room or len(room) > 32 or not room.replace("_", "").isalnum():
            messagebox.showerror("Invalid room", "Use 1–32 letters, numbers or underscores.")
            return
        if self.send_payload({"action": "join", "room": room}):
            self.room = room

    def send_message(self):
        body = self.message.get()
        if self.send_payload({"action": "message", "body": body}):
            self.message.set("")

    def on_close(self):
        if self.sock:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.sock.close()
        self.destroy()


if __name__ == "__main__":
    app = ChatClient()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
