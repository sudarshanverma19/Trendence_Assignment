"""
Main FastAPI application.
Entry point for the workflow engine API.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.api import routes_graph
from app.engine.workflow_engine import WorkflowEngine
from app.engine.tool_registry import tool_registry
from app.workflows import code_review_agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Workflow Engine API",
    description="A flexible workflow/graph engine for executing multi-step processes",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize workflow engine with tool registry
workflow_engine = WorkflowEngine(tool_registry)

# Initialize routes with workflow engine
routes_graph.init_workflow_engine(workflow_engine)

# Include routers
app.include_router(routes_graph.router)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Starting Workflow Engine API...")
    
    # Register sample workflow (Code Review Agent)
    try:
        code_review_graph = code_review_agent.create_code_review_graph()
        workflow_engine.create_graph(code_review_graph)
        logger.info(f"Registered Code Review workflow: {code_review_graph.graph_id}")
        logger.info(f"Tools registered: {tool_registry.list_tools()}")
    except Exception as e:
        logger.error(f"Error registering Code Review workflow: {str(e)}")
    
    logger.info("Workflow Engine API started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down Workflow Engine API...")


@app.get("/", tags=["root"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Workflow Engine API",
        "version": "1.0.0",
        "description": "A flexible workflow/graph engine for executing multi-step processes",
        "docs": "/docs",
        "endpoints": {
            "create_graph": "POST /graph/create",
            "run_graph": "POST /graph/run",
            "get_state": "GET /graph/state/{run_id}",
            "list_graphs": "GET /graph/list",
            "list_runs": "GET /graph/runs"
        }
    }


@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "graphs_count": len(workflow_engine.graphs),
        "runs_count": len(workflow_engine.runs),
        "tools_count": len(tool_registry.list_tools())
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
