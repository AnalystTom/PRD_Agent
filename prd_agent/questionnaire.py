from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import asyncio

from .data_models import Domain, QuestionResponse, DomainMapping, PRDGenerationState


@dataclass 
class QuestionnaireResponse:
    """Response to a single questionnaire question"""
    question_id: int
    domain: Domain
    question_text: str
    user_response: str
    confidence_score: float = 1.0
    needs_research: bool = False


# The comprehensive 22-item questionnaire template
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
    Domain.APP_ARCHITECTURE: [
        {
            "id": 4,
            "question": "What architectural pattern (monolith, microservices, serverless) best fits your needs?",
            "mandatory": True,
            "research_hints": ["architectural patterns", "scalability requirements"]
        },
        {
            "id": 5,
            "question": "Which tech stack (languages, frameworks, libraries) will be used?",
            "mandatory": True,
            "research_hints": ["technology selection", "framework comparison"]
        }
    ],
    Domain.DATA_DESIGN: [
        {
            "id": 6,
            "question": "What types of data will the application store and process?",
            "mandatory": True,
            "research_hints": ["data modeling", "data types", "schema design"]
        },
        {
            "id": 7,
            "question": "How will data be structured, stored, and accessed (databases, file systems, APIs)?",
            "mandatory": True,
            "research_hints": ["database selection", "data access patterns"]
        }
    ],
    Domain.SECURITY_ACCESS: [
        {
            "id": 8,
            "question": "What authentication and authorization mechanisms are required?",
            "mandatory": True,
            "research_hints": ["authentication methods", "authorization frameworks", "security standards"]
        },
        {
            "id": 9,
            "question": "What are the data protection and privacy requirements?",
            "mandatory": True,
            "research_hints": ["data protection", "privacy regulations", "encryption"]
        }
    ],
    Domain.LEGAL_COMPLIANCE: [
        {
            "id": 10,
            "question": "Which legal and regulatory requirements must be met (GDPR, HIPAA, etc.)?",
            "mandatory": True,
            "research_hints": ["compliance frameworks", "regulatory requirements"]
        },
        {
            "id": 11,
            "question": "What audit and logging requirements exist?",
            "mandatory": False,
            "research_hints": ["audit logging", "compliance monitoring"]
        }
    ],
    Domain.PERFORMANCE_SCALABILITY: [
        {
            "id": 12,
            "question": "What are the expected performance requirements (response time, throughput)?",
            "mandatory": True,
            "research_hints": ["performance benchmarks", "SLA requirements"]
        },
        {
            "id": 13,
            "question": "How should the system scale (horizontal, vertical, auto-scaling)?",
            "mandatory": True,
            "research_hints": ["scalability patterns", "load balancing"]
        }
    ],
    Domain.TESTING_QA: [
        {
            "id": 14,
            "question": "What testing strategies will be employed (unit, integration, end-to-end)?",
            "mandatory": True,
            "research_hints": ["testing frameworks", "QA methodologies"]
        },
        {
            "id": 15,
            "question": "What are the quality gates and acceptance criteria?",
            "mandatory": True,
            "research_hints": ["quality metrics", "acceptance testing"]
        }
    ],
    Domain.API_INTEGRATION: [
        {
            "id": 16,
            "question": "What external APIs or services need to be integrated?",
            "mandatory": False,
            "research_hints": ["API integration patterns", "third-party services"]
        },
        {
            "id": 17,
            "question": "What APIs will this system expose to other services?",
            "mandatory": False,
            "research_hints": ["API design", "service interfaces"]
        }
    ],
    Domain.ERROR_OBSERVABILITY: [
        {
            "id": 18,
            "question": "How will errors be handled, logged, and monitored?",
            "mandatory": True,
            "research_hints": ["error handling", "logging frameworks", "monitoring tools"]
        },
        {
            "id": 19,
            "question": "What observability and alerting mechanisms are needed?",
            "mandatory": True,
            "research_hints": ["observability tools", "alerting systems"]
        }
    ],
    Domain.DEPLOYMENT_ENVIRONMENTS: [
        {
            "id": 20,
            "question": "What deployment environments are required (dev, staging, prod)?",
            "mandatory": True,
            "research_hints": ["deployment strategies", "environment management"]
        },
        {
            "id": 21,
            "question": "How will the application be packaged and deployed (containers, cloud, on-premise)?",
            "mandatory": True,
            "research_hints": ["containerization", "deployment platforms"]
        }
    ],
    Domain.MAINTENANCE_LIFECYCLE: [
        {
            "id": 22,
            "question": "What are the long-term maintenance and support requirements?",
            "mandatory": False,
            "research_hints": ["maintenance planning", "support processes"]
        }
    ]
}


