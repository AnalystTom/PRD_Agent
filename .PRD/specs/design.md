# Design Specification: MCP-Driven AI Engineering Agent

## Overview

This document outlines the design for an automated PRD generation system that leverages MCP servers (Context7, Firecrawl) and LangGraph orchestration to convert high-level product ideas into comprehensive PRDs following the 11-domain framework and 22-item questionnaire methodology.

## System Architecture

### Core Components

- **Context Injection Module**: ✅ **COMPLETED** - Implemented the adaptive 22-item questionnaire using MCP tools with intelligent research orchestration. This module enables capturing comprehensive project requirements through structured questionnaires and external research integration using Context7 and Firecrawl.

- **Research Orchestrator**: ✅ **COMPLETED** - Implemented asynchronous research orchestration with Context7 and Firecrawl integration, LLM-powered query expansion, and intelligent result aggregation.

- **Artifact Generator**: ✅ **COMPLETED** - Implemented comprehensive PRD artifact generation that creates requirements.md, design.md, and tasks.md from questionnaire responses and research data.

- **Validation and Consistency Checker**: ✅ **COMPLETED** - Implemented comprehensive validation engine with 5 quality gates: completeness, cross-domain consistency, research depth, technical feasibility, and compliance alignment.

- **PRDAgent Orchestrator**: ✅ **COMPLETED** - Full LangGraph-based agent orchestration with all components integrated and operational.

```mermaid
graph TD
    A[User Input & Research] --> B[Planning & Memory Module]
    B --> C[Context Injection Engine]
    C --> D[22-Item Questionnaire]
    D --> E[11-Domain Mapper]
    E --> F[Research Orchestrator]
    F --> G[Context7 MCP]
    F --> H[Firecrawl MCP]
    G --> I[Validation & Consistency Checker]
    H --> I
    I --> J[Artifact Generator]
    J --> K[PRD Components]
    K --> L[requirements.md]
    K --> M[design.md]
    K --> N[tasks.md]
    J --> O[Quality Gates]
    O --> P[Self-Refinement Loop]
    P --> Q[Final PRD Package]
```

### Agent Workflow Architecture

```mermaid
graph LR
    subgraph "LangGraph Orchestration"
        A1[Input Processor] --> A2[Questionnaire Agent]
        A2 --> A3[Research Agent]
        A3 --> A4[Analysis Agent]
        A4 --> A5[Generation Agent]
        A5 --> A6[Validation Agent]
        A6 --> A7[Refinement Agent]
    end
    
    subgraph "MCP Tool Layer"
        B1[Context7 MCP]
        B2[Firecrawl MCP]
        B3[SQLite MCP]
        B4[Pocket Pick MCP]
    end
    
    A3 --> B1
    A3 --> B2
    A5 --> B3
    A7 --> B4
```

### Planning and Memory Module

**Status**: 🚧 **IN DEVELOPMENT** (Task 7)

The Planning and Memory Module provides the ReAct agent with persistent state management, planning capabilities, and intelligent question orchestration to efficiently gather answers to the 22-item questionnaire through user input and research.

#### Core Components:

1. **Memory System**:
   - **Persistent State Storage**: SQLite-based storage for conversation history, questionnaire progress, and research findings
   - **Context Retention**: Maintains project context across sessions with automatic state recovery
   - **Research Cache**: Intelligent caching of Context7 and Firecrawl results to avoid duplicate queries
   - **Version Control**: Tracks document evolution and validation iterations

2. **Planning Engine**:
   - **Question Sequencing**: Dynamic ordering of 22 questions based on domain dependencies and user expertise
   - **Research Planning**: Proactive identification of research needs before asking questions
   - **Validation Planning**: Strategic validation checkpoint placement for efficient quality assurance
   - **Refinement Planning**: Automated improvement plan generation based on validation results

3. **Adaptive Questionnaire Management**:
   - **Smart Question Flow**: Context-aware question presentation with intelligent follow-ups
   - **Research Integration**: Seamless research insertion when confidence scores drop below thresholds
   - **User Input Optimization**: Preference learning to adapt questioning style to user patterns
   - **Domain Coverage Tracking**: Real-time monitoring of completion across all 11 domains

