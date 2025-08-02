from typing import Dict, List
from dataclasses import dataclass
from .data_models import PRDGenerationState, Domain, QuestionResponse

@dataclass
class DomainAssessmentResult:
    """Stores the results of domain assessment."""
    domain: Domain
    score: float
    findings: List[str]
    improvement_suggestions: List[str]

class DomainValidator:
    """Abstract base class for domain-specific validation logic."""

    def validate(self, responses: List[QuestionResponse]) -> DomainAssessmentResult:
        """Validate responses for a specific domain."""
        raise NotImplementedError("Implement in subclass")

class FunctionalRequirementsValidator(DomainValidator):
    """Validator for Functional Requirements domain."""

    def validate(self, responses: List[QuestionResponse]) -> DomainAssessmentResult:
        """Validate Functional Requirements responses."""
        findings = []
        improvement_suggestions = []
        score = 1.0
        
        if not responses:
            findings.append("No functional requirements defined")
            improvement_suggestions.append("Define core system functions and user interactions")
            score = 0.1
        else:
            # Check coverage
            required_areas = ['user_interactions', 'core_features', 'workflows', 'business_logic']
            covered_areas = []
            
            for response in responses:
                if any(area in response.response.lower() for area in ['user', 'interaction', 'interface']):
                    covered_areas.append('user_interactions')
                if any(area in response.response.lower() for area in ['feature', 'function', 'capability']):
                    covered_areas.append('core_features')
                if any(area in response.response.lower() for area in ['workflow', 'process', 'flow']):
                    covered_areas.append('workflows')
                if any(area in response.response.lower() for area in ['business', 'logic', 'rule']):
                    covered_areas.append('business_logic')
            
            coverage = len(set(covered_areas)) / len(required_areas)
            score = coverage
            
            if coverage >= 0.8:
                findings.append("Comprehensive functional requirements coverage")
            elif coverage >= 0.6:
                findings.append("Good functional requirements coverage with some gaps")
                improvement_suggestions.append("Expand on missing functional areas")
            else:
                findings.append("Limited functional requirements coverage")
                improvement_suggestions.append("Define more detailed user interactions and core features")
        
        return DomainAssessmentResult(
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            score=score,
            findings=findings,
            improvement_suggestions=improvement_suggestions
        )

class NonFunctionalRequirementsValidator(DomainValidator):
    """Validator for Non-Functional Requirements domain."""

    def validate(self, responses: List[QuestionResponse]) -> DomainAssessmentResult:
        """Validate Non-Functional Requirements responses."""
        findings = []
        improvement_suggestions = []
        score = 1.0
        
        if not responses:
            findings.append("No non-functional requirements defined")
            improvement_suggestions.append("Define performance, security, and scalability requirements")
            score = 0.1
        else:
            # Check for key NFR areas
            required_nfrs = ['performance', 'security', 'scalability', 'availability', 'usability']
            covered_nfrs = []
            
            for response in responses:
                content = response.response.lower()
                if any(nfr in content for nfr in ['performance', 'speed', 'latency', 'throughput']):
                    covered_nfrs.append('performance')
                if any(nfr in content for nfr in ['security', 'authentication', 'authorization', 'encryption']):
                    covered_nfrs.append('security')
                if any(nfr in content for nfr in ['scalability', 'scale', 'capacity', 'load']):
                    covered_nfrs.append('scalability')
                if any(nfr in content for nfr in ['availability', 'uptime', 'reliability']):
                    covered_nfrs.append('availability')
                if any(nfr in content for nfr in ['usability', 'user experience', 'accessibility']):
                    covered_nfrs.append('usability')
            
            coverage = len(set(covered_nfrs)) / len(required_nfrs)
            score = coverage
            
            if coverage >= 0.8:
                findings.append("Comprehensive non-functional requirements coverage")
            else:
                findings.append(f"Non-functional requirements coverage: {coverage:.1%}")
                missing_nfrs = [nfr for nfr in required_nfrs if nfr not in covered_nfrs]
                improvement_suggestions.append(f"Add requirements for: {', '.join(missing_nfrs)}")
        
        return DomainAssessmentResult(
            domain=Domain.NON_FUNCTIONAL_REQUIREMENTS,
            score=score,
            findings=findings,
            improvement_suggestions=improvement_suggestions
        )

class APIIntegrationValidator(DomainValidator):
    """Validator for API Integration domain."""

    def validate(self, responses: List[QuestionResponse]) -> DomainAssessmentResult:
        """Validate API Integration responses."""
        findings = []
        improvement_suggestions = []
        score = 1.0
        
        if not responses:
            findings.append("No API integration requirements defined")
            improvement_suggestions.append("Define external API dependencies and integration patterns")
            score = 0.5  # May not be needed for all projects
        else:
            api_aspects = ['endpoints', 'authentication', 'data_formats', 'error_handling']
            covered_aspects = []
            
            for response in responses:
                content = response.response.lower()
                if any(term in content for term in ['endpoint', 'api', 'rest', 'graphql']):
                    covered_aspects.append('endpoints')
                if any(term in content for term in ['auth', 'token', 'key', 'oauth']):
                    covered_aspects.append('authentication')
                if any(term in content for term in ['json', 'xml', 'format', 'schema']):
                    covered_aspects.append('data_formats')
                if any(term in content for term in ['error', 'exception', 'handling', 'retry']):
                    covered_aspects.append('error_handling')
            
            coverage = len(set(covered_aspects)) / len(api_aspects)
            score = coverage
            
            findings.append(f"API integration coverage: {coverage:.1%}")
            if coverage < 0.7:
                missing = [aspect for aspect in api_aspects if aspect not in covered_aspects]
                improvement_suggestions.append(f"Address: {', '.join(missing)}")
        
        return DomainAssessmentResult(
            domain=Domain.API_INTEGRATION,
            score=score,
            findings=findings,
            improvement_suggestions=improvement_suggestions
        )

