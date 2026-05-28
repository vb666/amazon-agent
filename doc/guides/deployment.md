# Deployment Guide — Amazon Cross-Border E-Commerce Agent

This guide covers all deployment scenarios for the Amazon intelligent operations agent: Docker-based quick start, manual deployment, production hardening, scaling, and day-two operations.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Docker Deployment](#docker-deployment)
- [Manual Deployment](#manual-deployment)
- [Production Considerations](#production-considerations)
- [Scaling](#scaling)
- [Troubleshooting](#troubleshooting)
- [Maintenance](#maintenance)

---

## Prerequisites

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4 GB | 8+ GB |
| Disk | 20 GB free | 50+ GB SSD |
| OS | Ubuntu 20.04 / Debian 11 / Windows 10+ | Ubuntu 22.04 LTS |

### Software Requirements

| Software | Version | Notes |
|----------|---------|-------|
| Docker | 24.0+ | Required for containerized deployment |
| Docker Compose | 2.20+ | Used for orchestration |
| Node.js | 18 LTS+ | Required for manual frontend build |
| Python | 3.11+ | Required for manual backend |
| PostgreSQL | 15+ | Primary database |
| Redis | 7+ | Cache and message broker |
| Nginx | 1.24+ | Reverse proxy (production) |

### Network Requirements

The following ports must be available on the host:

| Port | Service | Protocol |
|------|---------|----------|
| 1003 | Frontend dev server | HTTP |
| 2001 | Backend API (FastAPI) | HTTP |
| 5432 | PostgreSQL | TCP |
| 6379 | Redis | TCP |
| 9000 | MinIO S3 API | HTTP |
| 9001 | MinIO Console | HTTP |
| 80 | Nginx (production) | HTTP |
| 443 | Nginx (production) | HTTPS |

Firewall rules should allow outbound HTTPS (443) to:
- AI API endpoints (MiMo, OpenAI, Anthropic, Volcengine)
- Amazon SP-API endpoints
- Any crawler/proxy targets

---

## Docker Deployment

### Quick Start

1. **Clone the repository and enter the project root:**

```bash
git clone <repository-url>
cd agent
```

2. **Create your environment file:**

```bash
cp .env.example .env
```

3. **Edit `.env` with your credentials** — at minimum, set:

```bash
# Generate a strong secret key
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET=$(openssl rand -hex 32)

# AI service keys (at least one is required)
MIMO_API_KEY=your-mimo-key
VOLCENGINE_API_KEY=your-volcengine-key

# Update default passwords
DATABASE_PASSWORD=your-strong-password
MINIO_ACCESS_KEY=your-minio-key
MINIO_SECRET_KEY=your-minio-secret
```

4. **Start all services:**

```bash
docker-compose up -d
```

5. **Verify all containers are healthy:**

```bash
docker-compose ps
```

Expected output — all services show `Up` or `healthy`:

```
NAME                    STATUS
amazon-agent-postgres   Up (healthy)
amazon-agent-redis      Up (healthy)
amazon-agent-minio      Up (healthy)
amazon-agent-backend    Up
amazon-agent-frontend   Up
```

6. **Access the application:**

- Frontend: http://localhost:1003
- Backend API docs: http://localhost:2001/docs
- MinIO Console: http://localhost:9001

### Custom Configuration

Override any environment variable in `.env`. Key groups:

**Application:**
```bash
APP_ENV=production          # development | production
APP_DEBUG=false             # true only for dev
APP_PORT=2001
LOG_LEVEL=INFO             # DEBUG | INFO | WARNING | ERROR
```

**Database:**
```bash
DATABASE_HOST=postgres      # container name, or external host
DATABASE_PORT=5432
DATABASE_NAME=amazon_agent
DATABASE_USER=postgres
DATABASE_PASSWORD=change-me
```

**Redis:**
```bash
REDIS_HOST=redis            # container name, or external host
REDIS_PORT=6379
REDIS_PASSWORD=             # set for production
```

**AI Services:**
```bash
MIMO_API_KEY=
MIMO_API_BASE=https://platform.xiaomimimo.com/v1
MIMO_MODEL=mimo-1

VOLCENGINE_API_KEY=
VOLCENGINE_API_BASE=https://ark.cn-beijing.volces.com/api/v3
VOLCENGINE_IMAGE_MODEL=doubao-seedream-5-0-260128
```

### Volume Mounts

The docker-compose configuration uses named volumes for persistence:

| Volume | Container Path | Purpose |
|--------|---------------|---------|
| `postgres_data` | `/var/lib/postgresql/data` | Database files |
| `redis_data` | `/data` | Redis persistence |
| `minio_data` | `/data` | Object storage files |

Bind mounts for development (source code hot-reload):

| Host Path | Container Path | Purpose |
|-----------|---------------|---------|
| `./project/backend` | `/app` | Backend source code |
| `./project/frontend` | `/app` | Frontend source code |
| `./database/init.sql` | `/docker-entrypoint-initdb.d/init.sql` | DB initialization |

**Production note:** Remove the source code bind mounts and use built images instead. See [Production Considerations](#production-considerations).

### Environment Variables Reference

See `.env.example` for the full list. Critical variables:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | Yes | — | Application encryption key |
| `JWT_SECRET` | Yes | — | JWT signing secret |
| `DATABASE_PASSWORD` | Yes | `159753` | PostgreSQL password |
| `MIMO_API_KEY` | Yes* | — | MiMo AI service key |
| `VOLCENGINE_API_KEY` | Yes* | — | Volcengine image generation key |
| `MINIO_ACCESS_KEY` | No | `minioadmin` | MinIO access key |
| `MINIO_SECRET_KEY` | No | `minioadmin` | MinIO secret key |

*At least one AI service key is required for core functionality.

---

## Manual Deployment

Use this path when Docker is not available or when deploying to a traditional server.

### Backend Setup

1. **Install Python 3.11 and create a virtual environment:**

```bash
python3.11 -m venv venv
source venv/bin/activate    # Linux/macOS
# or
venv\Scripts\activate       # Windows
```

2. **Install system dependencies (Linux):**

```bash
sudo apt-get update
sudo apt-get install -y gcc libpq-dev
```

3. **Install Python dependencies:**

```bash
cd project/backend
pip install --no-cache-dir -r requirements.txt
```

4. **Create the environment file:**

```bash
cp .env.example .env
# Edit .env — set DATABASE_HOST, REDIS_HOST, etc. to localhost
```

5. **Start the backend:**

```bash
# Development (with hot-reload):
uvicorn main:app --host 0.0.0.0 --port 2001 --reload

# Production:
uvicorn main:app --host 0.0.0.0 --port 2001 --workers 4
```

### Frontend Build

1. **Install Node.js 18+ and dependencies:**

```bash
cd project/frontend
npm install
```

2. **Development server:**

```bash
npm run dev -- --host 0.0.0.0
# Access at http://localhost:1003
```

3. **Production build:**

```bash
npm run build
# Output in project/frontend/dist/
```

4. **Serve the production build** (using Nginx or a static server):

```bash
# Quick preview:
npm run preview -- --host 0.0.0.0
```

### Database Setup

1. **Install PostgreSQL 15:**

```bash
# Ubuntu/Debian:
sudo apt-get install -y postgresql-15

# macOS:
brew install postgresql@15
```

2. **Start PostgreSQL and create the database:**

```bash
sudo systemctl start postgresql

# Connect as superuser:
sudo -u postgres psql

# Create database:
CREATE DATABASE amazon_agent WITH ENCODING='UTF8';
\q
```

3. **Run the initialization script:**

```bash
psql -U postgres -d amazon_agent -f database/init.sql
```

This creates all required tables: `stores`, `products`, `skus`, `titles`, `images`, `listings`, `monitors`, `keywords`, `image_templates`, `task_logs`, plus indexes and default image templates.

### Redis Setup

1. **Install Redis 7:**

```bash
# Ubuntu/Debian:
sudo apt-get install -y redis-server

# macOS:
brew install redis
```

2. **Start Redis:**

```bash
sudo systemctl start redis
# or:
redis-server --daemonize yes
```

3. **Verify connectivity:**

```bash
redis-cli ping
# Expected: PONG
```

### Nginx Configuration

For production, place Nginx in front of both frontend and backend.

1. **Install Nginx:**

```bash
sudo apt-get install -y nginx
```

2. **Create the site configuration** at `/etc/nginx/sites-available/amazon-agent`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Frontend static files
    root /path/to/project/frontend/dist;
    index index.html;

    # API proxy
    location /api/ {
        proxy_pass http://127.0.0.1:2001/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support (if needed)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # Timeouts for long-running AI requests
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }

    # API docs
    location /docs {
        proxy_pass http://127.0.0.1:2001/docs;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /openapi.json {
        proxy_pass http://127.0.0.1:2001/openapi.json;
    }

    # SPA fallback — all other routes serve index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Gzip compression
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml text/javascript;
    gzip_min_length 1000;

    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Referrer-Policy strict-origin-when-cross-origin;
}
```

3. **Enable the site:**

```bash
sudo ln -s /etc/nginx/sites-available/amazon-agent /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Production Considerations

### Security Hardening

**Environment and secrets:**

- Never commit `.env` to version control — use `.env.example` as a template.
- Generate strong, random values for `SECRET_KEY` and `JWT_SECRET` (minimum 32 bytes).
- Rotate secrets periodically; update both the file and running containers.
- Use a secrets manager (AWS Secrets Manager, HashiCorp Vault) for multi-server deployments.

**Database:**

- Change the default PostgreSQL password immediately.
- Restrict PostgreSQL to listen on localhost only (`listen_addresses = 'localhost'` in `postgresql.conf`).
- Create a dedicated application user instead of using `postgres` superuser:

```sql
CREATE USER amazon_app WITH PASSWORD 'strong-password';
GRANT ALL PRIVILEGES ON DATABASE amazon_agent TO amazon_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO amazon_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO amazon_app;
```

**Redis:**

- Set a password in `redis.conf`:
  ```
  requirepass your-redis-password
  ```
- Bind to localhost only if not using Docker networking:
  ```
  bind 127.0.0.1
  ```

**MinIO:**

- Change `MINIO_ROOT_USER` and `MINIO_ROOT_PASSWORD` from defaults.
- Do not expose port 9001 (console) publicly unless needed.

**Docker-specific:**

- Remove source-code bind mounts in production; build images instead.
- Run containers as non-root users where possible.
- Use Docker secrets or external secret management instead of environment variables for sensitive data.

### SSL/TLS Setup

**Using Let's Encrypt with Certbot:**

1. Install Certbot:

```bash
sudo apt-get install -y certbot python3-certbot-nginx
```

2. Obtain and configure the certificate:

```bash
sudo certbot --nginx -d your-domain.com
```

3. Auto-renewal is configured automatically. Verify:

```bash
sudo certbot renew --dry-run
```

**Manual certificate configuration in Nginx:**

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # HSTS
    add_header Strict-Transport-Security "max-age=63072000" always;

    # ... rest of config
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$host$request_uri;
}
```

### Backup Strategy

**Database backup:**

```bash
# Full backup
pg_dump -U postgres amazon_agent > backup_$(date +%Y%m%d_%H%M%S).sql

# Compressed backup
pg_dump -U postgres amazon_agent | gzip > backup_$(date +%Y%m%d_%H%M%S).sql.gz

# Automated daily backup (cron)
# Add to crontab: crontab -e
0 2 * * * pg_dump -U postgres amazon_agent | gzip > /backups/db/backup_$(date +\%Y\%m\%d).sql.gz
```

**MinIO backup:**

```bash
# Using mc (MinIO client)
mc alias set local http://localhost:9000 minioadmin minioadmin
mc mirror local/amazon-agent /backups/minio/amazon-agent/
```

**Volume backup (Docker):**

```bash
# Backup PostgreSQL volume
docker run --rm -v amazon-agent-postgres_data:/data -v $(pwd)/backups:/backup \
    alpine tar czf /backup/postgres_data_$(date +%Y%m%d).tar.gz -C /data .

# Backup MinIO volume
docker run --rm -v amazon-agent-minio_data:/data -v $(pwd)/backups:/backup \
    alpine tar czf /backup/minio_data_$(date +%Y%m%d).tar.gz -C /data .
```

### Monitoring

**Health check endpoints:**

The backend exposes health information at the API root. Monitor these:

```bash
# Backend health
curl -f http://localhost:2001/health || echo "Backend is down"

# PostgreSQL
docker exec amazon-agent-postgres pg_isready -U postgres

# Redis
docker exec amazon-agent-redis redis-cli ping

# MinIO
curl -f http://localhost:9000/minio/health/live
```

**Recommended monitoring stack:**

- Prometheus + Grafana for metrics
- Alertmanager for notifications
- Node Exporter for host-level metrics

**Docker container monitoring:**

```bash
# Resource usage
docker stats --no-stream

# Container health
docker-compose ps
```

### Logging

**Log configuration (`.env`):**

```bash
LOG_LEVEL=INFO          # DEBUG for development, INFO/WARNING for production
LOG_FILE=logs/app.log
```

**Docker logs:**

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f postgres

# Last 100 lines
docker-compose logs --tail 100 backend
```

**Production log management:**

Use a log rotation configuration for `/etc/logrotate.d/amazon-agent`:

```
/path/to/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 root root
}
```

For centralized logging, configure the backend to send logs to an ELK stack or Loki.

---

## Scaling

### Horizontal Scaling

**Backend API workers:**

For manual deployment, increase uvicorn workers:

```bash
uvicorn main:app --host 0.0.0.0 --port 2001 --workers 4
```

Rule of thumb: `workers = (2 * CPU_CORES) + 1`

**Docker Compose scaling:**

```bash
# Run 3 backend instances
docker-compose up -d --scale backend=3
```

When scaling backend, update Nginx to load-balance across instances (see below).

### Load Balancing

**Nginx upstream configuration:**

```nginx
upstream backend_pool {
    least_conn;
    server 127.0.0.1:2001;
    server 127.0.0.1:2002;
    server 127.0.0.1:2003;
}

server {
    listen 80;
    server_name your-domain.com;

    location /api/ {
        proxy_pass http://backend_pool/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }

    # ... rest of config
}
```

**Note:** When using Docker Compose scaling, the built-in Docker DNS handles service discovery. Use an external reverse proxy (Nginx, Traefik) for load distribution.

### Database Replication

For read-heavy workloads, configure PostgreSQL streaming replication:

1. **Primary server** (`postgresql.conf`):
   ```
   wal_level = replica
   max_wal_senders = 3
   ```

2. **Primary server** (`pg_hba.conf`):
   ```
   host replication replicator replica_ip/32 md5
   ```

3. **Create replication user:**
   ```sql
   CREATE USER replicator WITH REPLICATION ENCRYPTED PASSWORD 'replication-password';
   ```

4. **Replica setup:**
   ```bash
   pg_basebackup -h primary_host -U replicator -D /var/lib/postgresql/data -P -Xs -R
   ```

5. Update the application `DATABASE_URL` to point to the primary for writes and replicas for reads (requires application-level read/write splitting).

---

## Troubleshooting

### Common Issues

**Containers fail to start:**

```bash
# Check container logs
docker-compose logs <service-name>

# Common causes:
# - Port already in use: change port mapping in docker-compose.yml
# - Insufficient memory: check with `docker stats`
# - Missing .env file: ensure .env exists at project root
```

**Database connection refused:**

```bash
# Verify PostgreSQL is running
docker exec amazon-agent-postgres pg_isready -U postgres

# Check if init.sql ran successfully
docker-compose logs postgres | grep -i error

# Manually re-run init script
docker exec -i amazon-agent-postgres psql -U postgres -d amazon_agent < database/init.sql
```

**Redis connection refused:**

```bash
# Verify Redis is running
docker exec amazon-agent-redis redis-cli ping

# Check Redis logs
docker-compose logs redis
```

**Frontend cannot reach backend:**

- Verify the backend is running: `curl http://localhost:2001/docs`
- Check CORS configuration in the backend
- Verify `VITE_API_BASE_URL` is set correctly in frontend environment

**AI service errors:**

```bash
# Verify API keys are set
docker exec amazon-agent-backend env | grep -i api_key

# Test MiMo connectivity
curl -H "Authorization: Bearer $MIMO_API_KEY" \
     "$MIMO_API_BASE/models"

# Test Volcengine connectivity
curl -H "Authorization: Bearer $VOLCENGINE_API_KEY" \
     "$VOLCENGINE_API_BASE/models"
```

**Permission errors on volumes:**

```bash
# Fix PostgreSQL volume permissions
sudo chown -R 999:999 /var/lib/docker/volumes/agent_postgres_data/_data
```

### Debug Mode

Enable debug mode for verbose error output:

```bash
# In .env
APP_DEBUG=true
LOG_LEVEL=DEBUG
```

Restart the backend:

```bash
docker-compose restart backend
```

**Access API documentation interactively:**

- Swagger UI: http://localhost:2001/docs
- ReDoc: http://localhost:2001/redoc

### Log Analysis

```bash
# Search for errors across all services
docker-compose logs | grep -i error

# Filter backend errors only
docker-compose logs backend | grep -i "error\|exception\|traceback"

# Monitor real-time errors
docker-compose logs -f backend | grep --line-buffered -i error

# Count error frequency
docker-compose logs backend | grep -c -i error
```

---

## Maintenance

### Updates

**Pull and rebuild (Docker):**

```bash
# Pull latest code
git pull origin main

# Rebuild and restart services
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Verify
docker-compose ps
```

**Rolling update (zero downtime):**

```bash
# Rebuild backend image
docker-compose build backend

# Update one instance at a time
docker-compose up -d --no-deps --scale backend=3 --build backend
```

**Manual update:**

```bash
# Backend
cd project/backend
git pull
pip install --no-cache-dir -r requirements.txt
# Restart uvicorn

# Frontend
cd project/frontend
git pull
npm install
npm run build
# Restart Nginx or copy dist/ files
```

### Backups

**Automated backup script** (`scripts/backup.sh`):

```bash
#!/bin/bash
set -e

BACKUP_DIR="/backups/amazon-agent"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p "$BACKUP_DIR"

# Database
pg_dump -U postgres amazon_agent | gzip > "$BACKUP_DIR/db_$DATE.sql.gz"

# MinIO data
docker run --rm -v amazon-agent-minio_data:/data -v "$BACKUP_DIR":/backup \
    alpine tar czf /backup/minio_$DATE.tar.gz -C /data .

# Cleanup old backups (keep last 7 days)
find "$BACKUP_DIR" -name "*.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
```

**Restore from backup:**

```bash
# Database
gunzip < /backups/amazon-agent/db_20260528_020000.sql.gz | \
    docker exec -i amazon-agent-postgres psql -U postgres -d amazon_agent
```

### Database Migrations

This project uses Alembic for database migrations:

```bash
# Navigate to backend directory
cd project/backend

# Check current migration status
alembic current

# Apply all pending migrations
alembic upgrade head

# Generate a new migration (after model changes)
alembic revision --autogenerate -m "description_of_changes"

# Rollback one migration
alembic downgrade -1

# Rollback to a specific revision
alembic upgrade <revision_id>
```

**Docker environment:**

```bash
docker exec amazon-agent-backend alembic upgrade head
```

**Manual schema updates** (if not using Alembic):

```bash
# Re-run init.sql (tables use IF NOT EXISTS, so this is safe)
docker exec -i amazon-agent-postgres psql -U postgres -d amazon_agent < database/init.sql
```

---

## Quick Reference

| Action | Command |
|--------|---------|
| Start all services | `docker-compose up -d` |
| Stop all services | `docker-compose down` |
| View logs | `docker-compose logs -f` |
| Restart backend | `docker-compose restart backend` |
| Rebuild all | `docker-compose build --no-cache && docker-compose up -d` |
| Database shell | `docker exec -it amazon-agent-postgres psql -U postgres -d amazon_agent` |
| Redis shell | `docker exec -it amazon-agent-redis redis-cli` |
| Run migrations | `docker exec amazon-agent-backend alembic upgrade head` |
| Full backup | `pg_dump -U postgres amazon_agent \| gzip > backup.sql.gz` |
