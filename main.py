import os
import glob
import secrets
import time
from fastapi import FastAPI, Form, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from typing import Optional

app = FastAPI()
security = HTTPBasic()
templates = Jinja2Templates(directory="templates")

CONFIG_DIR = os.getenv("CADDY_DIR", "/config")
RETURN_IP_ADDRESS = os.getenv("RETURN_IP_ADDRESS", "http://localhost:8080")

async def verify_auth(credentials: Optional[HTTPBasicCredentials] = Depends(security)):
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Basic"},
        )

    expected_username = os.getenv("EDITOR_USERNAME", "admin")
    expected_password = os.getenv("EDITOR_PASSWORD", "admin123")

    current_username_bytes = credentials.username.encode("utf8")
    correct_username_bytes = expected_username.encode("utf8")

    if not secrets.compare_digest(current_username_bytes, correct_username_bytes):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    current_password_bytes = credentials.password.encode("utf8")
    correct_password_bytes = expected_password.encode("utf8")

    if not secrets.compare_digest(current_password_bytes, correct_password_bytes):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    return credentials.username

def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)

def validate_csrf_token(request: Request, token: str) -> bool:
    stored_token = request.cookies.get("csrf_token")
    return stored_token and secrets.compare_digest(stored_token, token)

def get_caddyfiles() -> list:
    caddyfiles = []
    for ext in ('', '.conf', '.caddy'):
        pattern = os.path.join(CONFIG_DIR, f"*{ext}")
        for filepath in glob.glob(pattern):
            if os.path.isfile(filepath):
                filename = os.path.basename(filepath)
                caddyfiles.append(filename)
    return sorted(set(caddyfiles))

@app.get("/", response_class=HTMLResponse)
async def read_config(request: Request, file: str = None, username: str = Depends(verify_auth)):
    filename = file or "Caddyfile"
    filepath = os.path.join(CONFIG_DIR, filename)

    raw_content = ""
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            raw_content = f.read()

    caddyfiles = get_caddyfiles()
    csrf_token = generate_csrf_token()

    response = templates.TemplateResponse("index.html", {
        "request": request,
        "content": raw_content,
        "filename": filename,
        "caddyfiles": caddyfiles,
        "return_ip_address": RETURN_IP_ADDRESS,
        "csrf_token": csrf_token,
        "error": request.query_params.get("error") if request.query_params.get("error") else None,
        "success": request.query_params.get("success") if request.query_params.get("success") else None,
    })

    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=True,
        samesite="strict",
        max_age=3600
    )

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    return response

@app.post("/save")
async def save_config(
    request: Request,
    content: str = Form(...),
    filename: str = Form("Caddyfile"),
    csrf_token: str = Form(...),
    username: str = Depends(verify_auth)
):
    if not validate_csrf_token(request, csrf_token):
        raise HTTPException(status_code=403, detail="Invalid CSRF token")

    filepath = os.path.join(CONFIG_DIR, filename)

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        return RedirectResponse(url=f"/?file={filename}&error=Failed+to+save+Caddyfile:+{str(e)}", status_code=303)

    return RedirectResponse(url=f"/?file={filename}&success=File+saved+successfully.+To+exit,+press+Cancel.", status_code=303)

@app.get("/new")
async def create_new_config(request: Request, username: str = Depends(verify_auth)):
    caddyfiles = get_caddyfiles()
    csrf_token = generate_csrf_token()

    response = templates.TemplateResponse("index.html", {
        "request": request,
        "content": "",
        "filename": "new-config.caddy",
        "caddyfiles": caddyfiles,
        "return_ip_address": RETURN_IP_ADDRESS,
        "csrf_token": csrf_token,
        "error": None,
        "success": None,
    })

    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=True,
        samesite="strict",
        max_age=3600
    )

    return response

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": time.time()}