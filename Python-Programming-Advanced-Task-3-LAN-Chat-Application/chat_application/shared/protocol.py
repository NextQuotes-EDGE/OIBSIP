"""Shared protocol helpers and validation for the chat application.

The transport is newline-delimited JSON over TCP. This is an educational
local-network protocol: it does NOT provide encryption or mutual authentication.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

MAX_LINE_BYTES = 8192
MAX_USERNAME_LENGTH = 24
MIN_USERNAME_LENGTH = 3
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_ROOM_LENGTH = 32
MAX_MESSAGE_LENGTH = 1000
MAX_HISTORY_LIMIT = 50

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,24}$")
ROOM_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")

EMOJI_MAP = {
    ":smile:": "😄",
    ":heart:": "❤️",
    ":thumbsup:": "👍",
    ":laugh:": "😂",
    ":sad:": "😢",
    ":fire:": "🔥",
}


class ProtocolError(ValueError):
    """Raised when a message is malformed or invalid."""


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    error: str = ""


def encode_message(payload: dict[str, Any]) -> bytes:
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    encoded = data.encode("utf-8")
    if len(encoded) > MAX_LINE_BYTES:
        raise ProtocolError("Message is too large.")
    return encoded


def decode_message(line: bytes) -> dict[str, Any]:
    if len(line) > MAX_LINE_BYTES:
        raise ProtocolError("Incoming message is too large.")
    try:
        text = line.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ProtocolError("Message is not valid UTF-8.") from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProtocolError("Message is not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise ProtocolError("Message must be a JSON object.")
    return payload


def validate_username(username: str) -> ValidationResult:
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        return ValidationResult(False, "Username must be 3-24 chars: letters, numbers, underscore.")
    return ValidationResult(True)


def validate_password(password: str) -> ValidationResult:
    if not isinstance(password, str):
        return ValidationResult(False, "Password is required.")
    if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        return ValidationResult(
            False,
            f"Password must be {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} characters.",
        )
    if password.strip() != password:
        return ValidationResult(False, "Password must not start or end with spaces.")
    return ValidationResult(True)


def validate_room(room: str) -> ValidationResult:
    if not isinstance(room, str) or not ROOM_RE.fullmatch(room):
        return ValidationResult(False, "Room name must be 1-32 chars: letters, numbers, _ or -.")
    return ValidationResult(True)


def validate_message_body(body: str) -> ValidationResult:
    if not isinstance(body, str):
        return ValidationResult(False, "Message must be text.")
    cleaned = body.strip()
    if not cleaned:
        return ValidationResult(False, "Message cannot be empty.")
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        return ValidationResult(False, f"Message must be {MAX_MESSAGE_LENGTH} characters or fewer.")
    if any(ord(ch) < 32 and ch not in "\t" for ch in cleaned):
        return ValidationResult(False, "Message contains unsupported control characters.")
    return ValidationResult(True)


def replace_emojis(text: str) -> str:
    result = text
    for code, emoji in EMOJI_MAP.items():
        result = result.replace(code, emoji)
    return result