```python
class PlanningMemoryModule:
    """Manages planning, memory, and adaptive questionnaire flow"""
    
    def __init__(self, sqlite_connection, llm):
        self.memory_store = sqlite_connection
        self.llm = llm
        self.question_planner = QuestionPlanner()
        self.research_planner = ResearchPlanner()
        
    async def plan_questionnaire_session(self, project_context: str) -> SessionPlan:
        """Generate intelligent question sequencing plan"""
        # Analyze project context for domain prioritization
        domain_priorities = await self._analyze_project_domains(project_context)
        
        # Generate question sequence based on dependencies
        question_sequence = self.question_planner.sequence_questions(
            domain_priorities, 
            self._get_stored_context()
        )
        
        # Pre-plan research opportunities
        research_plan = await self.research_planner.identify_research_needs(
            project_context, question_sequence
        )
        
        return SessionPlan(
            question_sequence=question_sequence,
            research_plan=research_plan,
            validation_checkpoints=self._plan_validation_points(question_sequence)
        )
    
    async def store_response(self, question_id: int, response: str, confidence: float):
        """Store response with contextual metadata"""
        await self.memory_store.execute("""
            INSERT INTO questionnaire_responses 
            (question_id, response, confidence, timestamp, session_id)
            VALUES (?, ?, ?, ?, ?)
        """, (question_id, response, confidence, datetime.utcnow(), self.session_id))
        
        # Update planning based on new information
        await self._update_session_plan(question_id, response, confidence)
```

#### Memory Schema:

```sql
-- Questionnaire session tracking
CREATE TABLE questionnaire_sessions (
    id TEXT PRIMARY KEY,
    project_title TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT CHECK(status IN ('active', 'completed', 'paused')),
    completion_percentage REAL DEFAULT 0.0
);

-- Individual question responses
CREATE TABLE questionnaire_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT REFERENCES questionnaire_sessions(id),
    question_id INTEGER NOT NULL,
    domain TEXT NOT NULL,
    question_text TEXT NOT NULL,
    response TEXT NOT NULL,
    confidence_score REAL DEFAULT 1.0,
    research_needed BOOLEAN DEFAULT FALSE,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Research results cache
CREATE TABLE research_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_hash TEXT UNIQUE NOT NULL,
    source TEXT CHECK(source IN ('context7', 'firecrawl')),
    query TEXT NOT NULL,
    results TEXT NOT NULL,
    relevance_score REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP
);

-- Planning and validation history
CREATE TABLE validation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT REFERENCES questionnaire_sessions(id),
    validation_type TEXT NOT NULL,
    score REAL NOT NULL,
    issues TEXT,
    improvement_plan TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Implemented Tool Access Verification

**Status**: ✅ **COMPLETED** (Task 2)

The tool access verification system has been successfully implemented with the following components:

- **ToolAccessChecker**: Comprehensive MCP tool verification (`prd_agent/tool_access_check.py`)
- **PRDAgent**: LangGraph-based agent with MCP integration (`prd_agent/langgraph_agent.py`)
- **MCP Configuration**: 
  - Context7: `https://mcp.context7.com/mcp` (streamable_http)
  - Firecrawl: `npx firecrawl-mcp` (stdio transport)
- **Tool Integration**: 10 verified tools (2 Context7 + 8 Firecrawl)
- **LLM Integration**: Gemini 1.5 Flash with Google GenAI provider
- **Health Monitoring**: Real-time tool availability and performance tracking

## Data Models

### Core Data Structures

