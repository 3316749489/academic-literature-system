from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.sqlite import init_sqlite
from app.api.routes import literature, rag, settings_api, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_sqlite()
    yield


app = FastAPI(
    title="Academic Literature System",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(literature.router, prefix="/api/literature", tags=["literature"])
app.include_router(rag.router, prefix="/api/rag", tags=["rag"])
app.include_router(settings_api.router, prefix="/api/settings", tags=["settings"])
app.include_router(search.router, prefix="/api/search", tags=["search"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
