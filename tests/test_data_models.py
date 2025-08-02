#!/usr/bin/env python3
"""
Test cases for PRD Agent data models
Following TDD principles - tests written before implementation
"""

import pytest
from pydantic import ValidationError
from prd_agent.data_models import (
    Domain,
    QuestionResponse,
    ResearchResult,
    DomainMapping,
    PRDGenerationState
)


class TestDomain:
    """Test Domain enum"""

    def test_domain_enum_values(self):
        """Test that all expected domain values exist"""
        expected_domains = [
            "functional_requirements",
            "app_architecture", 
            "data_design",
            "security_access",
            "legal_compliance",
            "performance_scalability",
            "testing_qa",
            "api_integration",
            "error_observability",
            "deployment_environments",
            "maintenance_lifecycle"
        ]
        
        for domain_value in expected_domains:
            assert hasattr(Domain, domain_value.upper())
            assert Domain[domain_value.upper()].value == domain_value


class TestQuestionResponse:
    """Test QuestionResponse model"""

    def test_valid_question_response(self):
        """Test creating a valid QuestionResponse"""
        response = QuestionResponse(
            question_id=1,
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            question="What is the primary goal?",
            response="Build an AI agent",
            mandatory=True,
            research_needed=False
        )
        
        assert response.question_id == 1
        assert response.domain == Domain.FUNCTIONAL_REQUIREMENTS
        assert response.question == "What is the primary goal?"
        assert response.response == "Build an AI agent"
        assert response.mandatory is True
        assert response.research_needed is False

    def test_question_response_defaults(self):
        """Test QuestionResponse default values"""
        response = QuestionResponse(
            question_id=2,
            domain=Domain.DATA_DESIGN,
            question="How will data be stored?",
            response="In a database"
        )
        
        assert response.mandatory is True  # Default
        assert response.research_needed is False  # Default

    def test_invalid_question_id(self):
        """Test validation of question_id range"""
        with pytest.raises(ValidationError):
            QuestionResponse(
                question_id=0,  # Should be 1-22
                domain=Domain.FUNCTIONAL_REQUIREMENTS,
                question="Test question",
                response="Test response"
            )


class TestResearchResult:
    """Test ResearchResult model"""

    def test_valid_research_result(self):
        """Test creating a valid ResearchResult"""
        result = ResearchResult(
            source="context7",
            query="AI agent frameworks",
            content="LangChain is a popular framework...",
            relevance_score=0.85,
            citations=["https://langchain.com", "https://github.com/langchain-ai/langchain"]
        )
        
        assert result.source == "context7"
        assert result.query == "AI agent frameworks"
        assert result.relevance_score == 0.85
        assert len(result.citations) == 2

    def test_research_result_defaults(self):
        """Test ResearchResult default values"""
        result = ResearchResult(
            source="firecrawl",
            query="test query",
            content="test content",
            relevance_score=0.5
        )
        
        assert result.citations == []  # Default empty list

    def test_invalid_source(self):
        """Test validation of source field"""
        with pytest.raises(ValidationError):
            ResearchResult(
                source="invalid_source",  # Should be "context7" or "firecrawl"
                query="test",
                content="test",
                relevance_score=0.5
            )


class TestDomainMapping:
    """Test DomainMapping model"""

    def test_valid_domain_mapping(self):
        """Test creating a valid DomainMapping"""
        questions = [
            QuestionResponse(
                question_id=1,
                domain=Domain.FUNCTIONAL_REQUIREMENTS,
                question="What is the goal?",
                response="Build AI agent"
            )
        ]
        
        mapping = DomainMapping(
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            questions=questions,
            completion_status=1.0
        )
        
        assert mapping.domain == Domain.FUNCTIONAL_REQUIREMENTS
        assert len(mapping.questions) == 1
        assert mapping.completion_status == 1.0
        assert mapping.research_results == []  # Default

    def test_completion_status_range(self):
        """Test completion_status validation"""
        questions = [
            QuestionResponse(
                question_id=1,
                domain=Domain.FUNCTIONAL_REQUIREMENTS,
                question="Test",
                response="Test"
            )
        ]
        
        # Valid range (0.0 to 1.0)
        mapping = DomainMapping(
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            questions=questions,
            completion_status=0.5
        )
        assert mapping.completion_status == 0.5


