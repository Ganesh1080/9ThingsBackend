from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import connect_db, close_db
from routers import auth_router, users, dashboard, energy, residents, issues


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="9ine Things API",
    description="FastAPI + MongoDB backend for the 9ine Things IoT platform",
    version="2.0.0",
    lifespan=lifespan,
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
# Allow the Vite dev server exactly as Django cors-headers did
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── ROUTERS ──────────────────────────────────────────────────────────────────
app.include_router(auth_router.router)
app.include_router(users.router)
app.include_router(dashboard.router)
app.include_router(energy.router)
app.include_router(residents.router)
app.include_router(issues.router)


@app.get("/")
async def root():
    return {"status": "9ine Things FastAPI backend is running 🚀"}
