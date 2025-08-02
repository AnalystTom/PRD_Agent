from pydantic import BaseModel, Field
from typing import List, Dict, Literal
from enum import Enum

# Define the domains as an enumeration
class Domain(str, Enum):
    FUNCTIONAL_REQUIREMENTS = "functional_requirements"
    NON_FUNCTIONAL_REQUIREMENTS = "non_functional_requirements"
    API_INTEGRATION = "api_integration"
    DATA_MODEL = "data_model"
    SECURITY = "security"
    APP_ARCHITECTURE = "app_architecture"
    DATA_DESIGN = "data_design"
    SECURITY_ACCESS = "security_access"
    LEGAL_COMPLIANCE = "legal_compliance"
    PERFORMANCE_SCALABILITY = "performance_scalability"
    TESTING_QA = "testing_qa"
    ERROR_OBSERVABILITY = "error_observability"
    DEPLOYMENT_ENVIRONMENTS = "deployment_environments"
    MAINTENANCE_LIFECYCLE = "maintenance_lifecycle"

# Define a schema for question responses
class QuestionResponse(BaseModel):
    question_id: int = Field(..., description="Question number (1-22)", gt=0, lt=23)
    domain: Domain = Field(..., description="Associated domain")
    question: str = Field(..., description="The question text")
    response: str = Field(..., description="User's response")
    mandatory: bool = Field(default=True, description="Whether response is required")
    research_needed: bool = Field(default=False, description="Whether external research is needed")

# Research result schema
class ResearchResult(BaseModel):
    source: Literal["context7", "firecrawl"] = Field(..., description="Research source")
    query: str = Field(..., description="Research query")
    content: str = Field(..., description="Retrieved content")
    relevance_score: float = Field(..., description="Relevance to question")
    citations: List[str] = Field(default=[], description="Source citations")

# Mapping questions to domains
class DomainMapping(BaseModel):
    domain: Domain = Field(..., description="Domain category")
    questions: List[QuestionResponse] = Field(..., description="Questions in this domain")
    completion_status: float = Field(..., ge=0.0, le=1.0, description="Percentage complete")
    research_results: List[ResearchResult] = Field(default=[], description="Associated research")

# Overall PRD state during generation
class PRDGenerationState(BaseModel):
    project_title: str = Field(..., description="Project title")
    questionnaire_responses: List[QuestionResponse] = Field(default=[], description="All responses")
    domain_mappings: Dict[Domain, DomainMapping] = Field(default={}, description="Organized by domain")
    research_context: Dict[str, List[ResearchResult]] = Field(default={}, description="Research results")
    validation_results: Dict[str, bool] = Field(default={}, description="Validation status")
    generated_artifacts: Dict[str, str] = Field(default={}, description="Generated documents")
    quality_gates: Dict[str, bool] = Field(default={}, description="Quality gate status")
