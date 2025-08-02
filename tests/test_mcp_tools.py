#!/usr/bin/env python3
"""
Test cases for MCP tools health checking and connectivity
Following TDD principles - tests written before implementation
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from prd_agent.mcp_tools import MCPToolsManager, MCPToolHealth


class TestMCPToolHealth:
    """Test MCP tool health checking"""

    def test_mcp_tool_health_creation(self):
        """Test creating MCPToolHealth objects"""
        health = MCPToolHealth(
            name="context7",
            url="https://example.com",
            is_healthy=True,
            response_time_ms=250.5,
            error_message=None
        )
        
        assert health.name == "context7"
        assert health.url == "https://example.com"
        assert health.is_healthy is True
        assert health.response_time_ms == 250.5
        assert health.error_message is None

    def test_mcp_tool_health_with_error(self):
        """Test MCPToolHealth with error state"""
        health = MCPToolHealth(
            name="firecrawl",
            url="https://api.firecrawl.dev",
            is_healthy=False,
            response_time_ms=None,
            error_message="Connection timeout"
        )
        
        assert health.name == "firecrawl"
        assert health.is_healthy is False
        assert health.error_message == "Connection timeout"


class TestMCPToolsManager:
    """Test MCP tools manager functionality"""

    def setup_method(self):
        """Set up test fixtures"""
        self.manager = MCPToolsManager()

    def test_manager_initialization(self):
        """Test MCPToolsManager initialization"""
        assert self.manager is not None
        assert hasattr(self.manager, 'check_tool_health')
        assert hasattr(self.manager, 'check_all_tools')
        assert hasattr(self.manager, 'get_available_tools')

    @pytest.mark.asyncio
    async def test_check_context7_health_success(self):
        """Test successful Context7 health check"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            # Mock successful response
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            mock_get.return_value = mock_response
            
            health = await self.manager.check_tool_health("context7", "https://example.com")
            
            assert health.name == "context7"
            assert health.is_healthy is True
            assert health.error_message is None

    @pytest.mark.asyncio
    async def test_check_context7_health_failure(self):
        """Test failed Context7 health check"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            # Mock connection error
            mock_get.side_effect = Exception("Connection refused")
            
            health = await self.manager.check_tool_health("context7", "https://example.com")
            
            assert health.name == "context7"
            assert health.is_healthy is False
            assert "Connection refused" in health.error_message

    @pytest.mark.asyncio
    async def test_check_firecrawl_health_success(self):
        """Test successful Firecrawl health check"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            # Mock response with 401 (expected for missing API key)
            mock_response = AsyncMock()
            mock_response.status = 401
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            mock_get.return_value = mock_response
            
            health = await self.manager.check_tool_health("firecrawl", "https://api.firecrawl.dev")
            
            assert health.name == "firecrawl"
            assert health.is_healthy is True  # 401 is expected without API key
            assert health.error_message is None

    @pytest.mark.asyncio
    async def test_check_all_tools(self):
        """Test checking all configured tools"""
        with patch.object(self.manager, 'check_tool_health') as mock_check:
            # Mock health check results
            mock_check.side_effect = [
                MCPToolHealth(
                    name="context7",
                    url="https://example.com/context7",
                    is_healthy=True,
                    response_time_ms=200.0,
                    error_message=None
                ),
                MCPToolHealth(
                    name="firecrawl",
                    url="https://api.firecrawl.dev",
                    is_healthy=False,
                    response_time_ms=None,
                    error_message="API key required"
                )
            ]
            
            results = await self.manager.check_all_tools()
            
            assert len(results) == 2
            assert results[0].name == "context7"
            assert results[0].is_healthy is True
            assert results[1].name == "firecrawl"
            assert results[1].is_healthy is False

    def test_get_available_tools_all_healthy(self):
        """Test getting available tools when all are healthy"""
        health_results = [
            MCPToolHealth("context7", "url1", True, 200.0, None),
            MCPToolHealth("firecrawl", "url2", True, 150.0, None)
        ]
        
        available = self.manager.get_available_tools(health_results)
        
        assert len(available) == 2
        assert "context7" in available
        assert "firecrawl" in available

    def test_get_available_tools_partial_healthy(self):
        """Test getting available tools when some are unhealthy"""
        health_results = [
            MCPToolHealth("context7", "url1", True, 200.0, None),
            MCPToolHealth("firecrawl", "url2", False, None, "Error")
        ]
        
        available = self.manager.get_available_tools(health_results)
        
        assert len(available) == 1
        assert "context7" in available
        assert "firecrawl" not in available

    def test_get_available_tools_none_healthy(self):
        """Test getting available tools when none are healthy"""
        health_results = [
            MCPToolHealth("context7", "url1", False, None, "Error1"),
            MCPToolHealth("firecrawl", "url2", False, None, "Error2")
        ]
        
        available = self.manager.get_available_tools(health_results)
        
        assert len(available) == 0


class TestMCPToolsIntegration:
    """Integration tests for MCP tools functionality"""

    @pytest.mark.asyncio
    async def test_full_health_check_workflow(self):
        """Test complete health check workflow"""
        manager = MCPToolsManager()
        
        with patch('aiohttp.ClientSession.get') as mock_get:
            # Mock successful responses for both tools
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            mock_get.return_value = mock_response
            
            # Run health check
            results = await manager.check_all_tools()
            
            # Verify results
            assert len(results) >= 1  # At least one tool should be configured
            
            # Get available tools
            available = manager.get_available_tools(results)
            
            # If all tools are healthy, available should match results
            healthy_count = sum(1 for r in results if r.is_healthy)
            assert len(available) == healthy_count

    def test_environment_variable_handling(self):
        """Test handling of environment variables for tool configuration"""
        import os
        
        # Test with custom environment variables
        with patch.dict(os.environ, {
            'CONTEXT7_API_URL': 'https://custom-context7.com',
            'FIRECRAWL_API_URL': 'https://custom-firecrawl.com'
        }):
            manager = MCPToolsManager()
            config = manager.get_tool_configs()
            
            assert 'context7' in config
            assert config['context7']['url'] == 'https://custom-context7.com'
