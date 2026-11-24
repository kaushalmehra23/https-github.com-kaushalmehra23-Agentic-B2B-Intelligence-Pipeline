from fastapi import FastAPI
from contextlib import asynccontextmanager
from logger import logging
from backend.services.routes import chat_endpoint, data_endpoints
from rag.vector_store.embeddings import EmbeddingManager
# from langserve import add_routes
from agentic.graph import create_graph
from db_scripts.db_connect import Base, engine
from backend.user import router

Base.metadata.create_all(bind=engine)

##--------- Mocking Graph -----------##

class FakeGraph:
    async def astream_events(self, state, config, version):
        yield {
            "event": "on_chain_start",
            "name": "final_report_node",
        }

        yield {
            "event": "on_chat_model_stream",
            "tags": ["final_report_node"],
            "data": {
                "chunk": type("Chunk", (), {"content": "Hello "})()
            },
        }

        yield {
            "event": "on_chat_model_stream",
            "tags": ["final_report_node"],
            "data": {
                "chunk": type("Chunk", (), {"content": "World"})()
            },
        }

##----------------------------------------------------------##

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    graph, checkpointer_cm = await create_graph()
    app.state.graph = graph
    # app.state.graph = FakeGraph()
    app.state.checkpointer_cm = checkpointer_cm
    try:
        app.state.embedding_manager = EmbeddingManager()
    except Exception as e:
        logging.error(f"Error while app startup: {e}")
        raise
    
    print("App started")
    
    
    
    yield  # <-- app runs here
    await checkpointer_cm.__aexit__(None, None, None)
    # shutdown logic
    print("Shutting down")

app = FastAPI(
    title="DB Query/Chat API",
    description="Query database through API and LLM",
    version="1.0",
    lifespan=lifespan
)


##--------- CORS Middleware ---------------##

from fastapi.middleware.cors import CORSMiddleware

origins = [
    "http://localhost:5173",   # Vite
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

##----------------------------------------------##



# Register routes
app.include_router(data_endpoints.router, prefix="/api", tags=["Query Database"])
app.include_router(chat_endpoint.router, prefix="/api", tags=["Chat"])
app.include_router(router.user_routes, prefix="/api", tags=["User"])
# add_routes(app=app, runnable=graph, path="/chat_agent")


@app.get("/")
def root():
    return {"message": "Query Database API is running"}

