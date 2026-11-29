from fastapi import FastAPI
from app.api.routes import router
from app.db import init_db

app = FastAPI(title="Multi-Agent AI Support System", description="Persistent, authenticated LangGraph support assistant with RAG and evaluation tooling.", version="2.0.0")
app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def root():
    return {"name": "Multi-Agent AI Support System", "status": "running", "version": "2.0.0", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "healthy"}
