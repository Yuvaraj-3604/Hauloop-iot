"""Mock login for the demo build. Users live in backend/users.json (edit that file to add users).
Not real security — passwords are plain text on purpose, this is a mock-up only."""
import json
import os
import secrets

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/iot/auth")
USERS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "users.json")
SESSIONS = {}


def _load():
    with open(USERS_FILE, encoding="utf-8") as f:
        return json.load(f)


def _save(data):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _public(u):
    return {k: v for k, v in u.items() if k != "password"}


def _find(data, login):
    login = (login or "").strip().lower()
    return next((u for u in data["users"] if login in (u["username"].lower(), u["email"].lower())), None)


def _err(msg, code=401):
    return JSONResponse({"message": msg}, status_code=code)


@router.post("/login")
async def login(request: Request):
    b = await request.json()
    u = _find(_load(), b.get("username"))
    if not u or u["password"] != b.get("password"):
        return _err("Invalid username or password")
    token = secrets.token_hex(16)
    SESSIONS[token] = u["username"]
    return {"token": token, "user": _public(u)}


@router.get("/me")
def me(request: Request):
    tok = request.headers.get("x-token", "")
    u = _find(_load(), SESSIONS.get(tok, ""))
    return {"user": _public(u)} if u else _err("Not logged in")


@router.post("/profile")
async def profile(request: Request):
    tok = request.headers.get("x-token", "")
    data = _load()
    u = _find(data, SESSIONS.get(tok, ""))
    if not u:
        return _err("Not logged in")
    b = await request.json()
    for k in ("full_name", "phone"):
        if b.get(k) is not None:
            u[k] = b[k]
    _save(data)
    return {"user": _public(u)}


@router.post("/change-password")
async def change_password(request: Request):
    tok = request.headers.get("x-token", "")
    data = _load()
    u = _find(data, SESSIONS.get(tok, ""))
    if not u:
        return _err("Not logged in")
    b = await request.json()
    if b.get("current") != u["password"]:
        return _err("Current password is wrong", 400)
    if len(b.get("new") or "") < 8:
        return _err("New password must be at least 8 characters", 400)
    u["password"] = b["new"]
    _save(data)
    return {"ok": True}