```python
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Literal
from enum import Enum

class Domain(str, Enum):
    FUNCTIONAL_REQUIREMENTS = "functional_requirements"
    APP_ARCHITECTURE = "app_architecture"
    DATA_DESIGN = "data_design"
    SECURITY_ACCESS = "security_access"
    LEGAL_COMPLIANCE = "legal_compliance"
    PERFORMANCE_SCALABILITY = "performance_scalability"
    TESTING_QA = "testing_qa"
    API_INTEGRATION = "api_integration"
    ERROR_OBSERVABILITY = "error_observability"
    DEPLOYMENT_ENVIRONMENTS = "deployment_environments"
    MAINTENANCE_LIFECYCLE = "maintenance_lifecycle"

class QuestionResponse(BaseModel):
    question_id: int = Field(..., description="Question number (1-22)")
    domain: Domain = Field(..., description="Associated domain")
    question: str = Field(..., description="The question text")
    response: str = Field(..., description="User's response")
    mandatory: bool = Field(default=True, description="Whether response is required")
    research_needed: bool = Field(default=False, description="Whether external research is needed")

class ResearchResult(BaseModel):
    source: Literal["context7", "firecrawl"] = Field(..., description="Research source")
    query: str = Field(..., description="Research query")
    content: str = Field(..., description="Retrieved content")
    relevance_score: float = Field(..., description="Relevance to question")
    citations: List[str] = Field(default=[], description="Source citations")

class DomainMapping(BaseModel):
    domain: Domain = Field(..., description="Domain category")
    questions: List[QuestionResponse] = Field(..., description="Questions in this domain")
    completion_status: float = Field(..., description="Percentage complete")
    research_results: List[ResearchResult] = Field(default=[], description="Associated research")
    
class PRDGenerationState(BaseModel):
    project_title: str = Field(..., description="Project title")
    questionnaire_responses: List[QuestionResponse] = Field(default=[], description="All responses")
    domain_mappings: Dict[Domain, DomainMapping] = Field(default={}, description="Organized by domain")
    research_context: Dict[str, List[ResearchResult]] = Field(default={}, description="Research results")
    validation_results: Dict[str, bool] = Field(default={}, description="Validation status")
    generated_artifacts: Dict[str, str] = Field(default={}, description="Generated documents")
    quality_gates: Dict[str, bool] = Field(default={}, description="Quality gate status")
```

### Questionnaire Structure

```python
QUESTIONNAIRE_TEMPLATE = {
    Domain.FUNCTIONAL_REQUIREMENTS: [
        {
            "id": 1,
            "question": "What primary user problem or business goal will the application solve?",
            "mandatory": True,
            "research_hints": ["market analysis", "user pain points", "business objectives"]
        },
        {
            "id": 2,
            "question": "Which personas (end-users, admins, integrations) interact, and what are their goals?",
            "mandatory": True,
            "research_hints": ["user personas", "stakeholder analysis", "user journey mapping"]
        },
        {
            "id": 3,
            "question": "On which platforms (web, mobile, desktop, voice, CLI) must each workflow run?",
            "mandatory": True,
            "research_hints": ["platform requirements", "cross-platform development"]
        }
    ],
    # ... Continue for all 11 domains and 22 questions
}
```

## Component Design

### 1. Context Injection Engine

```python
class ContextInjectionEngine:
    """Manages the 22-item questionnaire and domain mapping"""
    
    def __init__(self, llm, mcp_tools):
        self.llm = llm
        self.context7 = mcp_tools["context7"]
        self.firecrawl = mcp_tools["firecrawl"]
        
    async def conduct_questionnaire(self, project_context: str) -> PRDGenerationState:
        """Execute adaptive questionnaire with research augmentation"""
        state = PRDGenerationState(project_title=project_context)
        
        for domain, questions in QUESTIONNAIRE_TEMPLATE.items():
            domain_responses = []
            
            for q in questions:
                # Present question to user/LLM
                response = await self._ask_question(q, state)
                
                # Trigger research if needed
                if response.research_needed:
                    research = await self._conduct_research(response, domain)
                    response = await self._enhance_with_research(response, research)
                
                domain_responses.append(response)
            
            state.domain_mappings[domain] = DomainMapping(
                domain=domain,
                questions=domain_responses,
                completion_status=self._calculate_completion(domain_responses)
            )
        
        return state
```

### 2. Research Orchestrator

