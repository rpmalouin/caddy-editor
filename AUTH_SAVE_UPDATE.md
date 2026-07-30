# Caddy Editor — Authentication & Save Handling Update

## Changes Made

### Authentication
- Added HTTP Basic Auth via `EDITOR_USERNAME` / `EDITOR_PASSWORD` environment variables
- Default credentials: `admin` / `admin123`
- Uses `secrets.compare_digest` for timing-safe credential comparison

### Security
- CSRF token generation and validation on all form submissions
- Security headers: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`
- `/health` endpoint for container health checks

### Save Handling
- On success: redirects with `success` query param showing *"File saved successfully. To exit, press Cancel."*
- On error: redirects with `error` query param with failure details
- Success/error banners displayed inline (no JS alert for success)
- `beforeunload` warning when navigating away with unsaved changes

### Updated Files
| File | What changed |
|------|-------------|
| `main.py` | Added auth, CSRF, security headers, health endpoint |
| `templates/index.html` | Added CSRF field, unsaved-changes detection, inline alerts |
| `docker-compose.yaml` | Added `EDITOR_USERNAME`, `EDITOR_PASSWORD`, `ENVIRONMENT` env vars |
| `Dockerfile` | Added `curl` for healthcheck |
| `.env` | Added `EDITOR_USERNAME`, `EDITOR_PASSWORD`, `ENVIRONMENT` |
| `.env.example` | Created with documentation for all vars |

### Files Created
- `.env.example`

## Usage
```bash
# Set credentials in .env or docker-compose.yaml
EDITOR_USERNAME=admin
EDITOR_PASSWORD=your_secure_password
```