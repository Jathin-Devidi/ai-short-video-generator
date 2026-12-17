import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field

DB = Path(os.getenv("AUTH_DB_PATH", str(Path(__file__).parent / "app.db")))
SESSION_SECONDS = 7 * 24 * 3600
CROSS_SITE = bool(os.getenv("CORS_ORIGINS", "").strip())
COOKIE_SECURE = CROSS_SITE or bool(os.getenv("RENDER")) or os.getenv("COOKIE_SECURE", "").lower() in ("1", "true", "yes")
COOKIE_SAMESITE = "none" if CROSS_SITE else "lax"
router = APIRouter(prefix="/api/auth")


@contextmanager
def db():
    con = sqlite3.connect(DB)
    try:
        with con:  # commits on success
            yield con
    finally:
        con.close()


with db() as con:
    con.execute("CREATE TABLE IF NOT EXISTS users "
                "(id INTEGER PRIMARY KEY, email TEXT UNIQUE, salt BLOB, hash BLOB)")
    con.execute("CREATE TABLE IF NOT EXISTS sessions "
                "(token TEXT PRIMARY KEY, user_id INTEGER, expires REAL)")


class Credentials(BaseModel):
    email: str = Field(max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(response: Response, user_id: int):
    token = secrets.token_urlsafe(32)
    with db() as con:
        con.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                    (digest(token), user_id, time.time() + SESSION_SECONDS))
    response.set_cookie("session", token, max_age=SESSION_SECONDS,
                        httponly=True, samesite=COOKIE_SAMESITE, secure=COOKIE_SECURE)


def user_from_token(token: str | None):
    if not token:
        return None
    with db() as con:
        row = con.execute(
            "SELECT users.id, users.email FROM sessions "
            "JOIN users ON users.id = sessions.user_id "
            "WHERE token = ? AND expires > ?",
            (digest(token), time.time())).fetchone()
    return {"id": row[0], "email": row[1]} if row else None


def current_user(session: str | None = Cookie(None)):
    user = user_from_token(session)
    if not user:
        raise HTTPException(401, "Please log in")
    return user


@router.post("/register")
def register(body: Credentials, response: Response):
    salt = secrets.token_bytes(16)
    try:
        with db() as con:
            user_id = con.execute(
                "INSERT INTO users (email, salt, hash) VALUES (?, ?, ?)",
                (body.email.lower(), salt, hash_password(body.password, salt))).lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email is already registered")
    start_session(response, user_id)
    return {"id": user_id, "email": body.email.lower()}


@router.post("/login")
def login(body: Credentials, response: Response):
    with db() as con:
        row = con.execute("SELECT id, salt, hash FROM users WHERE email = ?",
                          (body.email.lower(),)).fetchone()
    if not row or not hmac.compare_digest(row[2], hash_password(body.password, row[1])):
        raise HTTPException(401, "Wrong email or password")
    start_session(response, row[0])
    return {"id": row[0], "email": body.email.lower()}


@router.post("/logout")
def logout(response: Response, session: str | None = Cookie(None)):
    if session:
        with db() as con:
            con.execute("DELETE FROM sessions WHERE token = ?", (digest(session),))
    response.delete_cookie("session", httponly=True, samesite=COOKIE_SAMESITE, secure=COOKIE_SECURE)
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(current_user)):
    return user