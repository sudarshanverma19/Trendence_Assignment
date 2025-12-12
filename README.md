# Workflow Engine API

A dynamic workflow orchestration system implementing a graph-based execution model with FastAPI. This engine enables multi-step process automation with support for conditional logic, iterative execution, and centralized state management.

## Features

### Core Engine Capabilities
- **Node-based Workflow Execution**: Process tasks through interconnected nodes that execute Python functions
- **Shared State Management**: Maintain persistent state across workflow steps using dictionary structures or Pydantic models
- **Graph Structure**: Organize workflows using nodes representing operations and edges defining execution flow
- **Conditional Branching**: Direct execution paths dynamically based on state evaluation
- **Loop Support**: Enable iterative node execution with configurable termination conditions and iteration limits
- **Execution Logging**: Maintain comprehensive records of all workflow operations and state transitions
- **Tool Registry**: Centralize function management with a registry system for reusable operations

### API Endpoints
- `POST /graph/create` - Create a new workflow graph
- `POST /graph/run` - Execute a workflow with initial state
- `GET /graph/state/{run_id}` - Retrieve current state of a workflow run
- `GET /graph/list` - List all available graphs
- `GET /graph/runs` - List all workflow runs
- `GET /health` - Health check endpoint

### Sample Workflow: Code Review Mini-Agent
Demonstrates a practical code analysis workflow implementing:
1. **Function Extraction** - Parses Python source code to identify function definitions
2. **Complexity Analysis** - Evaluates code using various complexity indicators
3. **Issue Detection** - Identifies common code quality problems (absent documentation, excessive length, etc.)
4. **Improvement Recommendations** - Generates actionable suggestions based on analysis results
5. **Quality Assessment** - Computes a quality metric and iterates until target threshold achieved or iteration cap reached

Implemented entirely with deterministic rules without machine learning components.

## Project Structure

```
app/
├── main.py                          # FastAPI application entry point
├── api/
│   └── routes_graph.py             # Graph API endpoints
├── engine/
│   ├── workflow_engine.py          # Core workflow execution engine
│   └── tool_registry.py            # Tool registration and management
├── workflows/
│   └── code_review_agent.py        # Sample code review workflow
└── models/
    ├── graph_models.py             # Graph, Node, Edge models
    └── state_models.py             # Workflow state models
README.md                            # This file
```

## Installation & Setup

### Prerequisites
- Python 3.8+
- pip

### Install Dependencies

```powershell
pip install fastapi uvicorn pydantic
```

Or create a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install fastapi uvicorn pydantic
```

## Running the Application

### Start the server with uvicorn:

```powershell
cd "c:\Users\Sud\Desktop\Trendence"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Usage Examples

### 1. List Available Graphs

```powershell
curl http://localhost:8000/graph/list
```

The Code Review workflow is automatically registered on startup.

### 2. Run the Code Review Workflow

```powershell
$body = @{
    graph_id = "<GRAPH_ID_FROM_LIST>"
    initial_state = @{
        code = @"
def calculate_total(items):
    total = 0
    for item in items:
        if item > 0:
            total = total + item
    return total

def process_data(data):
    result = []
    for i in range(0, len(data)):
        if data[i] != None:
            result.append(data[i] * 100)
    return result
"@
        language = "python"
        quality_threshold = 70
        max_iterations = 5
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8000/graph/run" -Method Post -Body $body -ContentType "application/json"
```

### 3. Check Workflow State

```powershell
curl http://localhost:8000/graph/state/<RUN_ID>
```

### 4. Create a Custom Graph

```powershell
$customGraph = @{
    name = "My Custom Workflow"
    description = "A custom workflow example"
    nodes = @(
        @{
            id = "step1"
            name = "First Step"
            tool_name = "my_tool"
            node_type = "standard"
        }
    )
    edges = @(
        @{
            from_node = "step1"
            to_node = "step2"
        }
    )
    start_node = "step1"
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8000/graph/create" -Method Post -Body $customGraph -ContentType "application/json"
```

## How It Works

### Workflow Engine
The execution model operates through these steps:
1. Initialize at the designated `start_node`
2. Invoke the tool function mapped to the current node
3. Merge tool output into the shared state object
4. Traverse edges to identify the subsequent node
5. Apply conditional logic for routing decisions
6. Repeat specific nodes based on evaluation criteria
7. Record detailed logs for each operation

### Tool Registry
- Maintains a named catalog of Python callable functions
- Performs pre-execution validation to ensure tool availability
- Enables registration through Python decorators
- Functions accept state dictionaries as input and produce modified state as output

### State Management
- Workflow context flows between nodes in dictionary format
- Each node has read-write access to state attributes
- Historical state versions are preserved in execution records
- Type validation available through Pydantic model integration

### Loop Node Execution
Iterative nodes continue processing until one of these conditions occurs:
- The specified loop condition returns `False`, OR
- The iteration counter reaches its configured maximum (prevents infinite loops)

