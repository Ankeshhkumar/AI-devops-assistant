from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.chat import router as chat_router
from prometheus_fastapi_instrumentator import Instrumentator
from routes.rag import router as rag_router
from routes.agents import router as agents_router

app = FastAPI()

app.add_middleware(
CORSMiddleware,
allow_origins=["*"],
allow_credentials=True,
allow_methods=["*"],
allow_headers=["*"],
)


app.include_router(chat_router)
app.include_router(rag_router)
app.include_router(agents_router)

Instrumentator().instrument(app).expose(app)

@app.get("/")
def home():
    return {"message": "AI DevOps Assistant Running 🚀"}


@app.get("/health/live")
def liveness():
    return {"status": "alive"}


@app.get("/health/ready")
def readiness():
    return {"status": "ready"}
