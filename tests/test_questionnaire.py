#!/usr/bin/env python3
"""
Test cases for the 22-item questionnaire system
Following TDD principles - tests written before implementation
"""

import pytest
from unittest.mock import Mock, AsyncMock
from prd_agent.questionnaire import (
    QuestionnaireEngine,
    QUESTIONNAIRE_TEMPLATE,
    QuestionnaireResponse
)
from prd_agent.data_models import Domain, QuestionResponse, PRDGenerationState


class TestQuestionnaireTemplate:
    """Test the questionnaire template structure"""

    def test_questionnaire_template_exists(self):
        """Test that questionnaire template is properly defined"""
        assert QUESTIONNAIRE_TEMPLATE is not None
        assert isinstance(QUESTIONNAIRE_TEMPLATE, dict)

    def test_all_domains_covered(self):
        """Test that all 11 domains are covered in the template"""
        expected_domains = [
            Domain.FUNCTIONAL_REQUIREMENTS,
            Domain.APP_ARCHITECTURE,
            Domain.DATA_DESIGN,
            Domain.SECURITY_ACCESS,
            Domain.LEGAL_COMPLIANCE,
            Domain.PERFORMANCE_SCALABILITY,
            Domain.TESTING_QA,
            Domain.API_INTEGRATION,
            Domain.ERROR_OBSERVABILITY,
            Domain.DEPLOYMENT_ENVIRONMENTS,
            Domain.MAINTENANCE_LIFECYCLE
        ]
        
        for domain in expected_domains:
            assert domain in QUESTIONNAIRE_TEMPLATE
            assert isinstance(QUESTIONNAIRE_TEMPLATE[domain], list)
            assert len(QUESTIONNAIRE_TEMPLATE[domain]) > 0

    def test_total_questions_is_22(self):
        """Test that there are exactly 22 questions across all domains"""
        total_questions = sum(len(questions) for questions in QUESTIONNAIRE_TEMPLATE.values())
        assert total_questions == 22

    def test_question_structure(self):
        """Test that each question has the required structure"""
        for domain, questions in QUESTIONNAIRE_TEMPLATE.items():
            for question in questions:
                assert "id" in question
                assert "question" in question
                assert "mandatory" in question
                assert isinstance(question["id"], int)
                assert isinstance(question["question"], str)
                assert isinstance(question["mandatory"], bool)
                assert 1 <= question["id"] <= 22


class TestQuestionnaireResponse:
    """Test questionnaire response handling"""

    def test_questionnaire_response_creation(self):
        """Test creating QuestionnaireResponse objects"""
        response = QuestionnaireResponse(
            question_id=1,
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            question_text="What is the primary goal?",
            user_response="Build an AI agent",
            confidence_score=0.9,
            needs_research=True
        )
        
        assert response.question_id == 1
        assert response.domain == Domain.FUNCTIONAL_REQUIREMENTS
        assert response.question_text == "What is the primary goal?"
        assert response.user_response == "Build an AI agent"
        assert response.confidence_score == 0.9
        assert response.needs_research is True

    def test_questionnaire_response_defaults(self):
        """Test default values for QuestionnaireResponse"""
        response = QuestionnaireResponse(
            question_id=2,
            domain=Domain.DATA_DESIGN,
            question_text="How will data be stored?",
            user_response="In a database"
        )
        
        assert response.confidence_score == 1.0  # Default
        assert response.needs_research is False  # Default


