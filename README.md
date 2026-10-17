> **Retired 2026-10-17 — archived, not maintained.**
>
> This editor's job now lives in [rpmalouin/caddyui](https://github.com/rpmalouin/caddyui) at `/caddyfile`: it
> shows the mounted Caddyfile, validates it through Caddy's `/adapt`, diffs it against the live config per host,
> and saves it behind a guard that refuses any change to a `:443` route, `automatic_https` or `apps.tls`.
> The container was retired the same day (stack dir archived on the host, image deleted, `:8099` and its route
> removed). Nothing here is deployed or supported any more. The code stays for history.

# Caddyfile Editor

A simple web-based editor for Caddy configuration files, designed to run as a Docker container alongside your Caddy server.

## Features

- Edit Caddyfiles directly in your browser
- Support for multiple Caddyfile formats (.conf, .caddy, no extension)
- Real-time syntax highlighting
- Unsaved changes warning
- Success/error notifications
- File selection dropdown
- **Save & Snapshot**: keeps a timestamped copy of the previous version before overwriting
- **Automatic Caddy reload** after save, with reload success/error and the last 5 seconds of logs shown in the UI

## Prerequisites

- Docker and Docker Compose
- Caddy server with mounted config directory

## Quick Start

1. Clone this repository
2. Configure your `.env` file (see Configuration section)
3. Run `docker-compose up -d`

## Configuration

Create a `.env` file with the following variables:

```env
# Caddy Editor Configuration
PORT=8099
CADDY_DIR=/appdata/caddy
RETURN_IP_ADDRESS=http://10.1.10.10:3001

# Optional
SNAPSHOT_DIR=/appdata/caddy/snapshots          # default: <CADDY_DIR>/snapshots
CADDY_CONTAINER=caddy                          # container name used for logs
CADDY_RELOAD_COMMAND=docker exec caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

### Environment Variables

- `PORT`: The port on the host machine where the editor will be accessible (default: 8099)
- `CADDY_DIR`: The directory containing your Caddy configuration files
- `RETURN_IP_ADDRESS`: The URL to redirect to when clicking "Exit" (optional)
- `SNAPSHOT_DIR`: Directory for timestamped snapshots of previous versions (default: `<CADDY_DIR>/snapshots`)
- `CADDY_CONTAINER`: Name of the Caddy container, used to fetch recent logs (default: `caddy`)
- `CADDY_RELOAD_COMMAND`: Shell command to reload Caddy after a save (default: `docker exec caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile`). Set to empty to disable reloading.
- `EDITOR_USERNAME` / `EDITOR_PASSWORD`: Basic auth credentials (defaults: `admin` / `admin123`)

## Usage

1. Access the editor at `http://your-server:PORT/`
2. Select a Caddyfile from the dropdown menu
3. Edit the configuration
4. Click **"Save Changes"** to save, or **"Save & Snapshot"** to also keep a timestamped backup of the previous version
   - On success: the file is saved, Caddy is reloaded, and a "File saved successfully. Press Exit." message appears
   - A reload alert shows whether the reload succeeded or failed, plus the last 5 seconds of Caddy logs
   - On error: Error message displayed
5. Click **"Exit"** to exit the editor and return to `RETURN_IP_ADDRESS`

## Snapshots

- **"Save & Snapshot"** writes a copy of the old file before the new edits are saved
- Snapshot files are timestamped (`<filename>.<YYYYMMDD-HHMMSS>.bak`) and stored under `SNAPSHOT_DIR` (default `<CADDY_DIR>/snapshots`)
- Every snapshot is kept — snapshots are not overwritten or auto-deleted

## Caddy Reload

- After every save, the editor runs `CADDY_RELOAD_COMMAND` to reload your running Caddy instance
- The reload result and the last 5 seconds of Caddy logs are shown in the UI
- **Path note**: commands run *inside* the Caddy container via `docker exec`, so use the container's internal config path (e.g. `/etc/caddy/Caddyfile`), not the host path
- **Requirements**: the editor container must mount `/var/run/docker.sock` and have the `docker` CLI installed (the provided `Dockerfile` and `docker-compose.yaml` already do this)
- Set `CADDY_RELOAD_COMMAND=` (empty) to disable reloading

## File Management

The editor automatically detects Caddyfiles with the following extensions:
- No extension (e.g., `Caddyfile`)
- `.conf` (e.g., `site.conf`)
- `.caddy` (e.g., `config.caddy`)

To create a new configuration, click the "+ New" link next to the file selector.

## Safety Features

- Confirmation dialog before saving changes
- Confirmation dialog before "Save & Snapshot"
- Warning before leaving page with unsaved changes
- Confirmation dialog before exiting with unsaved changes
- Loading indicator during save operations

## Architecture

- **Backend**: FastAPI Python application
- **Frontend**: HTML with Tailwind CSS and vanilla JavaScript
- **Container**: Docker with health checks

## API Endpoints

- `GET /` - Main editor interface
- `POST /save` - Save Caddyfile changes (triggers Caddy reload)
- `POST /save_snapshot` - Save changes with a timestamped snapshot of the previous version (triggers Caddy reload)
- `GET /new` - Create new Caddyfile
- `GET /health` - Health check endpoint

## Docker Compose Configuration

The `docker-compose.yaml` includes:
- Port mapping from host to container
- Volume mount for Caddy configuration directory
- Docker socket mount (`/var/run/docker.sock`) so the editor can reload Caddy and read its logs
- Environment variable configuration
- Health checks for container monitoring

## Development

### Local Setup

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the development server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

3. Access at `http://localhost:8000`

### Dependencies

- fastapi==0.110.0
- uvicorn==0.28.0
- jinja2==3.1.3
- python-multipart==0.0.9

## Troubleshooting

### Common Issues

1. **Permission denied when saving files**
   - Ensure the Docker container has write permissions to the mounted `CADDY_DIR`

2. **Editor cannot find Caddyfiles**
   - Verify the `CADDY_DIR` environment variable points to the correct directory
   - Check that Caddyfiles exist with supported extensions

3. **Exit button redirects to wrong address**
   - Update the `RETURN_IP_ADDRESS` in your `.env` file

4. **"Caddy Reload Failed"**
   - `docker: not found` → the image is missing the docker CLI; rebuild with `docker compose up -d --build` (the Dockerfile installs `docker.io`)
   - `no such file or directory` for a config path → the reload command uses the host path but must use the path inside the Caddy container (e.g. `/etc/caddy/Caddyfile`). Update `CADDY_RELOAD_COMMAND`.

5. **Internal server error**
   - Check Docker logs: `docker logs caddy-editor`
   - Verify all required environment variables are set

### Logs

View container logs:
```bash
docker logs caddy-editor
```

View logs with follow:
```bash
docker logs -f caddy-editor
```

## Security Notes

- This editor provides direct write access to your Caddy configuration files
- The container mounts `/var/run/docker.sock` so it can reload Caddy — this grants the container broad control over your Docker daemon. Only run it in a trusted environment.
- Run behind a reverse proxy with authentication in production
- Basic HTTP authentication via `EDITOR_USERNAME` / `EDITOR_PASSWORD`
- Consider network isolation for production deployments

## License

This project is provided as-is for personal use. Modify as needed for your environment.