class TestPRDGenerationState:
    """Test PRDGenerationState model"""

    def test_valid_prd_generation_state(self):
        """Test creating a valid PRDGenerationState"""
        state = PRDGenerationState(
            project_title="AI Agent Project"
        )
        
        assert state.project_title == "AI Agent Project"
        assert state.questionnaire_responses == []
        assert state.domain_mappings == {}
        assert state.research_context == {}
        assert state.validation_results == {}
        assert state.generated_artifacts == {}
        assert state.quality_gates == {}

    def test_prd_state_with_data(self):
        """Test PRDGenerationState with populated data"""
        response = QuestionResponse(
            question_id=1,
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            question="What is the goal?",
            response="Build AI agent"
        )
        
        mapping = DomainMapping(
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            questions=[response],
            completion_status=1.0
        )
        
        state = PRDGenerationState(
            project_title="Test Project",
            questionnaire_responses=[response],
            domain_mappings={Domain.FUNCTIONAL_REQUIREMENTS: mapping}
        )
        
        assert len(state.questionnaire_responses) == 1
        assert Domain.FUNCTIONAL_REQUIREMENTS in state.domain_mappings
        assert state.domain_mappings[Domain.FUNCTIONAL_REQUIREMENTS].completion_status == 1.0


class TestIntegration:
    """Integration tests for data models working together"""

    def test_complete_prd_workflow_data(self):
        """Test complete PRD generation workflow data flow"""
        # Create questions
        questions = [
            QuestionResponse(
                question_id=1,
                domain=Domain.FUNCTIONAL_REQUIREMENTS,
                question="What is the primary goal?",
                response="Build an AI agent for PRD generation",
                research_needed=True
            ),
            QuestionResponse(
                question_id=2,
                domain=Domain.FUNCTIONAL_REQUIREMENTS,
                question="Who are the users?",
                response="Software engineers and product managers"
            )
        ]
        
        # Create research results
        research = [
            ResearchResult(
                source="context7",
                query="AI agent frameworks",
                content="LangChain provides tools for building AI agents...",
                relevance_score=0.9,
                citations=["https://langchain.com"]
            ),
            ResearchResult(
                source="firecrawl",
                query="PRD best practices",
                content="Product Requirements Documents should include...",
                relevance_score=0.8,
                citations=["https://productplan.com/glossary/prd/"]
            )
        ]
        
        # Create domain mapping
        domain_mapping = DomainMapping(
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            questions=questions,
            completion_status=1.0,
            research_results=research
        )
        
        # Create full PRD state
        prd_state = PRDGenerationState(
            project_title="MCP-Driven AI Engineering Agent",
            questionnaire_responses=questions,
            domain_mappings={Domain.FUNCTIONAL_REQUIREMENTS: domain_mapping},
            research_context={"functional_requirements": research},
            validation_results={"completeness": True, "consistency": True},
            generated_artifacts={"requirements.md": "# Requirements...", "design.md": "# Design..."},
            quality_gates={"completeness": True, "feasibility": True}
        )
        
        # Verify the complete structure
        assert prd_state.project_title == "MCP-Driven AI Engineering Agent"
        assert len(prd_state.questionnaire_responses) == 2
        assert len(prd_state.domain_mappings) == 1
        assert len(prd_state.research_context["functional_requirements"]) == 2
        assert prd_state.validation_results["completeness"] is True
        assert len(prd_state.generated_artifacts) == 2
        assert prd_state.quality_gates["completeness"] is True
