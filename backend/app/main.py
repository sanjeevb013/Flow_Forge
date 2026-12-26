import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.llm.factory import get_llm
from app.rag.ingest import reindex_stale_documents
from app.services.seed import seed_demo_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Building the model client here makes a bad provider setting stop the server at start, not on the first run.
    get_llm()
    init_db()
    if settings.seed_demo_data:
        with SessionLocal() as db:
            seed_demo_data(db)
    # Embedding can take a while, so it must not hold up server start.
    threading.Thread(target=reindex_stale_documents, daemon=True).start()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Visual builder and execution engine for LLM workflows with RAG and guardrails.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)
