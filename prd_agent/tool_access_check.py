"""
Tool Access Check Module for MCP-Driven AI Engineering Agent

This module implements comprehensive tool access verification using LangGraph
and MCP adapters to ensure all required MCP servers are accessible before
proceeding with PRD generation workflows.

Implements Task 2 from tasks.md:
- Develop a script to verify accessibility of all MCP tools involved
- Health check integration with Context7 and Firecrawl
"""

import asyncio
import os
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# LangGraph and MCP imports
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import Tool
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition

# Local imports
from .data_models import Domain
from .mcp_tools import MCPToolHealth

class ToolAccessStatus(Enum):
    """Status of tool access verification"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    ERROR = "error"

@dataclass
class ToolAccessReport:
    """Comprehensive report of tool access status"""
    status: ToolAccessStatus
    available_tools: List[str]
    unavailable_tools: List[str]
    tool_health: Dict[str, MCPToolHealth]
    total_tools: int
    availability_percentage: float
    timestamp: str
    recommendations: List[str]

class ToolAccessChecker:
    """
    Tool Access Checker implementing Task 2 requirements.
    
    This class provides comprehensive verification of MCP tool accessibility
    following the design patterns specified in design.md and requirements.md.
    """
    
    def __init__(self):
        """Initialize the tool access checker with MCP server configurations."""
        self.mcp_client_config = self._get_mcp_client_config()
        self.client: Optional[MultiServerMCPClient] = None
        self.available_tools: List[Tool] = []
        
    def _get_mcp_client_config(self) -> Dict:
        """
        Get MCP client configuration from environment variables.
        
        Returns:
            Dict: Configuration for MultiServerMCPClient
        """
        return {
            "context7": {
                "url": os.getenv("CONTEXT7_API_URL", "https://mcp.context7.com/mcp"),
                "transport": "streamable_http",
            },
            "firecrawl": {
                "command": "npx",
                "args": ["-y", "firecrawl-mcp"],
                "transport": "stdio",
                "env": {
                    "FIRECRAWL_API_KEY": os.getenv("FIRECRAWL_API_KEY", "")
                }
            },
            "filesystem": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
                "transport": "stdio",
            }
        }
    
    async def initialize_client(self) -> bool:
        """
        Initialize the MultiServerMCPClient.
        
        Returns:
            bool: True if client initialized successfully, False otherwise
        """
        try:
            self.client = MultiServerMCPClient(self.mcp_client_config)
            return True
        except Exception as e:
            print(f"Failed to initialize MCP client: {e}")
            return False
    
    async def verify_individual_tool_access(self, tool_name: str) -> MCPToolHealth:
        """
        Verify access to an individual MCP tool.
        
        Args:
            tool_name: Name of the tool to verify
            
        Returns:
            MCPToolHealth: Health status of the tool
        """
        start_time = time.time()
        
        try:
            if not self.client:
                await self.initialize_client()
            
            # Try to establish a session with the specific tool
            async with self.client.session(tool_name) as session:
                # Basic connection test
                await session.initialize()
                
                end_time = time.time()
                response_time_ms = (end_time - start_time) * 1000
                
                return MCPToolHealth(
                    name=tool_name,
                    url=self.mcp_client_config[tool_name].get("url", f"stdio:{tool_name}"),
                    is_healthy=True,
                    response_time_ms=response_time_ms,
                    error_message=None
                )
                
        except Exception as e:
            end_time = time.time()
            response_time_ms = (end_time - start_time) * 1000
            
            return MCPToolHealth(
                name=tool_name,
                url=self.mcp_client_config[tool_name].get("url", f"stdio:{tool_name}"),
                is_healthy=False,
                response_time_ms=response_time_ms,
                error_message=str(e)
            )
    
    async def load_available_tools(self) -> List[Tool]:
        """
        Load all available tools from healthy MCP servers.
        
        Returns:
            List[Tool]: List of available LangChain tools
        """
        if not self.client:
            await self.initialize_client()
        
        try:
            tools = await self.client.get_tools()
            self.available_tools = tools
            return tools
        except Exception as e:
            print(f"Failed to load tools: {e}")
            return []
    
    async def verify_tool_integration(self) -> bool:
        """
        Verify that tools can be integrated with LangGraph workflow.
        
        Returns:
            bool: True if integration successful, False otherwise
        """
        try:
            # Load available tools
            tools = await self.load_available_tools()
            
            if not tools:
                return False
            
            # Initialize a basic LLM for testing
            model = init_chat_model("gemini-1.5-flash", model_provider="google_genai")
            
            # Create a simple test graph
            def call_model(state: MessagesState):
                response = model.bind_tools(tools).invoke(state["messages"])
                return {"messages": response}
            
            builder = StateGraph(MessagesState)
            builder.add_node("call_model", call_model)
            builder.add_node("tools", ToolNode(tools))
            builder.add_edge(START, "call_model")
            builder.add_conditional_edges(
                "call_model",
                tools_condition,
            )
            builder.add_edge("tools", "call_model")
            
            # Try to compile the graph
            graph = builder.compile()
            
            # Basic invocation test
            test_response = await graph.ainvoke({
                "messages": ["Test message for tool integration"]
            })
            
            return True
            
        except Exception as e:
            print(f"Tool integration verification failed: {e}")
            return False
    
    async def run_comprehensive_check(self) -> ToolAccessReport:
        """
        Run comprehensive tool access check.
        
        Returns:
            ToolAccessReport: Complete report of tool access status
        """
        print("🔍 Running comprehensive tool access check...")
        
        # Verify individual tool access
        tool_health = {}
        available_tools = []
        unavailable_tools = []
        
        for tool_name in self.mcp_client_config.keys():
            print(f"  Checking {tool_name}...")
            health = await self.verify_individual_tool_access(tool_name)
            tool_health[tool_name] = health
            
            if health.is_healthy:
                available_tools.append(tool_name)
                print(f"  ✅ {tool_name}: Healthy ({health.response_time_ms:.2f}ms)")
            else:
                unavailable_tools.append(tool_name)
                print(f"  ❌ {tool_name}: Unhealthy - {health.error_message}")
        
        # Calculate availability percentage
        total_tools = len(self.mcp_client_config)
        availability_percentage = (len(available_tools) / total_tools) * 100
        
        # Determine overall status
        if availability_percentage == 100:
            status = ToolAccessStatus.HEALTHY
        elif availability_percentage >= 50:
            status = ToolAccessStatus.DEGRADED
        elif len(available_tools) > 0:
            status = ToolAccessStatus.UNAVAILABLE
        else:
            status = ToolAccessStatus.ERROR
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            status, available_tools, unavailable_tools, tool_health
        )
        
        # Test tool integration if any tools are available
        integration_success = False
        if available_tools:
            print("  Testing tool integration with LangGraph...")
            integration_success = await self.verify_tool_integration()
            if integration_success:
                print("  ✅ Tool integration: Successful")
            else:
                print("  ❌ Tool integration: Failed")
                recommendations.append("Tool integration with LangGraph failed - check LLM configuration")
        
        report = ToolAccessReport(
            status=status,
            available_tools=available_tools,
            unavailable_tools=unavailable_tools,
            tool_health=tool_health,
            total_tools=total_tools,
            availability_percentage=availability_percentage,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
            recommendations=recommendations
        )
        
        self._print_report_summary(report)
        return report
    
    def _generate_recommendations(
        self, 
        status: ToolAccessStatus,
        available_tools: List[str],
        unavailable_tools: List[str],
        tool_health: Dict[str, MCPToolHealth]
    ) -> List[str]:
        """Generate recommendations based on tool access status."""
        recommendations = []
        
        if status == ToolAccessStatus.ERROR:
            recommendations.append("No MCP tools are accessible - check network connectivity and API keys")
            recommendations.append("Verify environment variables: CONTEXT7_API_URL, FIRECRAWL_API_URL")
            
        elif status == ToolAccessStatus.UNAVAILABLE:
            recommendations.append("Critical tools are unavailable - PRD generation may be limited")
            
        elif status == ToolAccessStatus.DEGRADED:
            recommendations.append("Some tools are unavailable - PRD generation will continue with reduced capability")
        
        # Specific tool recommendations
        if "context7" in unavailable_tools:
            recommendations.append("Context7 unavailable - technical documentation research will be limited")
            
        if "firecrawl" in unavailable_tools:
            recommendations.append("Firecrawl unavailable - web scraping and market research will be limited")
        
        # Performance recommendations
        slow_tools = [
            name for name, health in tool_health.items() 
            if health.is_healthy and health.response_time_ms > 5000
        ]
        if slow_tools:
            recommendations.append(f"Slow response from: {', '.join(slow_tools)} - consider optimizing connections")
        
        return recommendations
    
    def _print_report_summary(self, report: ToolAccessReport):
        """Print a summary of the tool access report."""
        print(f"\n📊 Tool Access Report Summary")
        print(f"   Status: {report.status.value.upper()}")
        print(f"   Availability: {report.availability_percentage:.1f}% ({len(report.available_tools)}/{report.total_tools})")
        print(f"   Available: {', '.join(report.available_tools) if report.available_tools else 'None'}")
        print(f"   Unavailable: {', '.join(report.unavailable_tools) if report.unavailable_tools else 'None'}")
        
        if report.recommendations:
            print(f"\n💡 Recommendations:")
            for i, rec in enumerate(report.recommendations, 1):
                print(f"   {i}. {rec}")


async def main():
    """Main function to run tool access check."""
    checker = ToolAccessChecker()
    report = await checker.run_comprehensive_check()
    
    # Return exit code based on status
    if report.status == ToolAccessStatus.HEALTHY:
        return 0
    elif report.status == ToolAccessStatus.DEGRADED:
        return 1
    else:
        return 2


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
