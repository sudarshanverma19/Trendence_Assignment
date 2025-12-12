"""
FastAPI routes for workflow graph management.
Provides endpoints for creating and running workflow graphs.
"""
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any
import uuid
import logging

from app.models.graph_models import (
    Graph, CreateGraphRequest, RunGraphRequest, RunGraphResponse, WorkflowRun
)
from app.engine.workflow_engine import WorkflowEngine
from app.engine.tool_registry import tool_registry

logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(prefix="/graph", tags=["graph"])

# Initialize workflow engine (will be set by main.py)
workflow_engine: WorkflowEngine = None


def init_workflow_engine(engine: WorkflowEngine):
    """Initialize the workflow engine for this router."""
    global workflow_engine
    workflow_engine = engine


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_graph(request: CreateGraphRequest) -> Dict[str, Any]:
    """
    Create a new workflow graph.
    
    Args:
        request: Graph creation request with nodes, edges, and configuration
        
    Returns:
        Dictionary with graph_id and confirmation message
        
    Raises:
        HTTPException: If graph creation fails
    """
    try:
        # Generate unique graph ID
        graph_id = str(uuid.uuid4())
        
        # Create graph object
        graph = Graph(
            graph_id=graph_id,
            name=request.name,
            description=request.description,
            nodes=request.nodes,
            edges=request.edges,
            start_node=request.start_node
        )
        
        # Validate graph structure
        _validate_graph(graph)
        
        # Store graph in engine
        workflow_engine.create_graph(graph)
        
        logger.info(f"Created graph: {graph_id}")
        
        return {
            "graph_id": graph_id,
            "message": f"Graph '{request.name}' created successfully",
            "nodes_count": len(request.nodes),
            "edges_count": len(request.edges)
        }
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating graph: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create graph: {str(e)}"
        )


@router.post("/run", status_code=status.HTTP_200_OK)
async def run_graph(request: RunGraphRequest) -> RunGraphResponse:
    """
    Execute a workflow graph with initial state.
    
    Args:
        request: Run request with graph_id and initial_state
        
    Returns:
        RunGraphResponse with execution results
        
    Raises:
        HTTPException: If graph not found or execution fails
    """
    try:
        # Check if graph exists
        graph = workflow_engine.get_graph(request.graph_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Graph '{request.graph_id}' not found"
            )
        
        logger.info(f"Running graph: {request.graph_id}")
        
        # Run the workflow
        run = workflow_engine.run_graph(request.graph_id, request.initial_state)
        
        # Prepare response
        response = RunGraphResponse(
            run_id=run.run_id,
            graph_id=run.graph_id,
            status=run.status,
            final_state=run.final_state or run.current_state,
            execution_log=run.execution_log,
            error=run.error
        )
        
        logger.info(f"Graph execution completed: {run.run_id}")
        
        return response
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error running graph: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to run graph: {str(e)}"
        )


@router.get("/state/{run_id}", status_code=status.HTTP_200_OK)
async def get_workflow_state(run_id: str) -> Dict[str, Any]:
    """
    Get the current state of a workflow run.
    
    Args:
        run_id: Unique identifier for the workflow run
        
    Returns:
        Dictionary with run information and current state
        
    Raises:
        HTTPException: If run_id not found
    """
    try:
        # Get the workflow run
        run = workflow_engine.get_run(run_id)
        
        if not run:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow run '{run_id}' not found"
            )
        
        # Prepare response
        response = {
            "run_id": run.run_id,
            "graph_id": run.graph_id,
            "status": run.status,
            "current_state": run.current_state,
            "initial_state": run.initial_state,
            "execution_steps": len(run.execution_log),
            "error": run.error
        }
        
        # Add final state if completed
        if run.status == "completed":
            response["final_state"] = run.final_state
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving workflow state: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve workflow state: {str(e)}"
        )


@router.get("/list", status_code=status.HTTP_200_OK)
async def list_graphs() -> Dict[str, Any]:
    """
    List all available graphs.
    
    Returns:
        Dictionary with list of graphs
    """
    try:
        graphs = []
        for graph_id, graph in workflow_engine.graphs.items():
            graphs.append({
                "graph_id": graph_id,
                "name": graph.name,
                "description": graph.description,
                "nodes_count": len(graph.nodes),
                "edges_count": len(graph.edges),
                "start_node": graph.start_node
            })
        
        return {
            "graphs": graphs,
            "total": len(graphs)
        }
        
    except Exception as e:
        logger.error(f"Error listing graphs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list graphs: {str(e)}"
        )


@router.get("/runs", status_code=status.HTTP_200_OK)
async def list_runs() -> Dict[str, Any]:
    """
    List all workflow runs.
    
    Returns:
        Dictionary with list of runs
    """
    try:
        runs = []
        for run_id, run in workflow_engine.runs.items():
            runs.append({
                "run_id": run_id,
                "graph_id": run.graph_id,
                "status": run.status,
                "execution_steps": len(run.execution_log),
                "error": run.error
            })
        
        return {
            "runs": runs,
            "total": len(runs)
        }
        
    except Exception as e:
        logger.error(f"Error listing runs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list runs: {str(e)}"
        )


def _validate_graph(graph: Graph):
    """
    Validate graph structure.
    
    Args:
        graph: Graph to validate
        
    Raises:
        ValueError: If graph structure is invalid
    """
    # Check if start node exists
    node_ids = {node.id for node in graph.nodes}
    if graph.start_node not in node_ids:
        raise ValueError(f"Start node '{graph.start_node}' not found in graph nodes")
    
    # Check if all edge nodes exist
    for edge in graph.edges:
        if edge.from_node not in node_ids:
            raise ValueError(f"Edge source '{edge.from_node}' not found in graph nodes")
        if edge.to_node not in node_ids:
            raise ValueError(f"Edge target '{edge.to_node}' not found in graph nodes")
    
    # Check if all tools are registered
    for node in graph.nodes:
        if not tool_registry.has(node.tool_name):
            raise ValueError(f"Tool '{node.tool_name}' not found in registry")