Example: `loop_condition="not review_complete"` will keep iterating while `review_complete` remains `False`

## API Request/Response Examples

### Create Graph Response
```json
{
  "graph_id": "abc-123-def",
  "message": "Graph 'My Workflow' created successfully",
  "nodes_count": 5,
  "edges_count": 4
}
```

### Run Graph Response
```json
{
  "run_id": "xyz-789-uvw",
  "graph_id": "abc-123-def",
  "status": "completed",
  "final_state": {
    "code": "...",
    "quality_score": 75,
    "issues": ["..."],
    "suggestions": ["..."]
  },
  "execution_log": [
    {
      "step": 1,
      "node_id": "extract_functions",
      "node_name": "Extract Functions",
      "tool_name": "extract_functions",
      "timestamp": "2025-12-12T10:30:00",
      "iteration": null
    }
  ]
}
```

## Code Review Workflow Details

### Metrics Calculated
- **Complexity Score** (0-100): Derived from lines of code, function quantity, nesting levels, and control structures
- **Quality Score** (0-100): Calculated inversely from complexity rating and detected problem count

### Issues Detected
- Absent function documentation
- Functions exceeding 50-line threshold
- Broad exception catching patterns
- Hardcoded numeric literals
- Code lines beyond 100-character width
- Unresolved TODO/FIXME markers

### Suggestions Generated
- Decompose complex algorithms into smaller units
- Document functions with detailed docstrings
- Split lengthy functions into focused components
- Implement targeted exception handling
- Define constants for literal values
- Incorporate type annotations
- Adhere to PEP 8 style conventions

## Future Improvements

### High Priority
1. **Persistent Storage**: Migrate from in-memory data structures to database systems (PostgreSQL, MongoDB)
2. **Authentication & Authorization**: Implement security layers using API keys, JWT tokens, or OAuth2 protocols
3. **Async Tool Execution**: Enable asynchronous operations with async/await patterns
4. **Parallel Node Execution**: Process independent nodes simultaneously for improved performance
5. **Error Recovery**: Implement retry mechanisms and alternative execution paths

### Medium Priority
6. **Webhook Notifications**: Dispatch events when workflows complete or encounter failures
7. **Scheduled Workflows**: Add time-based trigger mechanisms similar to cron jobs
8. **Workflow Templates**: Create library of reusable workflow patterns
9. **Visual Graph Editor**: Develop browser-based interface for workflow design
10. **Metrics Dashboard**: Build real-time analytics and monitoring interface

### Nice to Have
11. **Expression Language**: Secure condition evaluation system as `eval()` replacement
12. **Subgraph Support**: Enable workflow nesting and hierarchical composition
13. **Dynamic Tool Loading**: Runtime discovery and registration of plugin-based tools
14. **Version Control**: Track graph evolution with versioning and rollback features
15. **Workflow Marketplace**: Platform for sharing and discovering community-created workflows

### Security & Performance
16. **Rate Limiting**: Implement request throttling to prevent resource exhaustion
17. **Resource Limits**: Enforce memory and CPU boundaries for workflow execution
18. **Input Validation**: Strengthen data validation and sanitization processes
19. **Audit Logging**: Maintain detailed security event records
20. **Caching Layer**: Store and reuse results from repeated operations

## Testing

### Manual Testing
Use the interactive docs at http://localhost:8000/docs to test all endpoints.

### Example Test Workflow
```python
# Test with a simple code snippet
test_code = """
def hello():
    print("Hello, World!")
"""

# Expected: Low complexity, few issues, high quality score
```

## Troubleshooting

### Port Already in Use
```powershell
# Use a different port
uvicorn app.main:app --reload --port 8001
```

### Import Errors
```powershell
# Ensure you're in the correct directory
cd "c:\Users\Sud\Desktop\Trendence"

# Or add to PYTHONPATH
$env:PYTHONPATH = "c:\Users\Sud\Desktop\Trendence"
```

### Tool Not Found
Ensure tools are registered before creating graphs. Check startup logs for registration confirmation.

## Architecture Notes

### Clean Code Principles Applied
- **Separation of Concerns**: Distinct modules for API layer, execution engine, data models, and workflow definitions
- **Single Responsibility**: Classes designed with focused, singular objectives
- **Dependency Injection**: Tool registry injected into engine rather than hardcoded
- **Type Safety**: Validation enforced through Pydantic model schemas
- **Logging**: Structured logging implemented across all components
- **Error Handling**: Consistent exception management with appropriate HTTP response codes

### Design Patterns Used
- **Registry Pattern**: Centralized function management through tool registry
- **Strategy Pattern**: Polymorphic node execution based on node type
- **Builder Pattern**: Fluent graph assembly interface
- **Observer Pattern**: Event logging through execution observation

## License

This is a sample project for demonstration purposes.

## Contact

For questions or improvements, please refer to the project repository.

---

**Built with FastAPI, Pydantic, and Python 3.8+**
