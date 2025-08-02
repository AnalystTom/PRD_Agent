"""
MCP-Driven AI Engineering Agent for automated PRD generation.

This package provides tools for generating comprehensive Product Requirements 
Documents (PRDs) using MCP servers and LangGraph orchestration.
"""

__version__ = "0.1.0"

from .data_models import (
    Domain,
    QuestionResponse,
    ResearchResult,
    DomainMapping,
    PRDGenerationState,
)
from .questionnaire import (
    QuestionnaireEngine,
    QuestionnaireResponse,
    QUESTIONNAIRE_TEMPLATE,
)
from .mcp_tools import (
    MCPToolsManager,
    MCPToolHealth,
)
from .tool_access_check import (
    ToolAccessChecker,
    ToolAccessReport,
    ToolAccessStatus,
)

__all__ = [
    "Domain",
    "QuestionResponse", 
    "ResearchResult",
    "DomainMapping",
    "PRDGenerationState",
    "QuestionnaireEngine",
    "QuestionnaireResponse",
    "QUESTIONNAIRE_TEMPLATE",
    "MCPToolsManager",
    "MCPToolHealth",
    "ToolAccessChecker",
    "ToolAccessReport",
    "ToolAccessStatus",
]