class DataModelValidator(DomainValidator):
    """Validator for Data Model domain."""

    def validate(self, responses: List[QuestionResponse]) -> DomainAssessmentResult:
        """Validate Data Model responses."""
        findings = []
        improvement_suggestions = []
        score = 1.0
        
        if not responses:
            findings.append("No data model requirements defined")
            improvement_suggestions.append("Define data entities, relationships, and storage requirements")
            score = 0.2
        else:
            data_aspects = ['entities', 'relationships', 'storage', 'validation']
            covered_aspects = []
            
            for response in responses:
                content = response.response.lower()
                if any(term in content for term in ['entity', 'model', 'object', 'table']):
                    covered_aspects.append('entities')
                if any(term in content for term in ['relationship', 'foreign key', 'association', 'link']):
                    covered_aspects.append('relationships')
                if any(term in content for term in ['database', 'storage', 'persistence', 'repository']):
                    covered_aspects.append('storage')
                if any(term in content for term in ['validation', 'constraint', 'rule', 'check']):
                    covered_aspects.append('validation')
            
            coverage = len(set(covered_aspects)) / len(data_aspects)
            score = coverage
            
            findings.append(f"Data model coverage: {coverage:.1%}")
            if coverage < 0.8:
                missing = [aspect for aspect in data_aspects if aspect not in covered_aspects]
                improvement_suggestions.append(f"Define: {', '.join(missing)}")
        
        return DomainAssessmentResult(
            domain=Domain.DATA_MODEL,
            score=score,
            findings=findings,
            improvement_suggestions=improvement_suggestions
        )

class SecurityValidator(DomainValidator):
    """Validator for Security domain."""

    def validate(self, responses: List[QuestionResponse]) -> DomainAssessmentResult:
        """Validate Security responses."""
        findings = []
        improvement_suggestions = []
        score = 1.0
        
        if not responses:
            findings.append("No security requirements defined")
            improvement_suggestions.append("Define authentication, authorization, and data protection requirements")
            score = 0.1
        else:
            security_aspects = ['authentication', 'authorization', 'encryption', 'privacy', 'compliance']
            covered_aspects = []
            
            for response in responses:
                content = response.response.lower()
                if any(term in content for term in ['authentication', 'login', 'signin', 'identity']):
                    covered_aspects.append('authentication')
                if any(term in content for term in ['authorization', 'permission', 'role', 'access']):
                    covered_aspects.append('authorization')
                if any(term in content for term in ['encryption', 'crypto', 'secure', 'hash']):
                    covered_aspects.append('encryption')
                if any(term in content for term in ['privacy', 'gdpr', 'pii', 'personal']):
                    covered_aspects.append('privacy')
                if any(term in content for term in ['compliance', 'regulation', 'standard', 'audit']):
                    covered_aspects.append('compliance')
            
            coverage = len(set(covered_aspects)) / len(security_aspects)
            score = coverage
            
            findings.append(f"Security coverage: {coverage:.1%}")
            if coverage < 0.8:
                missing = [aspect for aspect in security_aspects if aspect not in covered_aspects]
                improvement_suggestions.append(f"Address security aspects: {', '.join(missing)}")
        
        return DomainAssessmentResult(
            domain=Domain.SECURITY,
            score=score,
            findings=findings,
            improvement_suggestions=improvement_suggestions
        )

class DomainAssessmentEngine:
    """Engine to assess artifacts across all domains."""

    def __init__(self):
        self.validators = {
            Domain.FUNCTIONAL_REQUIREMENTS: FunctionalRequirementsValidator(),
            Domain.NON_FUNCTIONAL_REQUIREMENTS: NonFunctionalRequirementsValidator(),
            Domain.API_INTEGRATION: APIIntegrationValidator(),
            Domain.DATA_MODEL: DataModelValidator(),
            Domain.SECURITY: SecurityValidator()
            # Add other domain validators here
        }

    def assess(self, state: PRDGenerationState) -> Dict[Domain, DomainAssessmentResult]:
        """Assess and report on domain coverage and quality."""
        print("📊 Assessing artifact across all domains...")

        assessment_results = {}
        for domain, validator in self.validators.items():
            domain_mapping = state.domain_mappings.get(domain)
            domain_responses = domain_mapping.questions if domain_mapping else []
            assessment_result = validator.validate(domain_responses)
            assessment_results[domain] = assessment_result

        return assessment_results
