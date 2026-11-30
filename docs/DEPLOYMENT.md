# Deployment Guide

## Fly.io (Recommended)

### Automatic deploys (GitHub Actions)

`.github/workflows/fly-deploy.yml` deploys `main` to Fly.io every time the Tests workflow passes
on it, and can be run by hand from the Actions tab. One-time setup:

1. Create a token: `fly tokens create org` (an organisation token, so the first run can create
   the app; `fly tokens create deploy -a islamic-api` is enough once the app exists).
2. Add it to the repository as the secret **`FLY_API_TOKEN`**
   (Settings > Secrets and variables > Actions > New repository secret).
3. Run **Deploy to Fly.io** from the Actions tab, or merge to `main`.

The workflow creates the `islamic-api` app if it does not exist, deploys with Fly's remote
builder, and checks `/health`, `/v1` and a prayer-times request on the live URL. Fly itself
only routes traffic to a new release once `/health` answers (see `fly.toml`).

### Prerequisites
- GitHub account
- Fly.io account ([fly.io](https://fly.io) — free tier works)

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

### Cost
- **Free allowance:** 3 shared-cpu-1x VMs, 256MB RAM, 160GB bandwidth/month
- **Your usage:** 1 VM, 512MB RAM → ~$0-2/month (within free allowance)
- **Always-on:** `min_machines_running = 1` ensures no cold starts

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
- $5/month for always-on (no sleep)
- 500 hours/month included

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
- **Free tier:** 750 hours/month, sleeps after 15min inactivity
- **Starter ($7/month):** Always-on, no sleep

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

1. Create a $6/month droplet (Ubuntu 22.04)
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

Data comes from the Zad Al-Muslim app. Run the **Sync data from Zad Al-Muslim** workflow
(Actions tab), or locally:

```bash
git clone https://github.com/SolimanAnas/Tasbee7.git ../Tasbee7
python scripts/sync_from_tasbee7.py ../Tasbee7
python scripts/gen_endpoints_md.py
python -m pytest
```

Then deploy as usual (`fly deploy`).

---

## Monitoring

### Health check

```bash
curl https://your-api.com/health
# {"status": "ok", "version": "2.0.0"}
```

### API info

```bash
curl https://your-api.com/v1
# Endpoint list, dataset counts, and the Zad Al-Muslim commit the data was synced from
```
