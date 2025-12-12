"""
Workflow Engine for executing graphs.
Handles node execution, branching, looping, and state management.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import logging

from app.models.graph_models import (
    Graph, Node, Edge, WorkflowRun, ExecutionLogEntry, NodeType
)
from app.engine.tool_registry import ToolRegistry

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """Engine for executing workflow graphs."""
    
    def __init__(self, tool_registry: ToolRegistry):
        """
        Initialize the workflow engine.
        
        Args:
            tool_registry: Tool registry for executing node functions
        """
        self.tool_registry = tool_registry
        self.graphs: Dict[str, Graph] = {}
        self.runs: Dict[str, WorkflowRun] = {}
    
    def create_graph(self, graph: Graph) -> str:
        """
        Store a graph definition.
        
        Args:
            graph: Graph to store
            
        Returns:
            Graph ID
        """
        self.graphs[graph.graph_id] = graph
        logger.info(f"Created graph: {graph.graph_id} - {graph.name}")
        return graph.graph_id
    
    def get_graph(self, graph_id: str) -> Optional[Graph]:
        """Get a graph by ID."""
        return self.graphs.get(graph_id)
    
    def run_graph(self, graph_id: str, initial_state: Dict[str, Any]) -> WorkflowRun:
        """
        Execute a workflow graph.
        
        Args:
            graph_id: ID of the graph to execute
            initial_state: Initial state for the workflow
            
        Returns:
            WorkflowRun with execution results
        """
        graph = self.get_graph(graph_id)
        if not graph:
            raise ValueError(f"Graph '{graph_id}' not found")
        
        # Create a new run
        run_id = str(uuid.uuid4())
        run = WorkflowRun(
            run_id=run_id,
            graph_id=graph_id,
            status="running",
            initial_state=initial_state.copy(),
            current_state=initial_state.copy(),
            execution_log=[]
        )
        
        self.runs[run_id] = run
        
        try:
            # Execute the graph
            self._execute_graph(run, graph)
            run.status = "completed"
            run.final_state = run.current_state.copy()
            logger.info(f"Run {run_id} completed successfully")
            
        except Exception as e:
            run.status = "failed"
            run.error = str(e)
            logger.error(f"Run {run_id} failed: {str(e)}")
            raise
        
        return run
    
    def get_run(self, run_id: str) -> Optional[WorkflowRun]:
        """Get a workflow run by ID."""
        return self.runs.get(run_id)
    
    def _execute_graph(self, run: WorkflowRun, graph: Graph):
        """
        Execute the graph starting from start_node.
        
        Args:
            run: Current workflow run
            graph: Graph to execute
        """
        current_node_id = graph.start_node
        step = 0
        max_steps = 1000  # Safety limit
        
        while current_node_id and step < max_steps:
            step += 1
            node = self._get_node(graph, current_node_id)
            
            if not node:
                raise ValueError(f"Node '{current_node_id}' not found in graph")
            
            logger.info(f"Executing node: {node.id} ({node.name})")
            
            # Handle different node types
            if node.node_type == NodeType.LOOP:
                current_node_id = self._execute_loop_node(run, graph, node, step)
            else:
                current_node_id = self._execute_standard_node(run, graph, node, step)
        
        if step >= max_steps:
            raise RuntimeError(f"Maximum steps ({max_steps}) exceeded. Possible infinite loop.")
    
    def _execute_standard_node(
        self, 
        run: WorkflowRun, 
        graph: Graph, 
        node: Node, 
        step: int
    ) -> Optional[str]:
        """
        Execute a standard or conditional node.
        
        Args:
            run: Current workflow run
            graph: Graph being executed
            node: Node to execute
            step: Current step number
            
        Returns:
            Next node ID or None if workflow ends
        """
        # Execute the tool
        run.current_state = self.tool_registry.call(node.tool_name, run.current_state)
        
        # Log execution
        log_entry = ExecutionLogEntry(
            step=step,
            node_id=node.id,
            node_name=node.name,
            tool_name=node.tool_name,
            timestamp=datetime.utcnow().isoformat(),
            state_snapshot=run.current_state.copy()
        )
        run.execution_log.append(log_entry)
        
        # Determine next node
        if node.node_type == NodeType.CONDITIONAL:
            return self._evaluate_conditional_edges(graph, node, run.current_state)
        else:
            return self._get_next_node(graph, node.id)
    
    def _execute_loop_node(
        self, 
        run: WorkflowRun, 
        graph: Graph, 
        node: Node, 
        step: int
    ) -> Optional[str]:
        """
        Execute a loop node (repeats until condition is met).
        
        Args:
            run: Current workflow run
            graph: Graph being executed
            node: Loop node to execute
            step: Current step number
            
        Returns:
            Next node ID or None if workflow ends
        """
        iteration = 0
        max_iterations = node.max_iterations or 10
        
        while iteration < max_iterations:
            iteration += 1
            
            # Execute the tool
            run.current_state = self.tool_registry.call(node.tool_name, run.current_state)
            
            # Log execution
            log_entry = ExecutionLogEntry(
                step=step,
                node_id=node.id,
                node_name=node.name,
                tool_name=node.tool_name,
                timestamp=datetime.utcnow().isoformat(),
                state_snapshot=run.current_state.copy(),
                iteration=iteration
            )
            run.execution_log.append(log_entry)
            
            # Check loop condition
            if node.loop_condition:
                should_continue = self._evaluate_condition(node.loop_condition, run.current_state)
                if not should_continue:
                    logger.info(f"Loop condition met after {iteration} iterations")
                    break
            else:
                # No condition means run once
                break
        
        if iteration >= max_iterations:
            logger.warning(f"Loop reached maximum iterations ({max_iterations})")
        
        # Move to next node after loop completes
        return self._get_next_node(graph, node.id)
    
    def _evaluate_conditional_edges(
        self, 
        graph: Graph, 
        node: Node, 
        state: Dict[str, Any]
    ) -> Optional[str]:
        """
        Evaluate conditional edges and return the next node.
        
        Args:
            graph: Current graph
            node: Current node
            state: Current state
            
        Returns:
            Next node ID or None
        """
        edges = [e for e in graph.edges if e.from_node == node.id]
        
        for edge in edges:
            if edge.condition:
                if self._evaluate_condition(edge.condition, state):
                    logger.info(f"Condition '{edge.condition}' evaluated to True")
                    return edge.to_node
            else:
                # Default edge (no condition)
                return edge.to_node
        
        return None
    
    def _evaluate_condition(self, condition: str, state: Dict[str, Any]) -> bool:
        """
        Evaluate a condition string against the state.
        
        Args:
            condition: Condition string (e.g., "quality_score >= 70")
            state: Current state
            
        Returns:
            Boolean result of condition evaluation
        """
        try:
            # Simple evaluation using eval with restricted namespace
            # In production, use a safer expression evaluator
            result = eval(condition, {"__builtins__": {}}, state)
            return bool(result)
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition}': {str(e)}")
            return False
    
    def _get_node(self, graph: Graph, node_id: str) -> Optional[Node]:
        """Get a node from the graph by ID."""
        for node in graph.nodes:
            if node.id == node_id:
                return node
        return None
    
    def _get_next_node(self, graph: Graph, current_node_id: str) -> Optional[str]:
        """
        Get the next node ID from edges.
        
        Args:
            graph: Current graph
            current_node_id: Current node ID
            
        Returns:
            Next node ID or None if no outgoing edges
        """
        for edge in graph.edges:
            if edge.from_node == current_node_id and not edge.condition:
                return edge.to_node
        return None
