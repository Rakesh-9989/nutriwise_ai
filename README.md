# NutriWise

Personalized Health and Nutrition Recommendation System built as a modular monolith with **React + Vite**, **FastAPI + PyMongo Async**, **MongoDB**, and **LangGraph**.

## Project Structure

```text
project/
├── frontend/       # React.js + Vite + Axios + React Router
├── backend/        # FastAPI + PyMongo Async + LangGraph
├── docs/           # Architecture, API, Database, and Testing docs
├── deployment/     # Docker Compose and deployment templates
├── .gitignore
└── README.md
```

## Quick Start

### 1. Database
Ensure MongoDB is running locally on `mongodb://localhost:27017/` (or configure `MONGODB_URI` in `backend/.env` for MongoDB Atlas, or start via `deployment/docker-compose.yml`).

### 2. Backend
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### 3. Frontend
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
App URL: `http://localhost:5173`

## Single-Server Cloud Deployment (Render All-in-One)

This repository includes [`render.yaml`](render.yaml) to deploy both the built React frontend (`frontend/dist`) and the FastAPI backend as a single Web Service on **Render**:

1. Push the latest commit to GitHub (`main`).
2. In Render, click **New + -> Blueprint** and select this GitHub repository (`render.yaml` is detected automatically).
3. Enter the required secret environment variables when prompted (`MONGODB_URI`, `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, and optional `OPENAI_API_KEY`).
4. Wait for the build and health check (`/health`) to succeed — NutriWise opens on one live `https://*.onrender.com` URL.

