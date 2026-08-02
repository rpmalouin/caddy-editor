# Caddyfile Editor - Project Memory

## Project Purpose
Web-based editor for Caddy configuration files, designed for homelab environments to simplify Caddyfile management without using command line.

## Core Problem Solved
Users were struggling with editing Caddyfiles in terminal, dealing with services.yaml and Caddyfile syntax manually. This provides a clean web interface.

## Key Features
1. **Multi-file support**: Detects Caddyfiles with extensions: none, .conf, .caddy
2. **CodeMirror 6 editor**: Line numbers, bracket matching, code folding, undo history, one-dark theme
3. **Safe editing**: Confirmation dialogs, unsaved changes warnings
4. **Simple workflow**: Edit → Save → Exit
5. **Success messaging**: Clear "File saved successfully. Press Exit." feedback
6. **Exit redirect**: Configurable RETURN_IP_ADDRESS for exiting to another service (button labeled "Exit", formerly "Cancel")
7. **Save & Snapshot**: Keeps a timestamped copy of the previous version before overwriting
8. **Caddy reload**: Automatically reloads Caddy after save and shows reload result + last 5s of logs

## Architecture
- **Backend**: FastAPI (Python)
- **Frontend**: HTML + Tailwind CSS + **CodeMirror 6** (ESM via esm.sh CDN)
- **Container**: Docker with health checks

## Key Implementation Details

### Save Button Behavior (Fixed)
Originally redirected to RETURN_IP_ADDRESS after saving, causing confusion.
**Current behavior**: Shows success message on same page, user presses Cancel to exit.
**Save endpoint**: `/save` (POST) returns to editor with success message
**Cancel button**: JavaScript redirect to RETURN_IP_ADDRESS or site root

### Save & Snapshot Button
- Adds a purple "Save & Snapshot" button alongside "Save Changes".
- **Behavior**: Before overwriting, copies the current (old) file content to `<filename>.<YYYYMMDD-HHMMSS>.bak` under `SNAPSHOT_DIR`, **timestamped so every prior version is kept**.
- **Endpoint**: `POST /save_snapshot` (full CSRF + auth protection).
- **`SNAPSHOT_DIR` env var**: Defaults to `<CADDY_DIR>/snapshots`. Snapshots are never deleted automatically.

### Caddy Reload After Save
- Both `/save` and `/save_snapshot` trigger a Caddy reload after writing, then surface the result in the UI.
- **`run_reload()`**: Runs the configured reload command, then fetches the Caddy log for the last 5 seconds.
- **Reload status/result** is passed to the page via `reload_status` and `reload_output` query params and shown in a green ("Caddy Reload Successful") or red ("Caddy Reload Failed") alert with the command output + recent logs in a scrollable `<pre>`.
- **Config** (all in `.env`):
  - `CADDY_CONTAINER` (default `caddy`): name of the Caddy container, used for logs via `docker logs --since 5s <container>`.
  - `CADDY_RELOAD_COMMAND` (default `docker exec caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile`): reload command. Set to empty to disable reloading.
- **IMPORTANT path note**: `docker exec` runs *inside* the Caddy container, so the reload command must use the container's internal config path (e.g. `/etc/caddy/Caddyfile`), NOT the host path (`/appdata/caddy/Caddyfile`).
- **Docker socket**: The container mounts `/var/run/docker.sock` and the Dockerfile installs `docker.io` so `docker exec`/`docker logs` work from inside the editor.
- If `CADDY_RELOAD_COMMAND` is empty, no reload happens and no reload alert is shown.

### Exit Button (formerly Cancel)
- The exit button is now labeled **"Exit"** (still calls `confirmCancel` internally).
- Success messages end with "Press Exit." instead of "To exit, press Cancel."

### CodeMirror 6 Editor
- Replaces the plain `<textarea>` with a full-featured code editor
- **Loaded via importmap + esm.sh CDN**: `codemirror`, `@codemirror/state`, `@codemirror/theme-one-dark`
- **Features**: Line numbers, active line highlight, bracket matching, fold gutter, undo history, search, one-dark theme
- **No Caddyfile-specific syntax highlighting** — no language parser exists on esm.sh yet
- **Form submission**: Editor content syncs to hidden `<textarea>` before form submit
- **Unsaved changes**: `window.hasUnsavedChanges()` compares current editor state to initial content
- **Graceful degradation**: If the module script fails (CDN down, old browser), the textarea remains visible and the form still works
- **Bug note**: `codemirror@6.0.1` does not export `EditorState` — must import from `@codemirror/state` separately

### Error Handling
- Try/catch around file write operations
- Error messages shown in template with proper formatting
- Success/error alerts in JavaScript for URL parameters

### File Detection
`get_caddyfiles()` function scans for files with supported extensions in CADDY_DIR

## Environment Variables
- `PORT`: Host port (default: 8099)
- `CADDY_DIR`: Caddy config directory path
- `RETURN_IP_ADDRESS`: Exit redirect target (default: http://localhost:8080)
- `SNAPSHOT_DIR`: Directory for timestamped snapshots (default: `<CADDY_DIR>/snapshots`)
- `CADDY_CONTAINER`: Caddy container name, used for logs (default: caddy)
- `CADDY_RELOAD_COMMAND`: Command to reload Caddy after save (default: docker exec caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile). Empty disables reload.
- `EDITOR_USERNAME` / `EDITOR_PASSWORD`: Basic auth credentials

## User Workflow
1. Access editor at configured port
2. Select file from dropdown
3. Edit content
4. Save (or Save & Snapshot) → shows success message (+ reload status/logs)
5. Exit → redirects to RETURN_IP_ADDRESS

## Project Files
```
main.py              # FastAPI application
templates/index.html # Web interface
requirements.txt     # Python dependencies
Dockerfile          # Container definition
docker-compose.yaml # Deployment configuration
.env               # Environment configuration
README.md          # Documentation
```

## Notes for Future Maintenance
- Save button keeps user on editor page with success message
- Exit button redirects to configured address
- Basic HTTP authentication via EDITOR_USERNAME/EDITOR_PASSWORD env vars
- File permissions on CADDY_DIR must allow container write access
- CodeMirror loaded from esm.sh CDN — no npm/build step needed
- If adding Caddyfile syntax highlighting later, look for a Lezer grammar or write a `StreamLanguage` mode
- Snapshots accumulate over time in SNAPSHOT_DIR — add a cleanup/retention policy if growth is a concern
- Reload requires a Docker socket mount (/var/run/docker.sock) and the `docker` CLI (docker.io) in the image
- Reload/log paths are inside the Caddy container (/etc/caddy/...), not host paths

## Why This Works for Homelab
- No command line editing of Caddyfiles
- Web interface accessible from any device
- Simple, focused functionality
- Integrates with existing Caddy setup via mounted volumes