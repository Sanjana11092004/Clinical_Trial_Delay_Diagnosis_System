# Deployment Guide

This document provides instructions for deploying the Clinical Trial Delay Diagnosis System in a production environment.

## 1. Backend Deployment (FastAPI)

### Prerequisites
- Python 3.10+
- A production-grade server (Ubuntu/Linux recommended)
- Gunicorn (for managing Uvicorn workers)

### Setup Instructions
1. **Clone the repository and enter the backend directory**:
   ```bash
   git clone <repository_url>
   cd Clinical_Trial_Delay/backend
   ```
2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure Environment Variables**:
   Create a `.env` file in the `backend/` directory:
   ```env
   GROQ_API_KEY=your_production_key_here
   GROQ_MODEL=llama-3.3-70b-versatile
   FRONTEND_URL=https://your-production-domain.com
   ```

### Running the Server
In production, do not use `uvicorn --reload`. Instead, use Gunicorn with Uvicorn workers to handle multiple concurrent requests:
```bash
gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```
*(Recommendation: Run this process using a systemd service or containerize it via Docker).*

## 2. Frontend Deployment (React + Vite)

### Prerequisites
- Node.js 18+
- Nginx or a static hosting provider (Vercel, Netlify, AWS S3)

### Setup Instructions
1. **Enter the frontend directory**:
   ```bash
   cd ../frontend
   ```
2. **Install dependencies**:
   ```bash
   npm install
   ```
3. **Configure Environment Variables**:
   Create a `.env` file in the `frontend/` directory pointing to your production backend URL:
   ```env
   VITE_API_BASE_URL=https://api.your-production-domain.com/api/v1
   ```
4. **Build for Production**:
   ```bash
   npm run build
   ```
   This command will run `tsc -b && vite build`. It will generate a highly optimized, minified `dist/` folder containing the static HTML/CSS/JS files.

### Deployment Options
- **Vercel / Netlify**: Simply link your GitHub repository, specify the root directory as `frontend`, and set the build command to `npm run build`.
- **Nginx (Self-Hosted)**: Copy the contents of the `dist/` folder to `/var/www/html/` and configure Nginx to route all traffic to `index.html` (for React Router to handle client-side routing).

### Example Nginx Configuration for Frontend
```nginx
server {
    listen 80;
    server_name your-production-domain.com;
    root /var/www/html/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

## 3. General Deployment Recommendations
- **HTTPS**: Always use HTTPS in production. Provision SSL certificates using Let's Encrypt / Certbot.
- **Docker**: For highly reproducible deployments, wrap both the frontend and backend in Docker containers using `Dockerfile` and orchestrate them using `docker-compose.yml`.
- **Reverse Proxy**: Place the FastAPI backend behind an Nginx reverse proxy to handle HTTPS termination and load balancing.
