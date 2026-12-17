import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field

load_dotenv()

DB = Path(os.getenv("AUTH_DB_PATH", str(Path(__file__).parent / "app.db")))
SESSION_SECONDS = 7 * 24 * 3600
CROSS_SITE = bool(os.getenv("CORS_ORIGINS", "").strip())
COOKIE_SECURE = CROSS_SITE or bool(os.getenv("RENDER")) or os.getenv("COOKIE_SECURE", "").lower() in ("1", "true", "yes")
COOKIE_SAMESITE = "none" if CROSS_SITE else "lax"
MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
router = APIRouter(prefix="/api/auth")

mongo_db = None
if MONGODB_URI:
    from pymongo import MongoClient, ReturnDocument
    from pymongo.errors import DuplicateKeyError

    mongo_db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)["short_video_studio"]
    try:
        mongo_db["users"].create_index("email", unique=True)
    except Exception as error:
        print("Mongo user index warning:", error)


@contextmanager
def db():
    con = sqlite3.connect(DB)
    try:
        with con:  # commits on success
            yield con
    finally:
        con.close()


if mongo_db is None:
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


def extract_token(session: str | None, authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip() or None
    return session


def start_session(response: Response, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires = time.time() + SESSION_SECONDS
    if mongo_db is not None:
        mongo_db["sessions"].insert_one({
            "_id": digest(token),
            "user_id": user_id,
            "expires": expires,
        })
    else:
        with db() as con:
            con.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                        (digest(token), user_id, expires))
    response.set_cookie("session", token, max_age=SESSION_SECONDS,
                        httponly=True, samesite=COOKIE_SAMESITE, secure=COOKIE_SECURE)
    return token


def user_from_token(token: str | None):
    if not token:
        return None
    now = time.time()
    if mongo_db is not None:
        sess = mongo_db["sessions"].find_one({"_id": digest(token), "expires": {"$gt": now}})
        if not sess:
            return None
        user = mongo_db["users"].find_one({"_id": sess["user_id"]}, {"email": 1})
        return {"id": user["_id"], "email": user["email"]} if user else None

    with db() as con:
        row = con.execute(
            "SELECT users.id, users.email FROM sessions "
            "JOIN users ON users.id = sessions.user_id "
            "WHERE token = ? AND expires > ?",
            (digest(token), now)).fetchone()
    return {"id": row[0], "email": row[1]} if row else None


def current_user(session: str | None = Cookie(None), authorization: str | None = Header(None)):
    user = user_from_token(extract_token(session, authorization))
    if not user:
        raise HTTPException(401, "Please log in")
    return user


@router.post("/register")
def register(body: Credentials, response: Response):
    email = body.email.lower()
    salt = secrets.token_bytes(16)
    pw_hash = hash_password(body.password, salt)

    if mongo_db is not None:
        counter = mongo_db["counters"].find_one_and_update(
            {"_id": "users"},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        user_id = int(counter["seq"])
        try:
            mongo_db["users"].insert_one({
                "_id": user_id,
                "email": email,
                "salt": salt,
                "hash": pw_hash,
            })
        except DuplicateKeyError:
            raise HTTPException(409, "Email is already registered")
    else:
        try:
            with db() as con:
                user_id = con.execute(
                    "INSERT INTO users (email, salt, hash) VALUES (?, ?, ?)",
                    (email, salt, pw_hash)).lastrowid
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Email is already registered")

    token = start_session(response, user_id)
    return {"id": user_id, "email": email, "token": token}


@router.post("/login")
def login(body: Credentials, response: Response):
    email = body.email.lower()
    if mongo_db is not None:
        doc = mongo_db["users"].find_one({"email": email})
        row = (doc["_id"], bytes(doc["salt"]), bytes(doc["hash"])) if doc else None
    else:
        with db() as con:
            row = con.execute("SELECT id, salt, hash FROM users WHERE email = ?", (email,)).fetchone()

    if not row or not hmac.compare_digest(row[2], hash_password(body.password, row[1])):
        raise HTTPException(401, "Wrong email or password")
    token = start_session(response, row[0])
    return {"id": row[0], "email": email, "token": token}


@router.post("/logout")
def logout(response: Response, session: str | None = Cookie(None), authorization: str | None = Header(None)):
    token = extract_token(session, authorization)
    if token:
        if mongo_db is not None:
            mongo_db["sessions"].delete_one({"_id": digest(token)})
        else:
            with db() as con:
                con.execute("DELETE FROM sessions WHERE token = ?", (digest(token),))
    response.delete_cookie("session", httponly=True, samesite=COOKIE_SAMESITE, secure=COOKIE_SECURE)
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(current_user)):
    return user
