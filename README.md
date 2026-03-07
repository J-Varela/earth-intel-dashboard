# 🌍 Earth Intel Dashboard

Real-time earthquake monitoring dashboard with WebSocket streaming, interactive maps, and heatmap visualization.

![Tech Stack](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=flat-square&logo=leaflet&logoColor=white)

## ✨ Features

- **Real-time Data Streaming** - WebSocket-based live updates from USGS earthquake feed
- **Heatmap Layer** - Magnitude-weighted density visualization
- **Live Feed** - Scrollable list of recent earthquakes with detailed information
- **Auto-deduplication** - Smart handling of duplicate events on both backend and frontend
- **Database Persistence** - PostgreSQL storage with Alembic migrations
- **Connection Management** - Configurable WebSocket connection limits to prevent resource exhaustion
- **Rate Limiting** - IP-based rate limiting to prevent abuse
- **Data Retention** - Automatic cleanup of old earthquake records with configurable retention period

## 🏗️ Architecture

**Backend:** Python + FastAPI + PostgreSQL + SQLAlchemy + Alembic  
**Frontend:** React + Vite + Tailwind CSS + Leaflet + leaflet.heat  
**Communication:** WebSocket for real-time bidirectional streaming

```
┌─────────────┐         ┌──────────────┐         ┌────────────┐
│    USGS     │ ───────>│   Backend    │<───────>│  Frontend  │
│  API Feed   │  HTTP   │   (FastAPI)  │  WS     │   (React)  │
└─────────────┘         └──────┬───────┘         └────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │  PostgreSQL  │
                        └──────────────┘
```

## 🚀 Quick Start

### Prerequisites

**Option 1: Native Setup**
- Python 3.13+
- Node.js 18+
- PostgreSQL 14+

**Option 2: Docker Setup (Recommended)**
- Docker 20.10+
- Docker Compose 2.0+

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\Activate.ps1  # Windows PowerShell
   # or
   source .venv/bin/activate    # macOS/Linux
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   Create a `.env` file in the `backend` directory:
   ```env
   DATABASE_URL=postgresql://user:password@localhost:5432/earth_intel
   BACKEND_HOST=0.0.0.0
   BACKEND_PORT=8000
   USGS_POLL_INTERVAL=10
   LOG_LEVEL=INFO
   ```

5. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

6. **Start the backend server:**
   ```bash
   python run.py
   # or with uvicorn directly:
   uvicorn src.app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

   Backend will be available at `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Configure environment:**
   Create a `.env` file in the `frontend` directory:
   ```env
   VITE_WS_URL=ws://localhost:8000/ws
   ```

4. **Start the development server:**
   ```bash
   npm run dev
   ```

   Frontend will be available at `http://localhost:5173`

## � Docker Deployment

The easiest way to run the entire stack is using Docker Compose:

### Quick Start with Docker

1. **Create environment file:**
   ```bash
   cp .env.example .env
   # Edit .env and set POSTGRES_PASSWORD
   ```

2. **Start all services:**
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

### Development Mode with Docker

```bash
# Start with hot reload enabled
docker-compose -f docker-compose.dev.yml up

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

📖 **For detailed Docker documentation, see [DOCKER.md](DOCKER.md)**

## �📡 API Endpoints

### HTTP

- `GET /health` - Health check endpoint
- `GET /docs` - Interactive API documentation (Swagger UI)

### WebSocket

- `WS /ws` - Real-time earthquake stream
  - **On connect:** Receives last 25 earthquakes
  - **On update:** Receives new earthquakes as they're detected
  - **Message format:**
    ```json
    {
      "type": "earthquakes:new",
      "items": [
        {
          "usgs_id": "us7000abc123",
          "magnitude": 5.2,
          "place": "10km SE of Los Angeles, CA",
          "time_ms": 1234567890000,
          "longitude": -118.2437,
          "latitude": 34.0522,
          "depth_km": 10.5
        }
      ]
    }
    ```

## 🛠️ Development

### Backend Structure

```
backend/
├── src/app/
│   ├── api/routes/      # API endpoint definitions
│   ├── core/            # Config, WebSocket manager
│   ├── db/              # Database session management
│   ├── models/          # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic (USGS fetching)
│   └── workers/         # Background tasks (stream loop)
├── alembic/             # Database migrations
└── run.py               # Entry point
```

### Frontend Structure

```
frontend/
├── src/
│   ├── components/      # React components
│   │   ├── EarthquakeMap.jsx
│   │   └── EarthquakeFeed.jsx
│   ├── App.jsx          # Main application
│   └── main.jsx         # Entry point
└── public/              # Static assets
```

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 🔧 Configuration

### Backend Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | (required) | PostgreSQL connection string |
| `BACKEND_HOST` | `0.0.0.0` | Server bind address |
| `BACKEND_PORT` | `8000` | Server port |
| `USGS_POLL_INTERVAL` | `10` | Seconds between USGS API polls |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Frontend Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_WS_URL` | `ws://localhost:8000/ws` | WebSocket endpoint URL |

## 📊 Data Source

Earthquake data is sourced from the [USGS Earthquake Catalog API](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php):
- Endpoint: `https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson`
- Updates: Every hour (polled every 10 seconds by default)
- Coverage: All earthquakes worldwide in the past hour

## 🐛 Troubleshooting

**Backend won't start:**
- Verify PostgreSQL is running and accessible
- Check DATABASE_URL format: `postgresql://user:password@host:port/database`
- Run `alembic upgrade head` to ensure migrations are applied

**Frontend can't connect:**
- Ensure backend is running on the expected port
- Check VITE_WS_URL matches the backend WebSocket endpoint
- Verify CORS is configured if running on different domains

**No earthquakes showing:**
- Check backend logs for USGS API errors
- Verify internet connectivity
- The USGS feed updates hourly, so there may be periods with no new data

## 📝 License

MIT

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a pull request.

---

Built with ❤️ using FastAPI, React, and real-time WebSocket streaming.
