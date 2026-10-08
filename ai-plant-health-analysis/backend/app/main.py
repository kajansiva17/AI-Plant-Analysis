from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import cors_origins
from app.routers.plant import router as plant_router


app = FastAPI(title="AI Plant Health Analysis System")
app.add_middleware(CORSMiddleware, allow_origins=cors_origins(), allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
app.include_router(plant_router)


@app.get("/health")
def health():
    return {"status": "ok"}
