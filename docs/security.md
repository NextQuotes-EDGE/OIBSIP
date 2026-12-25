# Security Notes

This document summarizes the security controls implemented in the three applications and the limitations that remain. These are educational desktop/LAN applications, not production-certified systems.

## Password Generator

### Controls
- **Cryptographic randomness:** password generation uses Python `secrets` (`secrets.choice`, `secrets.randbelow`). The `random` module is not used.
- **Input validation:** length must be integer 8–256; at least two categories selected; ambiguous exclusion cannot empty a selected pool.
- **Category guarantee:** at least one character from every selected category is included, then the result is securely shuffled.
- **No persistence:** generated passwords are not written to disk, database, logs, or network services.
- **Session-only history:** last 5 passwords are kept in memory only and cleared on window close.
- **Clipboard:** copy uses Tk clipboard; errors are handled. The app attempts to clear clipboard on close (best effort; OS clipboard managers may retain copies).

### Limitations
- Clipboard data can be read by other processes in the same user session.
- Strength meter is a heuristic only (length/diversity), not a formal entropy guarantee or attacker-model assessment.
- No secrets manager integration / auto-expiry.

## BMI Tracker

### Controls
- **Local-only data:** records stored in local SQLite (`bmi_tracker/data/bmi_records.db` within the BMI task folder); no network transmission.
- **Parameterized SQL:** all queries use placeholders.
- **Validation:** name/weight/height validated for type, range, and realism before calculation/save.
- **DB constraints:** `CHECK` constraints enforce positive/realistic measurements and valid categories; primary key; index on `(user_name, recorded_at)`.
- **Error handling:** DB/UI errors are caught and shown to the user; invalid inputs are not saved.

### Limitations
- SQLite file is not encrypted at rest; OS account/file permissions protect it.
- "Users" are name-based records only (no authentication). Anyone with local access can view records.
- BMI is a screening metric, not a medical diagnosis.

## Chat Application

### Controls
- **Password hashing:** PBKDF2-HMAC-SHA256 with random 16-byte per-user salt (200,000 iterations). Plaintext passwords are never stored.
- **Constant-time verification:** `hmac.compare_digest` is used for password hash comparison.
- **No password logging:** server/client do not log passwords.
- **Authentication gate:** chat actions require an authenticated session.
- **Input validation:** usernames, passwords, room names, and message bodies are validated (length/charset/content).
- **Safe parsing:** JSON messages are parsed with size limits (`MAX_LINE_BYTES`) and type checks; malformed packets are rejected.
- **SQL safety:** parameterized queries for all user/message operations.
- **Resource controls:** max clients limit, socket timeouts, per-client message rate limiting, max message length.
- **Resilience:** per-client exceptions are handled; server continues serving other clients.
- **Cleanup:** sockets closed on disconnect; server shutdown closes client sockets.

### Limitations / Warnings
- **No transport encryption.** The protocol is plaintext JSON over TCP. An attacker on the network can read/modify traffic.
- **Not end-to-end encrypted. Not production-grade security.**
- **Suitable only for a trusted local network.** Do not expose directly to the public internet.
- **TLS is required before untrusted-network deployment**, plus stronger session management, CSRF-equivalent request protections where applicable, account lockout, audit logging, secret management, deployment hardening, and monitoring.
- Messages are stored in local server-side SQLite; protect the server host.
- No account recovery, MFA, or fine-grained authorization model (educational scope).
- Desktop in-app notifications are best-effort; no OS-native notification integration.