class TestQuestionnaireEngine:
    """Test the questionnaire engine functionality"""

    def setup_method(self):
        """Set up test fixtures"""
        self.mock_llm = AsyncMock()
        self.mock_mcp_tools = {
            "context7": AsyncMock(),
            "firecrawl": AsyncMock()
        }
        self.engine = QuestionnaireEngine(self.mock_llm, self.mock_mcp_tools)

    def test_engine_initialization(self):
        """Test questionnaire engine initialization"""
        assert self.engine is not None
        assert self.engine.llm == self.mock_llm
        assert self.engine.mcp_tools == self.mock_mcp_tools

    @pytest.mark.asyncio
    async def test_ask_single_question(self):
        """Test asking a single question"""
        # Mock LLM response
        self.mock_llm.ainvoke.return_value = "Build an AI agent for PRD generation"
        
        question = {
            "id": 1,
            "question": "What is the primary goal?",
            "mandatory": True,
            "research_hints": ["AI agents", "automation"]
        }
        
        state = PRDGenerationState(project_title="Test Project")
        
        response = await self.engine.ask_question(question, Domain.FUNCTIONAL_REQUIREMENTS, state)
        
        assert response.question_id == 1
        assert response.domain == Domain.FUNCTIONAL_REQUIREMENTS
        assert response.question_text == "What is the primary goal?"
        assert response.user_response == "Build an AI agent for PRD generation"
        assert isinstance(response.confidence_score, float)

    @pytest.mark.asyncio
    async def test_conduct_full_questionnaire(self):
        """Test conducting the complete questionnaire"""
        # Mock LLM responses for each question
        self.mock_llm.ainvoke.return_value = "Test response"
        
        project_context = "Build an AI agent for automated PRD generation"
        
        final_state = await self.engine.conduct_questionnaire(project_context)
        
        assert isinstance(final_state, PRDGenerationState)
        assert final_state.project_title == project_context
        assert len(final_state.questionnaire_responses) == 22
        assert len(final_state.domain_mappings) == 11

    @pytest.mark.asyncio
    async def test_mandatory_questions_validation(self):
        """Test validation of mandatory questions"""
        # Mock LLM to return empty response for mandatory question
        self.mock_llm.ainvoke.return_value = ""
        
        question = {
            "id": 1,
            "question": "What is the primary goal?",
            "mandatory": True,
            "research_hints": []
        }
        
        state = PRDGenerationState(project_title="Test Project")
        
        with pytest.raises(ValueError, match="Mandatory question.*cannot be empty"):
            await self.engine.ask_question(question, Domain.FUNCTIONAL_REQUIREMENTS, state)

    @pytest.mark.asyncio
    async def test_research_trigger_on_low_confidence(self):
        """Test that research is triggered when confidence is low"""
        # Mock LLM response with low confidence indicator
        self.mock_llm.ainvoke.return_value = "I'm not sure about this topic"
        
        question = {
            "id": 1,
            "question": "What security frameworks should be used?",
            "mandatory": True,
            "research_hints": ["security frameworks", "OWASP"]
        }
        
        state = PRDGenerationState(project_title="Test Project")
        
        response = await self.engine.ask_question(question, Domain.SECURITY_ACCESS, state)
        
        assert response.needs_research is True
        assert response.confidence_score < 0.7

    def test_calculate_domain_completion(self):
        """Test calculation of domain completion percentage"""
        responses = [
            QuestionnaireResponse(1, Domain.FUNCTIONAL_REQUIREMENTS, "Q1", "Answer1"),
            QuestionnaireResponse(2, Domain.FUNCTIONAL_REQUIREMENTS, "Q2", "Answer2"),
            QuestionnaireResponse(3, Domain.FUNCTIONAL_REQUIREMENTS, "Q3", "")  # Empty answer
        ]
        
        completion = self.engine.calculate_domain_completion(responses)
        
        # 2 out of 3 questions answered = 0.67 (rounded)
        assert 0.65 <= completion <= 0.70

    def test_identify_research_needs(self):
        """Test identification of questions needing research"""
        responses = [
            QuestionnaireResponse(1, Domain.FUNCTIONAL_REQUIREMENTS, "Q1", "Answer1", needs_research=False),
            QuestionnaireResponse(2, Domain.SECURITY_ACCESS, "Q2", "Answer2", needs_research=True),
            QuestionnaireResponse(3, Domain.DATA_DESIGN, "Q3", "Answer3", needs_research=True)
        ]
        
        research_needed = self.engine.identify_research_needs(responses)
        
        assert len(research_needed) == 2
        assert research_needed[0].question_id == 2
        assert research_needed[1].question_id == 3


class TestQuestionnaireIntegration:
    """Integration tests for questionnaire functionality"""

    @pytest.mark.asyncio
    async def test_end_to_end_questionnaire_flow(self):
        """Test complete questionnaire flow from start to finish"""
        # Setup mocks
        mock_llm = AsyncMock()
        mock_mcp_tools = {"context7": AsyncMock(), "firecrawl": AsyncMock()}
        
        # Mock LLM to provide responses for all 22 questions
        responses = [
            "Build an AI-powered automation tool",  # Q1
            "Software engineers and product managers",  # Q2
            "Web and mobile platforms",  # Q3
            "Microservices architecture for scalability",  # Q4
            "Python, FastAPI, React, PostgreSQL",  # Q5
            "User data, project data, and configuration settings",  # Q6
            "PostgreSQL database with REST API access",  # Q7
            "OAuth 2.0 and role-based access control",  # Q8
            "GDPR compliance with data encryption",  # Q9
            "GDPR and SOC 2 compliance required",  # Q10
            "Comprehensive audit logging for all operations",  # Q11
            "Sub-200ms response time, 1000 concurrent users",  # Q12
            "Horizontal scaling with load balancers",  # Q13
            "Unit, integration, and end-to-end testing",  # Q14
            "95% test coverage and automated quality gates",  # Q15
            "Integration with Slack, GitHub, and email services",  # Q16
            "REST API for project management and notifications",  # Q17
            "Structured logging with error tracking and monitoring",  # Q18
            "Prometheus metrics with Grafana dashboards",  # Q19
            "Development, staging, and production environments",  # Q20
            "Docker containers deployed on Kubernetes",  # Q21
            "24/7 support with regular updates and maintenance"  # Q22
        ]
        mock_llm.ainvoke.side_effect = responses
        
        engine = QuestionnaireEngine(mock_llm, mock_mcp_tools)
        
        # Run questionnaire
        final_state = await engine.conduct_questionnaire("AI PRD Generation Tool")
        
        # Verify results
        assert final_state.project_title == "AI PRD Generation Tool"
        assert len(final_state.questionnaire_responses) == 22
        
        # Verify domain mappings are created
        assert len(final_state.domain_mappings) == 11  # All 11 domains
        
        # Verify all domains have questions
        for domain, mapping in final_state.domain_mappings.items():
            assert len(mapping.questions) > 0
            assert 0.0 <= mapping.completion_status <= 1.0

    def test_questionnaire_template_consistency(self):
        """Test that questionnaire template is internally consistent"""
        question_ids = set()
        
        for domain, questions in QUESTIONNAIRE_TEMPLATE.items():
            for question in questions:
                # Check for duplicate question IDs
                assert question["id"] not in question_ids, f"Duplicate question ID: {question['id']}"
                question_ids.add(question["id"])
                
                # Check question structure
                assert len(question["question"]) > 0, f"Empty question text for ID {question['id']}"
                assert isinstance(question.get("research_hints", []), list)
        
        # Verify we have exactly questions 1-22
        assert question_ids == set(range(1, 23))
