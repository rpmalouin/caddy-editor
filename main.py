import os
import glob
import secrets
import time
import subprocess
from urllib.parse import quote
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
SNAPSHOT_DIR = os.getenv("SNAPSHOT_DIR", os.path.join(CONFIG_DIR, "snapshots"))

# Command run after a successful save to reload the running Caddy instance
# (e.g. docker exec caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile).
# Leave empty to skip reloading.
CADDY_RELOAD_COMMAND = os.getenv("CADDY_RELOAD_COMMAND", "").strip()

# Command used to fetch the last 5 seconds of Caddy logs for display.
CADDY_LOG_COMMAND = os.getenv("CADDY_LOG_COMMAND", "").strip()
if not CADDY_LOG_COMMAND and os.getenv("CADDY_CONTAINER"):
    CADDY_LOG_COMMAND = f"docker logs --since 5s {os.getenv('CADDY_CONTAINER')} 2>&1"

def SNAPSHOT_FILE(filepath: str, timestamp: str) -> str:
    return os.path.join(SNAPSHOT_DIR, os.path.basename(filepath) + "." + timestamp + ".bak")

def run_command(command: str) -> tuple:
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
        output = (result.stdout or "") + (result.stderr or "")
        return result.returncode == 0, output.strip()
    except Exception as e:
        return False, str(e)

def run_reload() -> tuple:
    """Reload Caddy after a save. Returns (status, message) where status is
    "success", "error", or None when no reload command is configured."""
    if not CADDY_RELOAD_COMMAND:
        return None, None

    ok, output = run_command(CADDY_RELOAD_COMMAND)

    if CADDY_LOG_COMMAND:
        _, logs = run_command(CADDY_LOG_COMMAND)
        if logs:
            output = (output + "\n\n--- Caddy log (last 5s) ---\n" + logs).strip() if output else \
                     "--- Caddy log (last 5s) ---\n" + logs

    status = "success" if ok else "error"
    if not output:
        output = "Caddy reloaded successfully." if ok else "Caddy reload failed (no output)."

    return status, output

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
        "reload_status": request.query_params.get("reload_status") if request.query_params.get("reload_status") else None,
        "reload_output": request.query_params.get("reload_output") if request.query_params.get("reload_output") else None,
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

    reload_status, reload_output = run_reload()
    params = [f"file={filename}", "success=File+saved+successfully.+Press+Exit."]
    if reload_status:
        params.append(f"reload_status={reload_status}")
        params.append(f"reload_output={quote(reload_output)}")
    return RedirectResponse(url=f"/?{'&'.join(params)}", status_code=303)

@app.post("/save_snapshot")
async def save_config_with_snapshot(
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
        # Back up the current (old) file before overwriting it. Snapshot names
        # include a timestamp so every saved version is kept for restore.
        os.makedirs(SNAPSHOT_DIR, exist_ok=True)
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                old_content = f.read()

            timestamp = time.strftime("%Y%m%d-%H%M%S")
            with open(SNAPSHOT_FILE(filepath, timestamp), "w", encoding="utf-8") as f:
                f.write(old_content)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        return RedirectResponse(url=f"/?file={filename}&error=Failed+to+save+Caddyfile+with+snapshot:+{str(e)}", status_code=303)

    reload_status, reload_output = run_reload()
    params = [f"file={filename}", "success=File+saved+successfully.+Snapshot+of+the+previous+version+was+kept.+Press+Exit."]
    if reload_status:
        params.append(f"reload_status={reload_status}")
        params.append(f"reload_output={quote(reload_output)}")
    return RedirectResponse(url=f"/?{'&'.join(params)}", status_code=303)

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