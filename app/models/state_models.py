"""
State models for workflow execution.
Defines the shared state structure for workflows.
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
    """Base class for workflow state. Can be extended for specific workflows."""
    
    class Config:
        extra = "allow"  # Allow additional fields
        
    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from the state."""
        return getattr(self, key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set a value in the state."""
        setattr(self, key, value)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary."""
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowState":
        """Create state from dictionary."""
        return cls(**data)


class CodeReviewState(BaseModel):
    """State model for code review workflow."""
    code: str = Field(..., description="Code to review")
    language: str = Field(default="python", description="Programming language")
    
    # Extracted information
    functions: List[Dict[str, Any]] = Field(default_factory=list, description="Extracted functions")
    
    # Analysis results
    complexity_score: int = Field(default=0, description="Code complexity score (0-100)")
    issues: List[str] = Field(default_factory=list, description="Detected issues")
    suggestions: List[str] = Field(default_factory=list, description="Improvement suggestions")
    
    # Quality metrics
    quality_score: int = Field(default=0, description="Overall quality score (0-100)")
    quality_threshold: int = Field(default=70, description="Target quality score")
    
    # Loop control
    iteration: int = Field(default=0, description="Current iteration")
    max_iterations: int = Field(default=5, description="Maximum iterations")
    review_complete: bool = Field(default=False, description="Review completion flag")
    
    class Config:
        extra = "allow"
