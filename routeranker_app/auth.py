"""Login and roles for the RouteRanker dashboard. Standard library only (no extra packages).

Roles
- planner: loads data, changes any setting, downloads results, manages users
- viewer:  looks at the results of the dataset a planner has loaded (read-only)
Anyone can register, but self-registered accounts are always viewers. Only a planner can create or promote a planner.

Passwords are never stored. Only salted PBKDF2-SHA256 hashes are saved in users.json.
This is a demo-level login: a real deployment also needs HTTPS and a proper user database.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
USERS_FILE = Path(os.environ.get("ROUTERANKER_USERS_FILE", HERE / "users.json"))
ACTIVE_FILE = Path(os.environ.get("ROUTERANKER_ACTIVE_FILE", HERE / "active_dataset.json"))
ROLES = ("planner", "viewer")
ITERATIONS = 200_000
MAX_FAILS, LOCK_SECONDS = 5, 60
MAX_SIGNUPS_PER_HOUR = 20
SIGNUP_CODE = os.environ.get("ROUTERANKER_SIGNUP_CODE", "")     # optional: when set, sign-up needs this code
_fails = {}                                  # username -> (count, time of last failure)
_signups = []                                # times of recent self-registrations


# ----------------------------------------------------------------------------- passwords
def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, iters, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, AttributeError):
        return False


# ----------------------------------------------------------------------------- storage
def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _write(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)                   # replace the file in one step


def has_users():
    return bool(_read(USERS_FILE))


def list_users():
    return {u: v["role"] for u, v in _read(USERS_FILE).items()}


def add_user(username, password, role):
    """Return an error message, or None when the user was created."""
    username = (username or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,30}", username):
        return "Username must be 3 to 30 characters: letters, digits or underscore."
    if role not in ROLES:
        return "Role must be planner or viewer."
    if len(password or "") < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password needs at least 8 characters, with a letter and a digit."
    users = _read(USERS_FILE)
    if username in users:
        return "That username already exists."
    users[username] = {"role": role, "hash": hash_password(password)}
    _write(USERS_FILE, users)
    return None


def delete_user(username, acting_user):
    users = _read(USERS_FILE)
    if username not in users:
        return "User not found."
    if username == acting_user:
        return "You cannot remove your own account."
    if users[username]["role"] == "planner" and sum(v["role"] == "planner" for v in users.values()) <= 1:
        return "At least one planner must remain."
    del users[username]
    _write(USERS_FILE, users)
    return None


def set_role(username, role):
    """Return an error message, or None when the role was changed."""
    users = _read(USERS_FILE)
    if username not in users:
        return "User not found."
    if role not in ROLES:
        return "Role must be planner or viewer."
    if users[username]["role"] == "planner" and role != "planner" and sum(v["role"] == "planner" for v in users.values()) <= 1:
        return "At least one planner must remain."
    users[username]["role"] = role
    _write(USERS_FILE, users)
    return None


def signup_code_required():
    return bool(SIGNUP_CODE)


def register(username, password, code=""):
    """Self-registration. New accounts are always viewers. Return an error message, or None on success."""
    if SIGNUP_CODE and not hmac.compare_digest(str(code or ""), SIGNUP_CODE):
        return "Wrong registration code."
    now = time.monotonic()
    _signups[:] = [t for t in _signups if now - t < 3600]
    if len(_signups) >= MAX_SIGNUPS_PER_HOUR:
        return "Too many new accounts were created recently. Try again later."
    err = add_user(username, password, "viewer")
    if err is None:
        _signups.append(now)
    return err


# ----------------------------------------------------------------------------- sign-in
def authenticate(username, password):
    """Return (user dict, None) on success or (None, error message)."""
    username = (username or "").strip().lower()
    count, last = _fails.get(username, (0, 0.0))
    if count >= MAX_FAILS and time.monotonic() - last < LOCK_SECONDS:
        wait = int(LOCK_SECONDS - (time.monotonic() - last)) + 1
        return None, f"Too many failed attempts. Try again in {wait} seconds."
    record = _read(USERS_FILE).get(username)
    # always run one hash so a wrong username takes as long as a wrong password
    ok = verify_password(password or "", record["hash"] if record else hash_password("x"))
    if record and ok:
        _fails.pop(username, None)
        return {"username": username, "role": record["role"]}, None
    _fails[username] = (count + 1 if time.monotonic() - last < LOCK_SECONDS else 1, time.monotonic())
    return None, "Wrong username or password."


# ----------------------------------------------------------------------------- shared dataset
def save_active_dataset(folder, city):
    """The planner's data stays available to viewers (and after a restart)."""
    _write(ACTIVE_FILE, {"folder": str(folder), "city": city})


def load_active_dataset():
    data = _read(ACTIVE_FILE)
    if data and Path(data.get("folder", "")).exists():
        return data
    return None
