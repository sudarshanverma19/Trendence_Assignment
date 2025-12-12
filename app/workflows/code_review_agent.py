"""
Code Review Mini-Agent Workflow.
Implements a complete code review workflow with iterative quality improvement.
"""
import re
from typing import Dict, Any, List
import uuid

from app.engine.tool_registry import tool_registry
from app.models.graph_models import Graph, Node, Edge, NodeType


# ============================================================================
# TOOL FUNCTIONS (Rule-based code review logic)
# ============================================================================

@tool_registry.register_decorator("extract_functions")
def extract_functions(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract functions from the code.
    Simple regex-based extraction for Python code.
    """
    code = state.get("code", "")
    language = state.get("language", "python")
    
    functions = []
    
    if language == "python":
        # Extract Python functions using regex
        pattern = r'def\s+(\w+)\s*\([^)]*\):'
        matches = re.finditer(pattern, code)
        
        for match in matches:
            func_name = match.group(1)
            start_pos = match.start()
            
            # Count lines before this function
            lines_before = code[:start_pos].count('\n')
            
            # Try to find the end of the function (simple heuristic)
            remaining_code = code[start_pos:]
            lines = remaining_code.split('\n')
            
            # Find function body (indented lines)
            func_lines = [lines[0]]  # Include def line
            base_indent = len(lines[1]) - len(lines[1].lstrip()) if len(lines) > 1 else 0
            
            for i in range(1, len(lines)):
                line = lines[i]
                if line.strip() == "":
                    func_lines.append(line)
                    continue
                
                indent = len(line) - len(line.lstrip())
                if indent > 0:
                    func_lines.append(line)
                else:
                    break
            
            func_body = '\n'.join(func_lines)
            line_count = len(func_lines)
            
            functions.append({
                "name": func_name,
                "line_start": lines_before + 1,
                "line_count": line_count,
                "body": func_body
            })
    
    state["functions"] = functions
    state["functions_extracted"] = True
    
    return state


@tool_registry.register_decorator("check_complexity")
def check_complexity(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate code complexity score based on various metrics.
    Higher score = more complex (0-100 scale).
    """
    code = state.get("code", "")
    functions = state.get("functions", [])
    
    complexity_score = 0
    
    # Metric 1: Lines of code
    lines = [l for l in code.split('\n') if l.strip()]
    loc = len(lines)
    complexity_score += min(loc // 10, 30)  # Max 30 points
    
    # Metric 2: Number of functions
    func_count = len(functions)
    if func_count == 0:
        complexity_score += 10  # No functions is also complex
    else:
        complexity_score += min(func_count * 5, 20)  # Max 20 points
    
    # Metric 3: Nesting depth (count indentation levels)
    max_indent = 0
    for line in lines:
        if line.strip():
            indent = (len(line) - len(line.lstrip())) // 4
            max_indent = max(max_indent, indent)
    complexity_score += min(max_indent * 5, 20)  # Max 20 points
    
    # Metric 4: Control flow statements
    control_keywords = ['if', 'for', 'while', 'try', 'except', 'with']
    control_count = sum(code.count(f' {kw} ') + code.count(f'\n{kw} ') for kw in control_keywords)
    complexity_score += min(control_count * 2, 30)  # Max 30 points
    
    state["complexity_score"] = min(complexity_score, 100)
    state["complexity_checked"] = True
    
    return state


@tool_registry.register_decorator("detect_basic_issues")
def detect_basic_issues(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Detect basic code issues using rule-based checks.
    """
    code = state.get("code", "")
    functions = state.get("functions", [])
    issues = []
    
    # Issue 1: No docstrings
    for func in functions:
        func_body = func.get("body", "")
        if '"""' not in func_body and "'''" not in func_body:
            issues.append(f"Function '{func['name']}' lacks a docstring")
    
    # Issue 2: Long functions (>50 lines)
    for func in functions:
        if func.get("line_count", 0) > 50:
            issues.append(f"Function '{func['name']}' is too long ({func['line_count']} lines)")
    
    # Issue 3: Generic exception handling
    if "except:" in code or "except Exception:" in code:
        issues.append("Using bare except or generic Exception catching")
    
    # Issue 4: Magic numbers
    magic_numbers = re.findall(r'\b\d{2,}\b', code)
    if len(magic_numbers) > 3:
        issues.append(f"Found {len(magic_numbers)} magic numbers - consider using named constants")
    
    # Issue 5: Long lines
    long_lines = [i+1 for i, line in enumerate(code.split('\n')) if len(line) > 100]
    if long_lines:
        issues.append(f"Found {len(long_lines)} lines exceeding 100 characters")
    
    # Issue 6: TODO/FIXME comments
    todos = code.count("TODO") + code.count("FIXME")
    if todos > 0:
        issues.append(f"Found {todos} TODO/FIXME comments")
    
    state["issues"] = issues
    state["issues_detected"] = True
    
    return state


@tool_registry.register_decorator("suggest_improvements")
def suggest_improvements(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate improvement suggestions based on detected issues and complexity.
    """
    issues = state.get("issues", [])
    complexity_score = state.get("complexity_score", 0)
    functions = state.get("functions", [])
    code = state.get("code", "")
    
    suggestions = []
    
    # Based on complexity
    if complexity_score > 70:
        suggestions.append("Consider breaking down complex logic into smaller functions")
        suggestions.append("Review nested control structures and simplify where possible")
    
    if complexity_score > 50:
        suggestions.append("Add inline comments for complex sections")
    
    # Based on issues
    if any("docstring" in issue for issue in issues):
        suggestions.append("Add comprehensive docstrings to all functions following PEP 257")
    
    if any("too long" in issue for issue in issues):
        suggestions.append("Refactor long functions using the Single Responsibility Principle")
    
    if any("except" in issue for issue in issues):
        suggestions.append("Use specific exception types and add proper error handling")
    
    if any("magic numbers" in issue for issue in issues):
        suggestions.append("Extract magic numbers into named constants at module level")
    
    if any("100 characters" in issue for issue in issues):
        suggestions.append("Break long lines following PEP 8 (max 79-88 characters)")
    
    # General suggestions
    if len(functions) == 0:
        suggestions.append("Consider organizing code into functions for better modularity")
    
    if "import" not in code:
        suggestions.append("Consider using standard library modules where appropriate")
    
    # Type hints check
    if "def " in code and "->" not in code:
        suggestions.append("Add type hints to function signatures for better code clarity")
    
    state["suggestions"] = suggestions
    state["suggestions_generated"] = True
    
    return state


@tool_registry.register_decorator("calculate_quality_score")
def calculate_quality_score(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate overall quality score and update loop control.
    Quality score is inverse of issues and complexity.
    """
    complexity_score = state.get("complexity_score", 0)
    issues_count = len(state.get("issues", []))
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 5)
    quality_threshold = state.get("quality_threshold", 70)
    
    # Calculate quality score (0-100, higher is better)
    # Start with 100 and deduct points
    quality_score = 100
    
    # Deduct for complexity
    quality_score -= int(complexity_score * 0.3)  # Max -30 points
    
    # Deduct for issues
    quality_score -= min(issues_count * 5, 40)  # Max -40 points
    
    # Ensure in range
    quality_score = max(0, min(100, quality_score))
    
    state["quality_score"] = quality_score
    state["iteration"] = iteration + 1
    
    # Check if we should continue
    if quality_score >= quality_threshold:
        state["review_complete"] = True
    elif state["iteration"] >= max_iterations:
        state["review_complete"] = True
    
    return state


# ============================================================================
# GRAPH DEFINITION
# ============================================================================

def create_code_review_graph() -> Graph:
    """
    Create the code review workflow graph.
    
    Workflow:
    1. extract_functions
    2. check_complexity
    3. detect_basic_issues
    4. suggest_improvements
    5. calculate_quality_score (loop until quality_score >= threshold or max iterations)
    """
    graph_id = str(uuid.uuid4())
    
    nodes = [
        Node(
            id="extract_functions",
            name="Extract Functions",
            tool_name="extract_functions",
            node_type=NodeType.STANDARD
        ),
        Node(
            id="check_complexity",
            name="Check Complexity",
            tool_name="check_complexity",
            node_type=NodeType.STANDARD
        ),
        Node(
            id="detect_issues",
            name="Detect Basic Issues",
            tool_name="detect_basic_issues",
            node_type=NodeType.STANDARD
        ),
        Node(
            id="suggest_improvements",
            name="Suggest Improvements",
            tool_name="suggest_improvements",
            node_type=NodeType.STANDARD
        ),
        Node(
            id="calculate_quality",
            name="Calculate Quality Score",
            tool_name="calculate_quality_score",
            node_type=NodeType.LOOP,
            loop_condition="not review_complete",
            max_iterations=5
        )
    ]
    
    edges = [
        Edge(from_node="extract_functions", to_node="check_complexity"),
        Edge(from_node="check_complexity", to_node="detect_issues"),
        Edge(from_node="detect_issues", to_node="suggest_improvements"),
        Edge(from_node="suggest_improvements", to_node="calculate_quality"),
        # Loop back from calculate_quality to check_complexity
        # This is handled by the LOOP node type internally
    ]
    
    graph = Graph(
        graph_id=graph_id,
        name="Code Review Mini-Agent",
        description="Analyzes code quality and suggests improvements iteratively",
        nodes=nodes,
        edges=edges,
        start_node="extract_functions"
    )
    
    return graph
