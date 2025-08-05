import aiohttp
import asyncio
from dataclasses import dataclass
from typing import List, Dict
import os

@dataclass
class MCPToolHealth:
    name: str
    url: str
    is_healthy: bool
    response_time_ms: float = None
    error_message: str = None

class MCPToolsManager:
    def __init__(self):
        self.tool_configs = self.get_tool_configs()

    def get_tool_configs(self) -> Dict[str, Dict[str, str]]:
        """Retrieve tool configurations from environment variables"""
        return {
            "context7": {"url": os.getenv("CONTEXT7_API_URL", "https://mcp.context7.com/mcp")},
            "firecrawl": {"url": os.getenv("FIRECRAWL_API_URL", "https://api.firecrawl.dev/v1")},
            "filesystem": {"url": "stdio://filesystem"}
        }

    async def check_tool_health(self, name: str, url: str) -> MCPToolHealth:
        """Check the health of an individual MCP tool"""
        import time
        
        start_time = time.time()
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    end_time = time.time()
                    response_time_ms = (end_time - start_time) * 1000
                    
                    # Consider various status codes as "service available"
                    # 200: OK
                    # 401: Unauthorized (service up but needs API key)
                    # 404: Not found (service up but endpoint needs specific path)
                    # 405: Method not allowed (service up but GET not supported)
                    # 406: Not acceptable (service up but needs different content-type)
                    acceptable_codes = [200, 401, 404, 405, 406]
                    
                    is_healthy = response.status in acceptable_codes
                    return MCPToolHealth(
                        name=name, 
                        url=url, 
                        is_healthy=is_healthy, 
                        response_time_ms=response_time_ms,
                        error_message=None if is_healthy else f"HTTP {response.status}"
                    )
        except Exception as e:
            end_time = time.time()
            response_time_ms = (end_time - start_time) * 1000
            return MCPToolHealth(
                name=name, 
                url=url, 
                is_healthy=False, 
                response_time_ms=response_time_ms,
                error_message=str(e)
            )

    async def check_all_tools(self) -> List[MCPToolHealth]:
        """Check the health of all configured MCP tools"""
        tasks = []
        for name, config in self.tool_configs.items():
            url = config["url"]
            tasks.append(self.check_tool_health(name, url))
        tool_health_list = await asyncio.gather(*tasks)
        return tool_health_list
    async def verify_tool_access(self) -> Dict[str, MCPToolHealth]:
        """Script to verify accessibility of all MCP tools involved."""
        health_results = {}
        tasks = []
        for name, config in self.tool_configs.items():
            tasks.append(self.check_tool_health(name, config["url"]))
        results = await asyncio.gather(*tasks)
        for result in results:
            health_results[result.name] = result
        return health_results
    def get_available_tools(self, tool_health_list: List[MCPToolHealth]) -> List[str]:
        """Get list of available tools that are healthy"""
        return [tool.name for tool in tool_health_list if tool.is_healthy]