```python
class ResearchOrchestrator:
    """Coordinates Context7 and Firecrawl research"""
    
    async def research_domain(self, domain: Domain, responses: List[QuestionResponse]) -> List[ResearchResult]:
        """Research a specific domain using MCP tools"""
        research_tasks = []
        
        # Context7 for technical documentation
        context7_queries = self._generate_context7_queries(domain, responses)
        for query in context7_queries:
            research_tasks.append(self._query_context7(query))
        
        # Firecrawl for market research and standards
        firecrawl_queries = self._generate_firecrawl_queries(domain, responses)
        for query in firecrawl_queries:
            research_tasks.append(self._query_firecrawl(query))
        
        results = await asyncio.gather(*research_tasks)
        return self._deduplicate_and_rank_results(results)
    
    async def _query_context7(self, query: str) -> ResearchResult:
        """Query Context7 for technical information"""
        response = await self.context7.invoke({
            "query": query,
            "max_results": 5,
            "include_code": True
        })
        
        return ResearchResult(
            source="context7",
            query=query,
            content=response["content"],
            relevance_score=response.get("relevance", 0.0),
            citations=response.get("sources", [])
        )
```

### 3. Validation & Consistency Checker

```python
class ValidationConsistencyChecker:
    """Ensures PRD coherence across domains"""
    
    def __init__(self, llm):
        self.llm = llm.with_structured_output(ValidationResult)
        
    async def validate_prd_state(self, state: PRDGenerationState) -> Dict[str, ValidationResult]:
        """Run comprehensive validation checks"""
        validations = {}
        
        # Cross-domain consistency checks
        validations["cross_domain"] = await self._check_cross_domain_consistency(state)
        
        # Completeness checks
        validations["completeness"] = await self._check_completeness(state)
        
        # Technical feasibility
        validations["feasibility"] = await self._check_technical_feasibility(state)
        
        # Compliance alignment
        validations["compliance"] = await self._check_compliance_requirements(state)
        
        return validations
    
    async def _check_cross_domain_consistency(self, state: PRDGenerationState) -> ValidationResult:
        """Check for conflicts between domains"""
        consistency_prompt = f"""
        Analyze the following PRD responses for cross-domain consistency:
        
        Security & Access: {state.domain_mappings.get(Domain.SECURITY_ACCESS)}
        Legal & Compliance: {state.domain_mappings.get(Domain.LEGAL_COMPLIANCE)}
        Performance & Scalability: {state.domain_mappings.get(Domain.PERFORMANCE_SCALABILITY)}
        
        Identify any conflicts or inconsistencies that need resolution.
        """
        
        return await self.llm.ainvoke(consistency_prompt)
```

### 4. Artifact Generator

```python
class ArtifactGenerator:
    """Generates requirements.md, design.md, and tasks.md"""
    
    def __init__(self, llm):
        self.llm = llm
        
    async def generate_requirements_md(self, state: PRDGenerationState) -> str:
        """Generate comprehensive requirements.md"""
        template = """
# Requirements Document: {project_title}

## Executive Summary
{executive_summary}

## Functional Requirements
{functional_requirements}

## Non-Functional Requirements
{non_functional_requirements}

## Domain-Specific Requirements

### 1. User Interface & Experience
{ui_ux_requirements}

### 2. Data Management
{data_requirements}

### 3. Security & Privacy
{security_requirements}

### 4. Performance & Scalability
{performance_requirements}

### 5. Integration & APIs
{integration_requirements}

### 6. Testing & Quality
{testing_requirements}

### 7. Deployment & Operations
{deployment_requirements}

### 8. Compliance & Legal
{compliance_requirements}

## Acceptance Criteria
{acceptance_criteria}

## Constraints & Assumptions
{constraints_assumptions}
        """
        
        context = await self._build_requirements_context(state)
        return template.format(**context)
    
    async def generate_design_md(self, state: PRDGenerationState) -> str:
        """Generate detailed design.md with architecture diagrams"""
        # Implementation details for design document generation
        pass
    
    async def generate_tasks_md(self, state: PRDGenerationState) -> str:
        """Generate comprehensive tasks.md with timeline"""
        # Implementation details for task breakdown generation
        pass
```

## Quality Gates & Self-Refinement

### Quality Gate Definition