class QuestionnaireEngine:
    """Engine for conducting the 22-item adaptive questionnaire"""
    
    def __init__(self, llm, mcp_tools: Dict[str, Any]):
        self.llm = llm
        self.mcp_tools = mcp_tools
    
    async def conduct_questionnaire(self, project_context: str) -> PRDGenerationState:
        """Execute the complete questionnaire workflow"""
        state = PRDGenerationState(project_title=project_context)
        
        for domain, questions in QUESTIONNAIRE_TEMPLATE.items():
            domain_responses = []
            
            for question_data in questions:
                try:
                    response = await self.ask_question(question_data, domain, state)
                    domain_responses.append(response)
                    
                    # Convert to QuestionResponse for state storage
                    question_response = QuestionResponse(
                        question_id=response.question_id,
                        domain=response.domain,
                        question=response.question_text,
                        response=response.user_response,
                        mandatory=question_data["mandatory"],
                        research_needed=response.needs_research
                    )
                    state.questionnaire_responses.append(question_response)
                    
                except Exception as e:
                    print(f"Error processing question {question_data['id']}: {e}")
                    continue
            
            # Create domain mapping
            completion_status = self.calculate_domain_completion(domain_responses)
            state.domain_mappings[domain] = DomainMapping(
                domain=domain,
                questions=[QuestionResponse(
                    question_id=r.question_id,
                    domain=r.domain,
                    question=r.question_text,
                    response=r.user_response,
                    mandatory=QUESTIONNAIRE_TEMPLATE[domain][i]["mandatory"],
                    research_needed=r.needs_research
                ) for i, r in enumerate(domain_responses)],
                completion_status=completion_status
            )
        
        return state
    
    async def ask_question(self, question_data: Dict, domain: Domain, state: PRDGenerationState) -> QuestionnaireResponse:
        """Ask a single question and process the response"""
        question_text = question_data["question"]
        question_id = question_data["id"]
        is_mandatory = question_data["mandatory"]
        
        # Construct prompt with context
        prompt = f"""
        Project Context: {state.project_title}
        Domain: {domain.value.replace('_', ' ').title()}
        
        Question: {question_text}
        
        Please provide a detailed and specific answer for this PRD question.
        Consider the project context when answering.
        """
        
        # Get LLM response
        response_text = await self.llm.ainvoke(prompt)
        
        # Validate mandatory questions
        if is_mandatory and (not response_text or response_text.strip() == ""):
            raise ValueError(f"Mandatory question {question_id} cannot be empty")
        
        # Assess confidence and research needs
        confidence_score = self._assess_confidence(response_text)
        needs_research = confidence_score < 0.7 or self._contains_uncertainty_indicators(response_text)
        
        return QuestionnaireResponse(
            question_id=question_id,
            domain=domain,
            question_text=question_text,
            user_response=response_text,
            confidence_score=confidence_score,
            needs_research=needs_research
        )
    
    def calculate_domain_completion(self, responses: List[QuestionnaireResponse]) -> float:
        """Calculate completion percentage for a domain"""
        if not responses:
            return 0.0
        
        answered_count = sum(1 for r in responses if r.user_response and r.user_response.strip())
        return answered_count / len(responses)
    
    def identify_research_needs(self, responses: List[QuestionnaireResponse]) -> List[QuestionnaireResponse]:
        """Identify questions that need additional research"""
        return [r for r in responses if r.needs_research]
    
    def _assess_confidence(self, response_text: str) -> float:
        """Assess confidence level of the response"""
        if not response_text or len(response_text.strip()) < 10:
            return 0.3
        
        # Simple heuristic based on response length and content
        uncertainty_indicators = ["not sure", "maybe", "possibly", "might", "unclear", "uncertain"]
        
        if any(indicator in response_text.lower() for indicator in uncertainty_indicators):
            return 0.5
        
        if len(response_text.split()) > 20:  # Detailed response
            return 0.9
        elif len(response_text.split()) > 5:  # Basic response
            return 0.7
        else:
            return 0.6
    
    def _contains_uncertainty_indicators(self, text: str) -> bool:
        """Check if text contains uncertainty indicators"""
        uncertainty_phrases = [
            "not sure", "uncertain", "unclear", "might need", "possibly",
            "maybe", "could be", "perhaps", "I think", "probably"
        ]
        
        text_lower = text.lower()
        return any(phrase in text_lower for phrase in uncertainty_phrases)
