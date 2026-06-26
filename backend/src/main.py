from contextlib import asynccontextmanager
from fastapi import FastAPI

from src.database import Base, engine
from src.middelwares.auth import auth_middleware
from src.routes.auth import router as auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)    
    yield  


app = FastAPI(
    title="PDF Question Answering Assistant",
    lifespan=lifespan
)

app.middleware("http")(auth_middleware)
app.include_router(auth_router)