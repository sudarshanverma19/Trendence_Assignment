"""
Test script for the Code Review workflow.
Run this after starting the server to test the workflow.
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

# Sample code to review
SAMPLE_CODE = """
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

def fetch_user(id):
    try:
        user = database.get(id)
        return user
    except:
        return None
"""


def test_health():
    """Test health endpoint."""
    print("\n=== Testing Health Endpoint ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200


def test_list_graphs():
    """Test listing graphs."""
    print("\n=== Testing List Graphs ===")
    response = requests.get(f"{BASE_URL}/graph/list")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if data["graphs"]:
        return data["graphs"][0]["graph_id"]
    return None


def test_run_code_review(graph_id):
    """Test running the code review workflow."""
    print("\n=== Testing Code Review Workflow ===")
    
    payload = {
        "graph_id": graph_id,
        "initial_state": {
            "code": SAMPLE_CODE,
            "language": "python",
            "quality_threshold": 70,
            "max_iterations": 5
        }
    }
    
    print(f"Running workflow with graph_id: {graph_id}")
    response = requests.post(
        f"{BASE_URL}/graph/run",
        json=payload
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    print(f"\n=== Workflow Results ===")
    print(f"Run ID: {data['run_id']}")
    print(f"Status: {data['status']}")
    
    if data.get('final_state'):
        final_state = data['final_state']
        print(f"\n=== Final State ===")
        print(f"Functions Found: {len(final_state.get('functions', []))}")
        print(f"Complexity Score: {final_state.get('complexity_score', 0)}")
        print(f"Quality Score: {final_state.get('quality_score', 0)}")
        print(f"Iterations: {final_state.get('iteration', 0)}")
        print(f"Review Complete: {final_state.get('review_complete', False)}")
        
        print(f"\n=== Issues Detected ({len(final_state.get('issues', []))}) ===")
        for issue in final_state.get('issues', []):
            print(f"  - {issue}")
        
        print(f"\n=== Suggestions ({len(final_state.get('suggestions', []))}) ===")
        for suggestion in final_state.get('suggestions', []):
            print(f"  - {suggestion}")
    
    print(f"\n=== Execution Log ({len(data['execution_log'])}) Steps ===")
    for log_entry in data['execution_log']:
        iteration_info = f" (iteration {log_entry['iteration']})" if log_entry.get('iteration') else ""
        print(f"  Step {log_entry['step']}: {log_entry['node_name']}{iteration_info}")
    
    return data['run_id']


def test_get_state(run_id):
    """Test getting workflow state."""
    print("\n=== Testing Get Workflow State ===")
    response = requests.get(f"{BASE_URL}/graph/state/{run_id}")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Run ID: {data['run_id']}")
    print(f"Status: {data['status']}")
    print(f"Execution Steps: {data['execution_steps']}")


def main():
    """Run all tests."""
    print("=" * 70)
    print("Code Review Workflow Test Script")
    print("=" * 70)
    
    try:
        # Test health
        if not test_health():
            print("\nERROR: Server is not healthy!")
            return
        
        # List graphs
        graph_id = test_list_graphs()
        if not graph_id:
            print("\nERROR: No graphs found!")
            return
        
        # Run code review
        run_id = test_run_code_review(graph_id)
        
        # Get final state
        if run_id:
            test_get_state(run_id)
        
        print("\n" + "=" * 70)
        print("All tests completed successfully!")
        print("=" * 70)
        
    except requests.exceptions.ConnectionError:
        print("\nERROR: Could not connect to server!")
        print("Make sure the server is running on http://localhost:8000")
        print("\nStart the server with:")
        print("  uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\nERROR: {str(e)}")


if __name__ == "__main__":
    main()
