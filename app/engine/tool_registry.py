"""
Tool Registry for workflow engine.
Stores and manages Python functions that can be called by workflow nodes.
"""
from typing import Dict, Callable, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry for managing workflow tools (Python functions)."""
    
    def __init__(self):
        """Initialize the tool registry."""
        self._tools: Dict[str, Callable] = {}
    
    def register(self, name: str, func: Callable) -> None:
        """
        Register a tool function.
        
        Args:
            name: Unique name for the tool
            func: Python function to register
        """
        if name in self._tools:
            logger.warning(f"Tool '{name}' already registered. Overwriting.")
        self._tools[name] = func
        logger.info(f"Registered tool: {name}")
    
    def unregister(self, name: str) -> bool:
        """
        Unregister a tool.
        
        Args:
            name: Name of the tool to remove
            
        Returns:
            True if tool was removed, False if not found
        """
        if name in self._tools:
            del self._tools[name]
            logger.info(f"Unregistered tool: {name}")
            return True
        return False
    
    def get(self, name: str) -> Optional[Callable]:
        """
        Get a tool function by name.
        
        Args:
            name: Name of the tool
            
        Returns:
            The tool function or None if not found
        """
        return self._tools.get(name)
    
    def has(self, name: str) -> bool:
        """
        Check if a tool is registered.
        
        Args:
            name: Name of the tool
            
        Returns:
            True if tool exists, False otherwise
        """
        return name in self._tools
    
    def list_tools(self) -> list[str]:
        """
        List all registered tool names.
        
        Returns:
            List of tool names
        """
        return list(self._tools.keys())
    
    def call(self, name: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call a tool with the current state.
        
        Args:
            name: Name of the tool to call
            state: Current workflow state
            
        Returns:
            Updated state after tool execution
            
        Raises:
            ValueError: If tool not found
            Exception: If tool execution fails
        """
        if name not in self._tools:
            raise ValueError(f"Tool '{name}' not found in registry")
        
        tool_func = self._tools[name]
        
        try:
            logger.info(f"Calling tool: {name}")
            result = tool_func(state)
            
            # Tool should return updated state
            if result is None:
                logger.warning(f"Tool '{name}' returned None. Returning original state.")
                return state
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing tool '{name}': {str(e)}")
            raise
    
    def register_decorator(self, name: str):
        """
        Decorator for registering tools.
        
        Usage:
            @tool_registry.register_decorator("my_tool")
            def my_tool(state):
                # process state
                return state
        """
        def decorator(func: Callable) -> Callable:
            self.register(name, func)
            return func
        return decorator


# Global tool registry instance
tool_registry = ToolRegistry()
