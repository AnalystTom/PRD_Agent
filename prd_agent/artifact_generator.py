"""Artifact Generation Module for PRD Automation

This module generates comprehensive PRD artifacts (requirements.md, design.md, tasks.md)
based on research results and questionnaire responses.
"""

import asyncio
import datetime
from typing import Dict, List
from .data_models import PRDGenerationState, Domain, QuestionResponse, ResearchResult
from langchain_core.messages import HumanMessage, SystemMessage

class ArtifactGenerator:
    """Generates comprehensive PRD artifacts based on research and state"""

    def __init__(self, llm):
        self.llm = llm

    async def generate_requirements_md(self, state: PRDGenerationState) -> str:
        """Generate comprehensive requirements.md document"""
        print(f"📝 Generating requirements.md for {state.project_title}...")
        
        # Build context for requirements generation
        context = self._build_requirements_context(state)
        
        prompt = f"""
        You are an expert technical writer specializing in Product Requirements Documents.
        
        Generate a comprehensive requirements.md document for:
        Project: {state.project_title}
        
        Context:
        {context}
        
        Generate a well-structured requirements document with:
        1. Executive Summary
        2. Functional Requirements (organized by domain)
        3. Non-Functional Requirements
        4. Technical Requirements
        5. Security & Compliance Requirements
        6. Acceptance Criteria
        7. Constraints and Assumptions
        
        Use the research findings to support each requirement with industry best practices.
        Format as professional markdown with clear sections and actionable requirements.
        """
        
        response = await self.llm.ainvoke(prompt)
        return response.content if hasattr(response, 'content') else str(response)

    async def generate_design_md(self, state: PRDGenerationState) -> str:
        """Generate comprehensive design.md document"""
        print(f"🏗️ Generating design.md for {state.project_title}...")
        
        # Build context for design generation
        context = self._build_design_context(state)
        
        prompt = f"""
        You are an expert system architect and technical designer.
        
        Generate a comprehensive design.md document for:
        Project: {state.project_title}
        
        Context:
        {context}
        
        Generate a detailed design document with:
        1. System Architecture Overview
        2. Component Design
        3. Data Architecture
        4. API Design
        5. Security Architecture
        6. Infrastructure Design
        7. Technology Stack
        8. Design Patterns and Principles
        
        Use the research findings to justify architectural decisions with industry standards.
        Include mermaid diagrams where appropriate.
        Format as professional markdown with clear sections.
        """
        
        response = await self.llm.ainvoke(prompt)
        return response.content if hasattr(response, 'content') else str(response)

    async def generate_tasks_md(self, state: PRDGenerationState) -> str:
        """Generate comprehensive tasks.md document"""
        print(f"📋 Generating tasks.md for {state.project_title}...")
        
        # Build context for tasks generation
        context = self._build_tasks_context(state)
        
        prompt = f"""
        You are an expert project manager and technical lead.
        
        Generate a comprehensive tasks.md document for:
        Project: {state.project_title}
        
        Context:
        {context}
        
        Generate a detailed task breakdown with:
        1. Project Timeline (with Gantt chart in mermaid)
        2. Development Phases
        3. Task Dependencies
        4. Resource Allocation
        5. Risk Management
        6. Quality Gates
        7. Testing Strategy
        8. Deployment Plan
        
        Break down tasks into actionable items with estimates and dependencies.
        Include milestone tracking and deliverables.
        Format as professional markdown with clear sections.
        """
        
        response = await self.llm.ainvoke(prompt)
        return response.content if hasattr(response, 'content') else str(response)

    def _build_requirements_context(self, state: PRDGenerationState) -> str:
        """Build context for requirements document generation"""
        context = f"Project: {state.project_title}\n\n"
        context += "Questionnaire Responses:\n"
        
        # Group responses by domain
        for domain, mapping in state.domain_mappings.items():
            context += f"\n{domain.value.replace('_', ' ').title()}:\n"
            for question in mapping.questions:
                context += f"- Q: {question.question}\n"
                context += f"  A: {question.response}\n"
        
        # Add research findings
        if state.research_context:
            context += "\nResearch Findings:\n"
            for domain, results in state.research_context.items():
                context += f"\n{domain}:\n"
                for result in results[:3]:  # Limit to top 3 results per domain
                    context += f"- {result.content[:200]}...\n"
        
        return context

    def _build_design_context(self, state: PRDGenerationState) -> str:
        """Build context for design document generation"""
        context = f"Project: {state.project_title}\n\n"
        
        # Focus on architecture and technical domains
        technical_domains = [
            Domain.APP_ARCHITECTURE,
            Domain.DATA_DESIGN,
            Domain.SECURITY_ACCESS,
            Domain.API_INTEGRATION,
            Domain.PERFORMANCE_SCALABILITY
        ]
        
        context += "Technical Requirements:\n"
        for domain in technical_domains:
            if domain in state.domain_mappings:
                mapping = state.domain_mappings[domain]
                context += f"\n{domain.value.replace('_', ' ').title()}:\n"
                for question in mapping.questions:
                    context += f"- {question.response}\n"
        
        # Add relevant research
        if state.research_context:
            context += "\nTechnical Research:\n"
            for domain, results in state.research_context.items():
                if any(tech_domain.value in domain.lower() for tech_domain in technical_domains):
                    for result in results[:2]:
                        context += f"- {result.content[:150]}...\n"
        
        return context

    def _build_tasks_context(self, state: PRDGenerationState) -> str:
        """Build context for tasks document generation"""
        context = f"Project: {state.project_title}\n\n"
        
        # Focus on implementation and testing domains
        implementation_domains = [
            Domain.TESTING_QA,
            Domain.DEPLOYMENT_ENVIRONMENTS,
            Domain.MAINTENANCE_LIFECYCLE,
            Domain.ERROR_OBSERVABILITY
        ]
        
        context += "Implementation Requirements:\n"
        for domain in implementation_domains:
            if domain in state.domain_mappings:
                mapping = state.domain_mappings[domain]
                context += f"\n{domain.value.replace('_', ' ').title()}:\n"
                for question in mapping.questions:
                    context += f"- {question.response}\n"
        
        # Add project scope from functional requirements
        if Domain.FUNCTIONAL_REQUIREMENTS in state.domain_mappings:
            context += "\nProject Scope:\n"
            functional_mapping = state.domain_mappings[Domain.FUNCTIONAL_REQUIREMENTS]
            for question in functional_mapping.questions:
                context += f"- {question.response}\n"
        
        return context

    async def generate_complete_prd_package(self, state: PRDGenerationState) -> Dict[str, str]:
        """Generate all three PRD documents as a complete package"""
        print(f"📦 Generating complete PRD package for {state.project_title}...")
        
        # Generate all documents concurrently
        requirements_task = self.generate_requirements_md(state)
        design_task = self.generate_design_md(state)
        tasks_task = self.generate_tasks_md(state)
        
        # Wait for all to complete
        requirements, design, tasks = await asyncio.gather(
            requirements_task, design_task, tasks_task
        )
        
        return {
            "requirements.md": requirements,
            "design.md": design,
            "tasks.md": tasks
        }

    def save_artifacts_to_files(self, artifacts: Dict[str, str], output_dir: str = ".") -> List[str]:
        """Save generated artifacts to files"""
        import os
        
        saved_files = []
        
        for filename, content in artifacts.items():
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            saved_files.append(filepath)
            print(f"💾 Saved {filename} ({len(content)} characters)")
        
        return saved_files