```python
class QualityGate:
    """Define quality criteria for PRD artifacts"""
    
    GATES = {
        "completeness": {
            "description": "All mandatory questions answered",
            "threshold": 1.0,
            "check": "mandatory_questions_complete"
        },
        "consistency": {
            "description": "No cross-domain conflicts",
            "threshold": 0.95,
            "check": "cross_domain_consistency"
        },
        "research_depth": {
            "description": "Adequate research backing",
            "threshold": 0.8,
            "check": "research_coverage"
        },
        "technical_feasibility": {
            "description": "Technically achievable requirements",
            "threshold": 0.9,
            "check": "feasibility_analysis"
        }
    }
```

### Self-Refinement Loop

```python
@task
async def self_refinement_loop(state: PRDGenerationState) -> PRDGenerationState:
    """Iteratively refine PRD until all quality gates pass"""
    max_iterations = 3
    
    for iteration in range(max_iterations):
        # Run quality gates
        gate_results = await run_quality_gates(state)
        
        # Check if all gates pass
        if all(gate_results.values()):
            break
            
        # Identify improvement areas
        improvement_plan = await generate_improvement_plan(gate_results)
        
        # Apply improvements
        state = await apply_improvements(state, improvement_plan)
    
    return state
```

## Integration Patterns and Agentic Capabilities

### LangGraph Workflow Integration with Agentic Capabilities

The PRDAgent incorporates sophisticated agentic capabilities, allowing it to dynamically adjust its workflow and interactions based on real-time data, user inputs, and ongoing analysis. By leveraging the ReAct agent pattern, the system can perform reasoning-driven actions autonomously, refining its operations and continuously improving the quality of the outputs.

```python
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent

# Define the PRD generation workflow
def create_prd_workflow(llm, mcp_tools):
    workflow = StateGraph(PRDGenerationState)
    
    # Add nodes
    workflow.add_node("questionnaire", questionnaire_node)
    workflow.add_node("research", research_node)
    workflow.add_node("self_check", self_check_node)
    workflow.add_node("user_input_analysis", user_input_analysis_node)
    workflow.add_node("domain_assessment", domain_assessment_node)
    workflow.add_node("validation", validation_node)
    workflow.add_node("generation", generation_node)
    workflow.add_node("refinement", refinement_node)
    
    # Define edges
    workflow.add_edge(START, "questionnaire")
    workflow.add_edge("questionnaire", "user_input_analysis")
    workflow.add_edge("user_input_analysis", "research")
    workflow.add_edge("research", "self_check")
    workflow.add_edge("self_check", "domain_assessment")
    workflow.add_edge("domain_assessment", "validation")
    workflow.add_conditional_edges(
        "validation",
        should_continue_validation,
        {
            "generate": "generation",
            "refine": "refinement"
        }
    )
    workflow.add_edge("generation", "refinement")
    workflow.add_edge("refinement", END)
    
    return workflow.compile()
```

### Reflection and Feedback Prompts

Implement reflection prompts to instruct the agent on what perfect artifacts look like, providing structured feedback and refining the outputs accordingly. The agent uses these prompts to ensure high-quality document generation and consistency:

1. **Reflection Prompt for Artifacts**:
   - "Review the generated requirements, design, and tasks against the ideal standard. Ensure completeness, correctness, and consistency across all documents. Identify gaps and suggest improvements using ReAct-based validation."

2. **Feedback Loop Integration**:
   - "Apply the feedback gathered through reflection to iteratively refine each artifact. Continuously evaluate the quality of the updates to ensure alignment with the desired project outcomes."

3. **Quality Feedback Directive**:
   - "Assess the artifacts against each of the 11 domains, focusing on depth of coverage and fidelity of information. Leveraging insights from domain experts, propose actionable improvements."

## Performance & Scalability Design

### Caching Strategy
- Research results cached in SQLite MCP
- Template responses cached for similar projects
- Validation results cached by domain combination

### Concurrent Processing
- Parallel research queries across MCP servers
- Async artifact generation
- Streaming responses for real-time feedback

### Error Handling
- Graceful degradation when MCP servers unavailable
- Retry logic with exponential backoff
- User override capabilities for blocked workflows

This design ensures comprehensive PRD automation while maintaining quality, consistency, and user control throughout the process.
