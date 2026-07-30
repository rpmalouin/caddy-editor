# Caddyfile Editor

A simple web-based editor for Caddy configuration files, designed to run as a Docker container alongside your Caddy server.

## Features

- Edit Caddyfiles directly in your browser
- Support for multiple Caddyfile formats (.conf, .caddy, no extension)
- Real-time syntax highlighting
- Unsaved changes warning
- Success/error notifications
- File selection dropdown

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
```

### Environment Variables

- `PORT`: The port on the host machine where the editor will be accessible (default: 8099)
- `CADDY_DIR`: The directory containing your Caddy configuration files
- `RETURN_IP_ADDRESS`: The URL to redirect to when clicking "Cancel" (optional)

## Usage

1. Access the editor at `http://your-server:PORT/`
2. Select a Caddyfile from the dropdown menu
3. Edit the configuration
4. Click "Save Changes" to save
   - On success: "File saved successfully. To exit, press Cancel." message appears
   - On error: Error message displayed
5. Click "Cancel" to exit the editor and return to `RETURN_IP_ADDRESS`

## File Management

The editor automatically detects Caddyfiles with the following extensions:
- No extension (e.g., `Caddyfile`)
- `.conf` (e.g., `site.conf`)
- `.caddy` (e.g., `config.caddy`)

To create a new configuration, click the "+ New" link next to the file selector.

## Safety Features

- Confirmation dialog before saving changes
- Warning before leaving page with unsaved changes
- Confirmation dialog before canceling with unsaved changes
- Loading indicator during save operations

## Architecture

- **Backend**: FastAPI Python application
- **Frontend**: HTML with Tailwind CSS and vanilla JavaScript
- **Container**: Docker with health checks

## API Endpoints

- `GET /` - Main editor interface
- `POST /save` - Save Caddyfile changes
- `GET /new` - Create new Caddyfile

## Docker Compose Configuration

The `docker-compose.yaml` includes:
- Port mapping from host to container
- Volume mount for Caddy configuration directory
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

3. **Cancel button redirects to wrong address**
   - Update the `RETURN_IP_ADDRESS` in your `.env` file

4. **Internal server error**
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
- Run behind a reverse proxy with authentication in production
- The editor does not include authentication by default
- Consider network isolation for production deployments

## License

This project is provided as-is for personal use. Modify as needed for your environment.