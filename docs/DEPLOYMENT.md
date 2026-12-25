# Deployment Guide

## Fly.io (Recommended)

### Prerequisites
- GitHub account
- Fly.io account ([fly.io](https://fly.io)); check billing and plan limits before provisioning.

### CLI Deploy

```bash
# Install Fly CLI
curl -L https://fly.io/install.sh | sh

# Login
fly auth login

# Launch (uses existing fly.toml)
fly launch

# Deploy
fly deploy
```

### Dashboard Deploy

1. Go to [fly.io/apps](https://fly.io/apps)
2. Click **Create App**
3. Import `SolimanAnas/islamic-api`
4. **Branch:** `main`
5. **Region:** Choose closest to your users (e.g., `ams` for Europe, `iad` for US East)
6. **VM:** Shared CPU, 512MB RAM (the API uses about 300 MB)
7. Click **Deploy**

### Configuration

The `fly.toml` is pre-configured:

```toml
app = "islamic-api"
primary_region = "ams"

[build]

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = false
  auto_start_machines = true
  min_machines_running = 1

[[vm]]
  memory = "512mb"
  cpu_kind = "shared"
  cpus = 1
```

### Cost and availability

Review the [current Fly.io pricing](https://fly.io/docs/about/pricing/) and instance costs. Hosting is not inherently free. Verify health after deployment; an always-on setting does not guarantee reachability. The configured hostname is islamic-api.fly.dev; it may be unavailable until a working deployment is provisioned.

### Custom Domain

```bash
fly certs add yourdomain.com
fly ips allocate-v4
```

### Useful Commands

```bash
fly status          # Check app status
fly logs            # View live logs
fly restart         # Restart the app
fly ssh console     # SSH into the VM
fly deploy          # Redeploy after changes
```

---

## Railway

### Steps

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Add Python environment
railway add --plugin python

# Deploy
railway up

# Get the URL
railway open
```

### Cost

Check [Railway pricing](https://railway.com/pricing) before deploying.

---

## Render

### Steps

1. Go to [render.com](https://render.com)
2. Click **New Web Service**
3. Connect your GitHub repo
4. Configure:
   - **Name:** `islamic-api`
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Click **Deploy**

### Cost

Check [Render pricing](https://render.com/pricing) for current costs and sleep behavior.

---

## Docker (Self-hosted)

### Build and run

```bash
# Build
docker build -t islamic-api .

# Run
docker run -d -p 8000:8000 --name islamic-api islamic-api

# Check logs
docker logs islamic-api
```

### With docker-compose

```bash
docker-compose up --build -d
```

---

## DigitalOcean VPS

### Steps

1. Create a suitably sized droplet (check [DigitalOcean pricing](https://www.digitalocean.com/pricing/droplets)).
2. SSH into the server
3. Install Docker:
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sh get-docker.sh
   ```
4. Clone and deploy:
   ```bash
   git clone https://github.com/SolimanAnas/islamic-api.git
   cd islamic-api
   docker-compose up -d
   ```

### Add Nginx reverse proxy (optional)

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_URL` | `https://islamic-api.fly.dev` | Public base URL, used for reciter photo and book cover URLs (`/static/...`). Set it when you host your own copy. |
| `HOST` | `0.0.0.0` | Server host |
| `PORT` | `8000` | Server port |
| `DEBUG` | `false` | Enable debug mode |
| `CORS_ORIGINS` | `["*"]` | Allowed origins |
| `CACHE_MAX_AGE` | `86400` | `Cache-Control` max-age, in seconds, for data responses |

---

## Memory and performance

1. **All data is loaded into memory at startup** (about 0.7 s, about 160 MB).
2. **Search indexes** (normalised Arabic and English text) are built in a background thread right
   after start-up; the tafsir indexes are built on their first search. With everything built the
   process stays near 300 MB, so the 512 MB Fly VM is enough.
3. **Tafsir and ayah rectangles use SQLite**, opened read-only and queried on demand.
4. **Prayer times are computed locally** — no outbound calls, so they work behind a firewall.
5. Responses carry `Cache-Control` and are gzip-compressed; put a CDN in front for heavy traffic.
6. Time zones come from the `tzdata` package, so the slim Docker image needs no system tz database.

---

## Updating the data

Data originates in Zad Al-Muslim. The current sync updates audio and book catalog metadata only, retaining original IDs and per-file provenance. It does not copy databases or additional media. Run the **Sync data from Zad Al-Muslim** workflow
(Actions tab), or locally:

```bash
git clone https://github.com/SolimanAnas/Tasbee7.git ../Tasbee7
python scripts/sync_from_tasbee7.py ../Tasbee7
python scripts/gen_endpoints_md.py
python -m pytest
```

Review and merge the catalog PR only after tests pass. Deploy to your authorized hosting environment when ready.

---

## Monitoring

### Health check

Use your running instance. For a local installation, use http://localhost:8000. For the configured Fly hostname, check /health before depending on it. The Pages website only serves static docs and datasets.

```bash
curl https://your-api.com/health
# {"status": "ok", "version": "2.0.0"}
```

### API info

```bash
curl https://your-api.com/v1
# Endpoint list, dataset counts, and the Zad Al-Muslim commit the data was synced from
```
