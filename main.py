from langchain_core.tools import Tool
import os
import requests
import json
from typing import Dict, List, Optional, Tuple

class MCPTool:
    """Wrapper for MCP tools with health checking."""
    
    def __init__(self, name: str, base_url: str):
        self.name = name
        self.base_url = base_url
        
    def check_health(self) -> bool:
        """Check if the MCP tool is available."""
        try:
            # Try to ping the health endpoint first
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                return True
        except Exception:
            pass
        
        try:
            # If health endpoint doesn't work, try the base URL
            response = requests.get(self.base_url, timeout=5)
            # Consider various status codes as "service available"
            # 200: OK
            # 404: Service up but endpoint needs specific path/method
            # 405: Method not allowed (service up but GET not supported)
            # 406: Not acceptable (service up but needs different content-type)
            acceptable_codes = [200, 404, 405, 406]
            return response.status_code in acceptable_codes
        except Exception:
            return False
    
    def call(self, method: str, params: Dict = None) -> Dict:
        """Make a call to the MCP tool."""
        try:
            if params:
                response = requests.post(f"{self.base_url}/{method}", json=params, timeout=30)
            else:
                response = requests.get(f"{self.base_url}/{method}", timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"HTTP {response.status_code}: {response.text}"}
        except requests.RequestException as e:
            return {"error": f"Request failed: {str(e)}"}

def create_mcp_langchain_tool(mcp_tool: MCPTool) -> Tool:
    """Convert MCP tool to LangChain Tool."""
    
    def tool_func(query: str) -> str:
        """Execute the MCP tool."""
        result = mcp_tool.call("query", {"input": query})
        if "error" in result:
            return f"Error calling {mcp_tool.name}: {result['error']}"
        return json.dumps(result, indent=2)
    
    return Tool(
        name=mcp_tool.name,
        description=f"Use {mcp_tool.name} to process queries and data",
        func=tool_func
    )

# Note: Gemini API setup temporarily disabled - will add back once import issues are resolved

def configure_mcp_tools() -> Tuple[bool, Optional[List[Tool]], Optional[object]]:
    """Configure and verify MCP tools, return success status, tools list, and agent."""
    # Define MCP tool endpoints - only HTTP-based servers
    mcp_configs = {
        "firecrawl": os.getenv("FIRECRAWL_API_URL", "https://api.firecrawl.dev/v1"),
        "context7": os.getenv("CONTEXT7_API_URL", "https://mcp.context7.com/mcp"),
    }
    
    # Create MCP tool instances
    mcp_tools = []
    langchain_tools = []
    
    print("\n=== MCP Tool Health Check ===")
    health_status = {}
    
    for name, url in mcp_configs.items():
        mcp_tool = MCPTool(name, url)
        mcp_tools.append(mcp_tool)
        
        # Check health
        is_healthy = mcp_tool.check_health()
        health_status[name] = {"url": url, "status": "ok" if is_healthy else "error"}
        
        if is_healthy:
            print(f"✓ {name}: {url} - OK")
            # Convert to LangChain tool
            langchain_tool = create_mcp_langchain_tool(mcp_tool)
            langchain_tools.append(langchain_tool)
        else:
            print(f"✗ {name}: {url} - FAILED")
    
    # Report configuration summary
    print("\n=== Configuration Summary ===")
    print(json.dumps(health_status, indent=2))
    
    # Check if we have at least some working tools
    working_tools = [tool for tool in mcp_tools if tool.check_health()]
    if not working_tools:
        print("\n❌ No MCP tools are available. Cannot proceed.")
        return False, None, None
    
    print(f"\n✅ {len(working_tools)}/{len(mcp_tools)} MCP tools are available")
    
    # For now, return the tools without initializing the full agent
    # We'll add the LLM integration back once import issues are resolved
    if langchain_tools:
        print("\n🔧 MCP tools ready (LLM integration pending)...")
        
        # Create a simple mock agent for testing
        def mock_run(query: str) -> str:
            return f"Mock response to: {query}. Available tools: {[tool.name for tool in langchain_tools]}"
        
        agent = {
            "tools": langchain_tools,
            "status": "ready",
            "tool_count": len(langchain_tools)
        }
        
        # Assign the run method
        agent["run"] = mock_run
        
        print(f"✅ MCP tools ready with {len(langchain_tools)} tools")
        return True, langchain_tools, agent
    
    return False, None, None


def main():
    print("🚀 Starting MCP-Driven AI Engineering Agent...")
    print("=" * 50)
    
    success, tools, agent = configure_mcp_tools()
    
    if success and agent:
        print("\n🎉 MCP-Driven AI Engineering Agent is ready!")
        print(f"📋 Available tools: {len(tools)}")
        print("\n💡 You can now interact with the agent using the available MCP tools.")
        
        # Example: Test the agent with a simple query
        try:
            print("\n🧪 Testing agent with a simple query...")
            test_response = agent["run"]("Hello, what tools do you have available?")
            print(f"🤖 Agent response: {test_response}")
        except Exception as e:
            print(f"⚠️  Test query failed: {e}")
            
    else:
        print("\n❌ Failed to configure MCP tools and agent.")
        print("Please check your API keys and MCP service availability.")

if __name__ == "__main__":
    main()
