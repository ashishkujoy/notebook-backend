from contextlib import asynccontextmanager

from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorGridFSBucket

from app.api.chats import router as chats_router
from app.api.files import router as files_router
from app.api.health import router as health_router
from app.api.projects import router as projects_router
from app.api.prompts import router as prompts_router
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncIOMotorClient(settings.mongodb_uri)
    app.state.db = client[settings.mongodb_db_name]
    app.state.gridfs_bucket = AsyncIOMotorGridFSBucket(app.state.db)
    yield
    client.close()


app = FastAPI(lifespan=lifespan)

app.include_router(health_router)
app.include_router(projects_router)
app.include_router(files_router)
app.include_router(prompts_router)
app.include_router(chats_router)
