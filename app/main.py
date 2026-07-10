"""ATRIUM Partners: landing + referral system + admin panel."""
import hashlib
import hmac
import os
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db

BASE = Path(__file__).resolve().parent
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "atrium2026")
SECRET_FILE = BASE.parent / ".secret"

if SECRET_FILE.exists():
    SECRET = SECRET_FILE.read_text().strip()
else:
    SECRET = secrets.token_hex(32)
    SECRET_FILE.write_text(SECRET)

app = FastAPI(title="ATRIUM Partners", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")

db.init_db()

PHONE_RE = re.compile(r"^[\d\s()+\-]{6,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def admin_sig() -> str:
    return hmac.new(SECRET.encode(), b"atrium-admin", hashlib.sha256).hexdigest()


def is_admin(request: Request) -> bool:
    return hmac.compare_digest(request.cookies.get("atrium_admin", ""), admin_sig())


# ---------- landing ----------

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    ref_code = request.cookies.get("atrium_ref", "")
    ref_partner = db.partner_by_code(ref_code) if ref_code else None
    return templates.TemplateResponse(
        request, "index.html", {"ref_partner": ref_partner}
    )


@app.get("/r/{code}")
def referral(code: str, request: Request):
    partner = db.partner_by_code(code)
    if partner is None:
        return RedirectResponse("/", status_code=302)
    db.record_click(
        partner["id"],
        request.client.host if request.client else "",
        request.headers.get("user-agent", ""),
    )
    resp = RedirectResponse("/#consult", status_code=302)
    resp.set_cookie("atrium_ref", partner["ref_code"], max_age=60 * 60 * 24 * 30, httponly=True)
    return resp


# ---------- API: partner registration ----------

@app.post("/api/register")
def api_register(name: str = Form(""), phone: str = Form(""), email: str = Form("")):
    name, phone, email = name.strip(), phone.strip(), email.strip()
    if len(name) < 2:
        return JSONResponse({"ok": False, "error": "Укажите имя и фамилию."}, status_code=422)
    if not PHONE_RE.match(phone):
        return JSONResponse({"ok": False, "error": "Укажите корректный номер телефона."}, status_code=422)
    if not EMAIL_RE.match(email):
        return JSONResponse({"ok": False, "error": "Укажите корректный email."}, status_code=422)
    partner = db.create_partner(name, phone, email)
    if partner is None:
        return JSONResponse(
            {"ok": False, "error": "Этот email уже зарегистрирован. Проверьте письмо со ссылкой на кабинет."},
            status_code=409,
        )
    return {"ok": True, "cabinet_url": f"/cabinet/{partner['token']}"}


# ---------- API: client lead ----------

@app.post("/api/lead")
def api_lead(request: Request, name: str = Form(""), phone: str = Form(""), comment: str = Form("")):
    name, phone = name.strip(), phone.strip()
    if len(name) < 2:
        return JSONResponse({"ok": False, "error": "Укажите, как к вам обращаться."}, status_code=422)
    if not PHONE_RE.match(phone):
        return JSONResponse({"ok": False, "error": "Укажите корректный номер телефона."}, status_code=422)
    ref_code = request.cookies.get("atrium_ref", "")
    partner = db.partner_by_code(ref_code) if ref_code else None
    db.create_lead(partner["id"] if partner else None, name, phone, comment.strip())
    return {"ok": True}


# ---------- partner cabinet ----------

@app.get("/cabinet/{token}", response_class=HTMLResponse)
def cabinet(token: str, request: Request):
    partner = db.partner_by_token(token)
    if partner is None:
        return RedirectResponse("/", status_code=302)
    stats = db.partner_stats(partner["id"])
    ref_link = f"{request.base_url}r/{partner['ref_code']}"
    return templates.TemplateResponse(
        request,
        "cabinet.html",
        {"partner": partner, "stats": stats, "ref_link": ref_link},
    )


# ---------- admin ----------

@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request):
    if not is_admin(request):
        return templates.TemplateResponse(request, "admin_login.html", {"error": None})
    data = db.admin_overview()
    return templates.TemplateResponse(request, "admin.html", {"data": data, "base_url": str(request.base_url)})


@app.post("/admin/login")
def admin_login(request: Request, password: str = Form("")):
    if not hmac.compare_digest(password, ADMIN_PASSWORD):
        return templates.TemplateResponse(
            request, "admin_login.html", {"error": "Неверный пароль."}, status_code=401
        )
    resp = RedirectResponse("/admin", status_code=302)
    resp.set_cookie("atrium_admin", admin_sig(), httponly=True, max_age=60 * 60 * 12)
    return resp


@app.get("/admin/logout")
def admin_logout():
    resp = RedirectResponse("/admin", status_code=302)
    resp.delete_cookie("atrium_admin")
    return resp
