# Caddyfile Editor - Project Memory

## Project Purpose
Web-based editor for Caddy configuration files, designed for homelab environments to simplify Caddyfile management without using command line.

## Core Problem Solved
Users were struggling with editing Caddyfiles in terminal, dealing with services.yaml and Caddyfile syntax manually. This provides a clean web interface.

## Key Features
1. **Multi-file support**: Detects Caddyfiles with extensions: none, .conf, .caddy
2. **CodeMirror 6 editor**: Line numbers, bracket matching, code folding, undo history, one-dark theme
3. **Safe editing**: Confirmation dialogs, unsaved changes warnings
4. **Simple workflow**: Edit → Save → Cancel to exit
5. **Success messaging**: Clear "File saved successfully. To exit, press Cancel." feedback
6. **Cancel redirect**: Configurable RETURN_IP_ADDRESS for exiting to another service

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
- `RETURN_IP_ADDRESS`: Cancel redirect target (default: http://localhost:8080)

## User Workflow
1. Access editor at configured port
2. Select file from dropdown
3. Edit content
4. Save → shows success message
5. Cancel → redirects to RETURN_IP_ADDRESS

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
- Cancel button redirects to configured address
- Basic HTTP authentication via EDITOR_USERNAME/EDITOR_PASSWORD env vars
- File permissions on CADDY_DIR must allow container write access
- CodeMirror loaded from esm.sh CDN — no npm/build step needed
- If adding Caddyfile syntax highlighting later, look for a Lezer grammar or write a `StreamLanguage` mode

## Why This Works for Homelab
- No command line editing of Caddyfiles
- Web interface accessible from any device
- Simple, focused functionality
- Integrates with existing Caddy setup via mounted volumes