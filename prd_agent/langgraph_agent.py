"""
LangGraph Agent Integration for MCP-Driven AI Engineering Agent

This module provides LangGraph agent implementation that integrates with
verified MCP tools (Context7, Firecrawl) for PRD generation workflows.

Follows the design patterns from design.md and implements the workflow
architecture specified in requirements.md.
"""

import asyncio
import os
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv

# LangGraph and LangChain imports
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import Tool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver

# Local imports
from .tool_access_check import ToolAccessChecker, ToolAccessStatus
from .data_models import PRDGenerationState, Domain, DomainMapping, QuestionResponse
from .research_orchestrator import ResearchOrchestrator
from .artifact_generator import ArtifactGenerator
from .validation_checker import ValidationConsistencyChecker
from .domain_assessment import DomainAssessmentEngine
from .user_input_analysis import UserInputAnalysisEngine
from .planning_memory import PlanningMemoryModule
from .human_checkpoint import HumanCheckpointManager, CheckpointType
from typing import TypedDict, Annotated
from langchain_google_genai import ChatGoogleGenerativeAI
import json
import hashlib

# Load environment variables
load_dotenv()


class PRDAgent:
    """
    LangGraph-based PRD Generation Agent with MCP tool integration.
    
    This agent uses Context7 for technical documentation research and
    Firecrawl for web scraping and market research to generate comprehensive
    Product Requirements Documents.
    """
    
    def __init__(self):
        """Initialize the PRD agent with MCP tools and LangGraph workflow."""
        self.tool_checker = ToolAccessChecker()
        self.client: Optional[MultiServerMCPClient] = None
        self.available_tools: List[Tool] = []
        self.graph = None
        self.llm = None
        self.research_orchestrator = None
        self.artifact_generator = None
        self.validation_checker = None
        
    async def initialize(self) -> bool:
        """
        Initialize the agent with verified MCP tools and LangGraph workflow.
        
        Returns:
            bool: True if initialization successful, False otherwise
        """
        print("🤖 Initializing PRD Agent with MCP tools...")
        
        # Verify tool access first
        tool_report = await self.tool_checker.run_comprehensive_check()
        
        if tool_report.status == ToolAccessStatus.ERROR:
            print("❌ Cannot initialize agent - no MCP tools available")
            return False
        
        # Initialize LLM
        try:
            self.llm = init_chat_model("gemini-1.5-flash", model_provider="google_genai")
            print("✅ LLM initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize LLM: {e}")
            return False
        
        # Load available tools
        try:
            self.available_tools = await self.tool_checker.load_available_tools()
            print(f"✅ Loaded {len(self.available_tools)} MCP tools")
        except Exception as e:
            print(f"❌ Failed to load MCP tools: {e}")
            return False
        
        # Initialize Research Orchestrator
        try:
            self.research_orchestrator = ResearchOrchestrator(self.llm, self.available_tools)
            print("✅ Research Orchestrator initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize Research Orchestrator: {e}")
            return False
        
        # Initialize Artifact Generator
        try:
            self.artifact_generator = ArtifactGenerator(self.llm)
            print("✅ Artifact Generator initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize Artifact Generator: {e}")
            return False
        
        # Initialize Validation Checker
        try:
            self.validation_checker = ValidationConsistencyChecker(self.llm)
            print("✅ Validation Checker initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize Validation Checker: {e}")
            return False
        
        # Build LangGraph workflow
        try:
            self.graph = self._build_workflow()
            print("✅ LangGraph workflow built successfully")
            return True
        except Exception as e:
            print(f"❌ Failed to build workflow: {e}")
            return False
    
    def _build_workflow(self) -> StateGraph:
        """
        Build the LangGraph workflow for PRD generation.
        
        Returns:
            StateGraph: Compiled LangGraph workflow
        """
        # Define workflow nodes
        def call_model(state: MessagesState):
            """Node to call the LLM with available tools."""
            # Check if this is a PRD generation request
            messages = state["messages"]
            last_message = messages[-1].content if messages else ""
            
            # Add system context for PRD generation
            system_msg = SystemMessage(content="""
            You are an expert PRD (Product Requirements Document) agent with the following capabilities:
            
            AVAILABLE TOOLS:
            - Context7: For technical documentation and library research
            - Firecrawl: For web scraping and market research 
            - Filesystem: For creating, reading, and writing files and directories
            
            When users request to create an app or system:
            
            1. First, analyze their request using Chain of Thought reasoning
            2. Ask clarifying questions if needed
            3. If you have enough information, offer to generate a comprehensive PRD with:
               - requirements.md (functional & non-functional requirements)
               - design.md (system architecture & technical design)
               - tasks.md (implementation plan & timeline)
            4. When asked to create files, USE THE FILESYSTEM TOOLS to actually create the files
            
            Use Context7 for technical research, Firecrawl for market research, and filesystem tools to create actual files when requested.
            """)
            
            response = self.llm.bind_tools(self.available_tools).invoke([system_msg] + state["messages"])
            return {"messages": [response]}
        
        def should_continue(state: MessagesState):
            """Determine whether to use tools or end conversation."""
            messages = state["messages"]
            last_message = messages[-1]
            
            # If the LLM makes a tool call, then we route to the "tools" node
            if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                return "tools"
            # Otherwise, we stop (reply to the user)
            return END
        
        # Build the workflow graph
        workflow = StateGraph(MessagesState)
        
        # Add nodes
        workflow.add_node("agent", call_model)
        workflow.add_node("tools", ToolNode(self.available_tools))
        
        # Add edges
        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges(
            "agent",
            should_continue,
            {
                "tools": "tools",
                END: END,
            }
        )
        workflow.add_edge("tools", "agent")
        
        # Add memory for conversation persistence
        checkpointer = InMemorySaver()
        
        return workflow.compile(checkpointer=checkpointer)
    
    async def research_domain(self, domain: Domain, query: str) -> str:
        """
        Research a specific domain using available MCP tools.
        
        Args:
            domain: The domain to research
            query: Research query
            
        Returns:
            str: Research results
        """
        if not self.graph:
            raise RuntimeError("Agent not initialized. Call initialize() first.")
        
        # Create domain-specific system message
        system_message = f"""
        You are a expert PRD (Product Requirements Document) researcher specializing in {domain.value.replace('_', ' ').title()}.
        
        Your task is to research the following query using available tools:
        "{query}"
        
        Use Context7 for technical documentation and best practices.
        Use Firecrawl for market research and industry standards.
        
        Provide comprehensive, well-structured research findings that can inform PRD generation.
        """
        
        # Invoke the workflow
        config = {"configurable": {"thread_id": f"research_{domain.value}"}}
        
        result = await self.graph.ainvoke(
            {
                "messages": [
                    SystemMessage(content=system_message),
                    HumanMessage(content=query)
                ]
            },
            config=config
        )
        
        # Extract the final response
        if result["messages"]:
            return result["messages"][-1].content
        else:
            return "No research results obtained."
    
    async def generate_prd_section(self, section_name: str, context: str, requirements: str) -> str:
        """
        Generate a specific PRD section using the agent.
        
        Args:
            section_name: Name of the PRD section to generate
            context: Project context
            requirements: Specific requirements for this section
            
        Returns:
            str: Generated PRD section content
        """
        if not self.graph:
            raise RuntimeError("Agent not initialized. Call initialize() first.")
        
        system_message = f"""
        You are an expert technical writer specializing in Product Requirements Documents (PRDs).
        
        Generate a comprehensive {section_name} section for a PRD with the following context:
        
        Project Context: {context}
        
        Requirements: {requirements}
        
        Use available research tools to gather supporting information and industry best practices.
        
        Format the output as a well-structured markdown section with:
        - Clear headings and subheadings
        - Specific, actionable requirements
        - Technical details where appropriate
        - Industry standards and best practices
        """
        
        config = {"configurable": {"thread_id": f"prd_section_{section_name.lower()}"}}
        
        result = await self.graph.ainvoke(
            {
                "messages": [
                    SystemMessage(content=system_message),
                    HumanMessage(content=f"Generate the {section_name} section")
                ]
            },
            config=config
        )
        
        if result["messages"]:
            return result["messages"][-1].content
        else:
            return f"# {section_name}\n\n_Section could not be generated._"
    
    async def chat(self, message: str, thread_id: str = "default") -> str:
        """
        Chat with the PRD agent.
        
        Args:
            message: User message
            thread_id: Conversation thread ID
            
        Returns:
            str: Agent response
        """
        if not self.graph:
            raise RuntimeError("Agent not initialized. Call initialize() first.")
        
        config = {"configurable": {"thread_id": thread_id}}
        
        result = await self.graph.ainvoke(
            {"messages": [HumanMessage(content=message)]},
            config=config
        )
        
        if result["messages"]:
            return result["messages"][-1].content
        else:
            return "I couldn't generate a response."

    async def generate_prd_from_description(self, project_description: str, project_title: str = None) -> Dict[str, str]:
        """
        Generate complete PRD artifacts from a project description.
        
        Args:
            project_description: Description of the project/app to create PRD for
            project_title: Optional project title, will be extracted if not provided
            
        Returns:
            Dict[str, str]: Generated PRD artifacts (requirements.md, design.md, tasks.md)
        """
        print(f"🚀 Generating PRD from description: {project_description[:100]}...")
        
        # Analyze user input to extract project details
        user_input_engine = UserInputAnalysisEngine()
        analysis = user_input_engine.analyze(project_description)
        
        if not project_title:
            project_title = analysis.project_title
        
        print(f"📋 Project: {project_title}")
        print(f"🔍 Analysis completed - Completeness: {analysis.completeness_score:.1%}")
        
        # Create PRD state from analysis
        sample_questions = []
        for domain, requirements in analysis.requirements.items():
            for i, req in enumerate(requirements[:2]):  # Limit to 2 per domain
                sample_questions.append(
                    QuestionResponse(
                        question_id=len(sample_questions) + 1,
                        domain=domain,
                        question=f"What are the {domain.value.replace('_', ' ')} for this project?",
                        response=req,
                        mandatory=True,
                        research_needed=False
                    )
                )
        
        # Create domain mappings
        domain_mappings = {}
        for domain in Domain:
            domain_questions = [q for q in sample_questions if q.domain == domain]
            if domain_questions:
                domain_mappings[domain] = DomainMapping(
                    domain=domain,
                    questions=domain_questions,
                    completion_status=1.0,
                    research_results=[]
                )
        
        # Create PRD state
        prd_state = PRDGenerationState(
            project_title=project_title,
            questionnaire_responses=sample_questions,
            domain_mappings=domain_mappings,
            research_context={},
            validation_results={},
            generated_artifacts={},
            quality_gates={}
        )
        
        print("📦 Generating complete PRD package...")
        
        # Generate artifacts
        artifacts = await self.artifact_generator.generate_complete_prd_package(prd_state)
        
        # Save to files
        saved_files = self.artifact_generator.save_artifacts_to_files(artifacts, "outputs")
        
        # Run domain assessment
        print("📊 Running domain assessment...")
        domain_engine = DomainAssessmentEngine()
        assessment = domain_engine.assess(prd_state)
        
        # Save assessment
        with open("outputs/prd_assessment.txt", "w") as f:
            f.write(f"{project_title} - Domain Assessment\n")
            f.write("=" * (len(project_title) + 20) + "\n\n")
            f.write("Assessment conducted after PRD generation.\n\n")
            
            for domain, result in assessment.items():
                f.write(f"Domain: {domain}\n")
                f.write(f"Score: {result.score}\n")
                f.write(f"Findings: {result.findings}\n")
                f.write(f"Improvements: {result.improvement_suggestions}\n\n")
        
        print(f"✅ PRD generation completed! Files saved: {', '.join(saved_files)}")
        
        return artifacts

    async def validate_prd(self, prd_state: PRDGenerationState) -> Dict[str, Any]:
        """
        Validate the PRD for consistency and completeness.
        
        Args:
            prd_state: The current PRD generation state
            
        Returns:
            Dict[str, Any]: Validation report including scores and improvement plan
        """
        if not self.validation_checker:
            raise RuntimeError("Validation Checker not initialized. Call initialize() first.")

        # Generate comprehensive validation report
        report = await self.validation_checker.validate_prd_state(prd_state)

        # Convert to dictionary format for easier handling
        return {
            'overall_status': report.overall_status.value,
            'overall_score': report.overall_score,
            'category_scores': {r.check_name: r.score for r in report.validation_reports},
            'critical_issues': report.critical_issues,
            'improvement_plan': {'actions': report.improvement_plan},
            'quality_gates': report.quality_gates_passed
        }

    async def apply_improvements(self, prd_state: PRDGenerationState, improvement_plan: Dict[str, Any]) -> PRDGenerationState:
        """
        Apply improvements to the PRD state based on validation feedback.
        
        Args:
            prd_state: The current PRD generation state
            improvement_plan: The improvement plan from validation
            
        Returns:
            PRDGenerationState: Updated PRD state with improvements applied
        """
        if not self.validation_checker:
            raise RuntimeError("Validation Checker not initialized. Call initialize() first.")

        # Apply improvements using the validation checker
        # For now, this is a placeholder - the actual implementation would improve responses
        print("🔧 Improvement application not yet fully implemented - returning state as-is")
        return prd_state

    async def validate_and_improve_prd(self, prd_state: PRDGenerationState, max_iterations: int = 3) -> Dict[str, Any]:
        """
        Validate PRD and iteratively apply improvements until validation passes or max iterations reached.
        
        Args:
            prd_state: The current PRD generation state
            max_iterations: Maximum number of improvement iterations
            
        Returns:
            Dict[str, Any]: Final validation report and improved PRD state
        """
        current_state = prd_state
        iteration = 0
        
        while iteration < max_iterations:
            print(f"🔍 Validation iteration {iteration + 1}...")
            
            # Validate current state
            report = await self.validate_prd(current_state)
            
            # Check if validation passed
            overall_score = report.get('overall_score', 0.0)
            print(f"📊 Overall validation score: {overall_score:.2f}")
            
            if overall_score >= 0.8:  # 80% threshold for passing
                print("✅ Validation passed!")
                return {
                    'final_report': report,
                    'improved_state': current_state,
                    'iterations': iteration + 1,
                    'status': 'passed'
                }
            
            # Apply improvements if validation failed
            improvement_plan = report.get('improvement_plan', {})
            if improvement_plan and improvement_plan.get('actions'):
                print(f"🔧 Applying improvements...")
                current_state = await self.apply_improvements(current_state, improvement_plan)
            else:
                print("⚠️ No improvement plan available")
                break
            
            iteration += 1
        
        # Final validation after all iterations
        final_report = await self.validate_prd(current_state)
        final_score = final_report.get('overall_score', 0.0)
        
        return {
            'final_report': final_report,
            'improved_state': current_state,
            'iterations': iteration,
            'status': 'completed' if final_score >= 0.8 else 'needs_attention'
        }


async def main():
    """Demo function showing PRD agent usage."""
    agent = PRDAgent()
    
    # Initialize the agent
    if not await agent.initialize():
        print("Failed to initialize PRD agent")
        return
    
    print("\n🎉 PRD Agent initialized successfully!")
    print("Available tools:", [tool.name for tool in agent.available_tools])
    
    # Demo: Research a domain
    print("\n🔍 Demo: Researching API Integration domain...")
    try:
        research_result = await agent.research_domain(
            Domain.API_INTEGRATION,
            "Best practices for REST API design and integration patterns"
        )
        print("Research Result:", research_result[:500] + "..." if len(research_result) > 500 else research_result)
    except Exception as e:
        print(f"Research failed: {e}")
    
    # Demo: Generate PRD section
    print("\n📝 Demo: Generating PRD section...")
    try:
        prd_section = await agent.generate_prd_section(
            "API Requirements",
            "Mobile banking application with account management features",
            "REST API for account balance, transaction history, and fund transfers"
        )
        print("Generated Section:", prd_section[:500] + "..." if len(prd_section) > 500 else prd_section)
    except Exception as e:
        print(f"Section generation failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())
