from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.security import HTTPBearer

from src.database import Base, engine
from src.middelwares.auth import auth_middleware
from src.routes.auth import router as auth_router
from src.routes.documents import router as documents_router
from src.routes.conversations import router as conversations_router
from src.utils.logging import setup_logging, RequestLoggingMiddleware

setup_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)    
    yield  


app = FastAPI(
    title="PDF Question Answering Assistant",
    lifespan=lifespan
)

security = HTTPBearer(auto_error=False)

# Middlewares (RequestLoggingMiddleware is outer, auth_middleware is inner)
app.middleware("http")(auth_middleware)
app.add_middleware(RequestLoggingMiddleware)

app.include_router(auth_router)
app.include_router(documents_router, dependencies=[Depends(security)])
app.include_router(conversations_router, dependencies=[Depends(security)])