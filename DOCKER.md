# 🐋 Docker Deployment Guide

## Quick Start

### Production Deployment

1. **Create environment file:**
   ```bash
   cp .env.example .env
   # Edit .env and set POSTGRES_PASSWORD
   ```

2. **Build and start services:**
   ```bash
   docker-compose up -d
   ```

3. **Run database migrations:**
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

4. **Access the application:**
   - Frontend: http://localhost
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Development Mode

1. **Start development environment:**
   ```bash
   docker-compose -f docker-compose.dev.yml up
   ```

2. **Development features:**
   - Hot reload for backend (Python changes auto-reload)
   - Hot reload for frontend (React changes auto-reload)
   - Source code mounted as volumes
   - Debug logging enabled

## Docker Commands

### Starting Services

```bash
# Start all services in background
docker-compose up -d

# Start specific service
docker-compose up -d backend

# Start with logs
docker-compose up

# Development mode
docker-compose -f docker-compose.dev.yml up
```

### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (⚠️ deletes database data)
docker-compose down -v
```

### Viewing Logs

```bash
# View all logs
docker-compose logs

# Follow logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend

# Last 100 lines
docker-compose logs --tail=100 backend
```

### Managing Services

```bash
# Restart a service
docker-compose restart backend

# Rebuild a service
docker-compose build backend
docker-compose up -d backend

# Rebuild without cache
docker-compose build --no-cache backend
```

### Database Operations

```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create new migration
docker-compose exec backend alembic revision --autogenerate -m "description"

# Access PostgreSQL shell
docker-compose exec postgres psql -U earth_intel_user -d earth_intel

# Backup database
docker-compose exec postgres pg_dump -U earth_intel_user earth_intel > backup.sql

# Restore database
docker-compose exec -T postgres psql -U earth_intel_user earth_intel < backup.sql
```

### Running Commands in Containers

```bash
# Execute command in backend container
docker-compose exec backend python -c "print('Hello')"

# Run pytest
docker-compose exec backend pytest

# Access backend shell
docker-compose exec backend /bin/bash

# Access frontend shell
docker-compose exec frontend /bin/sh
```

## Service Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Docker Host                       │
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Frontend   │  │   Backend    │  │  PostgreSQL  │  │
│  │              │  │              │  │              │  │
│  │  nginx:80    │─→│  Python:8000 │─→│  Postgres    │  │
│  │              │  │              │  │   :5432      │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
│         ↑                 ↑                   ↑         │
│         │                 │                   │         │
│    Port 80           Port 8000          Port 5432      │
└─────────────────────────────────────────────────────────┘
```

## Container Details

### Frontend Container
- **Base Image:** nginx:alpine
- **Build:** Multi-stage (Node.js build → nginx serve)
- **Port:** 80
- **Size:** ~25 MB
- **Features:**
  - Optimized production build
  - Gzip compression
  - Security headers
  - SPA routing support

### Backend Container
- **Base Image:** python:3.13-slim
- **Build:** Multi-stage (builder → production)
- **Port:** 8000
- **Size:** ~300 MB
- **Features:**
  - Non-root user
  - Health checks
  - Uvicorn ASGI server
  - Auto database connection pooling

### PostgreSQL Container
- **Base Image:** postgres:16-alpine
- **Port:** 5432
- **Volume:** Persistent data storage
- **Features:**
  - Health checks
  - Automatic backups (configure separately)

## Health Checks

All services include health checks:

```bash
# Check service health
docker-compose ps

# View health status
docker inspect earth-intel-backend | grep -A 10 Health
```

## Environment Variables

### Backend Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | (auto) | PostgreSQL connection string |
| `BACKEND_HOST` | `0.0.0.0` | Server bind address |
| `BACKEND_PORT` | `8000` | Server port |
| `USGS_POLL_INTERVAL` | `10` | Seconds between USGS polls |
| `LOG_LEVEL` | `INFO` | Logging level |

### Frontend Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_WS_URL` | `ws://localhost:8000/ws` | WebSocket endpoint |

### Database Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_DB` | `earth_intel` | Database name |
| `POSTGRES_USER` | `earth_intel_user` | Database user |
| `POSTGRES_PASSWORD` | (required) | Database password |

## Production Considerations

### Security

1. **Change default passwords:**
   ```bash
   # Generate secure password
   openssl rand -base64 32
   ```

2. **Use secrets management:**
   - Docker Swarm secrets
   - Kubernetes secrets
   - External secret managers

3. **Network isolation:**
   - Backend and database in private network
   - Only expose necessary ports

### Performance

1. **Resource limits:**
   ```yaml
   services:
     backend:
       deploy:
         resources:
           limits:
             cpus: '1'
             memory: 512M
   ```

2. **Scaling:**
   ```bash
   # Scale backend instances
   docker-compose up -d --scale backend=3
   ```

3. **Monitoring:**
   - Add Prometheus metrics
   - Use Docker stats
   - Implement log aggregation

### Backups

1. **Database backups:**
   ```bash
   # Automated backup script
   docker-compose exec postgres pg_dump -U earth_intel_user earth_intel | \
     gzip > backup_$(date +%Y%m%d_%H%M%S).sql.gz
   ```

2. **Volume backups:**
   ```bash
   docker run --rm -v earth-intel-postgres-data:/data -v $(pwd):/backup \
     alpine tar czf /backup/postgres-backup.tar.gz /data
   ```

## Troubleshooting

### Service Won't Start

```bash
# Check logs
docker-compose logs backend

# Check service status
docker-compose ps

# Rebuild from scratch
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

### Database Connection Issues

```bash
# Check database is healthy
docker-compose exec postgres pg_isready -U earth_intel_user

# Check connection from backend
docker-compose exec backend python -c \
  "from app.db.session import engine; engine.connect()"

# Check environment variables
docker-compose exec backend env | grep DATABASE
```

### Frontend Can't Connect to Backend

1. Check backend is running and healthy
2. Verify WebSocket URL in frontend environment
3. Check browser console for CORS errors
4. Ensure ports are correctly mapped

### Container Keeps Restarting

```bash
# View container logs
docker logs earth-intel-backend

# Check health check status
docker inspect earth-intel-backend | grep -A 10 Health

# Debug inside container
docker-compose run --rm backend /bin/bash
```

## Cleanup

```bash
# Stop and remove containers
docker-compose down

# Remove volumes (⚠️ deletes data)
docker-compose down -v

# Remove images
docker-compose down --rmi all

# Full cleanup
docker system prune -a --volumes
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Build and Push Docker Images

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Build images
        run: docker-compose build
      
      - name: Run tests
        run: |
          docker-compose up -d
          docker-compose exec -T backend pytest
      
      - name: Push to registry
        run: |
          docker-compose push
```

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FastAPI Docker Guide](https://fastapi.tiangolo.com/deployment/docker/)
- [React Docker Best Practices](https://www.docker.com/blog/9-tips-for-containerizing-your-node-js-application/)
