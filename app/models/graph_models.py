"""
Graph models for workflow engine.
Defines the structure of nodes, edges, graphs, and execution logs.
"""
from typing import Dict, List, Optional, Any, Callable
from pydantic import BaseModel, Field
from enum import Enum


class NodeType(str, Enum):
    """Type of node in the workflow."""
    STANDARD = "standard"
    CONDITIONAL = "conditional"
    LOOP = "loop"


class Edge(BaseModel):
    """Represents a connection between two nodes."""
    from_node: str = Field(..., description="Source node ID")
    to_node: str = Field(..., description="Target node ID")
    condition: Optional[str] = Field(None, description="Optional condition for branching")


class Node(BaseModel):
    """Represents a workflow node."""
    id: str = Field(..., description="Unique node identifier")
    name: str = Field(..., description="Human-readable node name")
    tool_name: str = Field(..., description="Tool/function to execute")
    node_type: NodeType = Field(NodeType.STANDARD, description="Type of node")
    loop_condition: Optional[str] = Field(None, description="Condition to continue looping")
    max_iterations: Optional[int] = Field(10, description="Maximum loop iterations")
    
    class Config:
        use_enum_values = True


class Graph(BaseModel):
    """Represents a complete workflow graph."""
    graph_id: str = Field(..., description="Unique graph identifier")
    name: str = Field(..., description="Graph name")
    description: Optional[str] = Field(None, description="Graph description")
    nodes: List[Node] = Field(..., description="List of nodes in the graph")
    edges: List[Edge] = Field(..., description="List of edges connecting nodes")
    start_node: str = Field(..., description="ID of the starting node")


class ExecutionLogEntry(BaseModel):
    """Single entry in the execution log."""
    step: int = Field(..., description="Step number")
    node_id: str = Field(..., description="Node that was executed")
    node_name: str = Field(..., description="Name of the executed node")
    tool_name: str = Field(..., description="Tool that was called")
    timestamp: str = Field(..., description="Execution timestamp")
    state_snapshot: Optional[Dict[str, Any]] = Field(None, description="State after execution")
    iteration: Optional[int] = Field(None, description="Loop iteration number if applicable")


class WorkflowRun(BaseModel):
    """Represents a single workflow execution run."""
    run_id: str = Field(..., description="Unique run identifier")
    graph_id: str = Field(..., description="Graph that was executed")
    status: str = Field("running", description="Run status: running, completed, failed")
    initial_state: Dict[str, Any] = Field(..., description="Initial state")
    current_state: Dict[str, Any] = Field(..., description="Current state")
    final_state: Optional[Dict[str, Any]] = Field(None, description="Final state")
    execution_log: List[ExecutionLogEntry] = Field(default_factory=list, description="Execution history")
    error: Optional[str] = Field(None, description="Error message if failed")


class CreateGraphRequest(BaseModel):
    """Request to create a new graph."""
    name: str = Field(..., description="Graph name")
    description: Optional[str] = Field(None, description="Graph description")
    nodes: List[Node]
    edges: List[Edge]
    start_node: str


class RunGraphRequest(BaseModel):
    """Request to run a graph."""
    graph_id: str = Field(..., description="Graph to execute")
    initial_state: Dict[str, Any] = Field(default_factory=dict, description="Initial state")


class RunGraphResponse(BaseModel):
    """Response after running a graph."""
    run_id: str
    graph_id: str
    status: str
    final_state: Dict[str, Any]
    execution_log: List[ExecutionLogEntry]
    error: Optional[str] = None
