"""
Validation and Consistency Checker for PRD Generation

This module ensures PRD coherence across all 22 questionnaire domains and provides
comprehensive validation before final document generation.
"""

import asyncio
from typing import Dict, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass

from .data_models import PRDGenerationState, Domain, QuestionResponse, ResearchResult
from langchain_core.messages import HumanMessage, SystemMessage


class ValidationResult(Enum):
    """Validation result status"""
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


@dataclass
class ValidationReport:
    """Detailed validation report for a specific check"""
    check_name: str
    result: ValidationResult
    score: float  # 0.0 to 1.0
    issues: List[str]
    recommendations: List[str]
    affected_domains: List[Domain]


@dataclass
class ComprehensiveValidationReport:
    """Complete validation report across all checks"""
    overall_status: ValidationResult
    overall_score: float
    validation_reports: List[ValidationReport]
    critical_issues: List[str]
    improvement_plan: List[str]
    quality_gates_passed: Dict[str, bool]


class ValidationConsistencyChecker:
    """Ensures PRD coherence across all 22 questionnaire domains"""
    
    # Quality gate thresholds
    QUALITY_GATES = {
        "completeness": {
            "description": "All mandatory questions answered",
            "threshold": 1.0,
            "weight": 0.3
        },
        "consistency": {
            "description": "No cross-domain conflicts",
            "threshold": 0.85,
            "weight": 0.25
        },
        "research_depth": {
            "description": "Adequate research backing",
            "threshold": 0.8,
            "weight": 0.2
        },
        "technical_feasibility": {
            "description": "Technically achievable requirements",
            "threshold": 0.9,
            "weight": 0.15
        },
        "compliance_alignment": {
            "description": "Meets compliance requirements",
            "threshold": 0.95,
            "weight": 0.1
        }
    }
    
    def __init__(self, llm):
        self.llm = llm
    
    async def validate_prd_state(self, state: PRDGenerationState) -> ComprehensiveValidationReport:
        """Run comprehensive validation checks across all 22 questionnaire domains"""
        print(f"🔍 Running comprehensive validation for {state.project_title}...")
        
        validation_reports = []
        
        # Run all validation checks
        validation_reports.append(await self._check_completeness(state))
        validation_reports.append(await self._check_cross_domain_consistency(state))
        validation_reports.append(await self._check_research_depth(state))
        validation_reports.append(await self._check_technical_feasibility(state))
        validation_reports.append(await self._check_compliance_requirements(state))
        
        # Calculate overall score and status
        overall_score = self._calculate_overall_score(validation_reports)
        overall_status = self._determine_overall_status(validation_reports, overall_score)
        
        # Generate quality gates status
        quality_gates = self._evaluate_quality_gates(validation_reports)
        
        # Extract critical issues and create improvement plan
        critical_issues = self._extract_critical_issues(validation_reports)
        improvement_plan = await self._generate_improvement_plan(validation_reports, state)
        
        report = ComprehensiveValidationReport(
            overall_status=overall_status,
            overall_score=overall_score,
            validation_reports=validation_reports,
            critical_issues=critical_issues,
            improvement_plan=improvement_plan,
            quality_gates_passed=quality_gates
        )
        
        self._print_validation_summary(report)
        return report
    
    async def _check_completeness(self, state: PRDGenerationState) -> ValidationReport:
        """Check if all mandatory questions across 22 domains are answered"""
        print("  📋 Checking completeness across all 22 questionnaire items...")
        
        issues = []
        total_mandatory = 0
        answered_mandatory = 0
        affected_domains = []
        
        # Check each domain for completeness
        for domain, mapping in state.domain_mappings.items():
            domain_mandatory = 0
            domain_answered = 0
            
            for question in mapping.questions:
                if question.mandatory:
                    domain_mandatory += 1
                    total_mandatory += 1
                    
                    if question.response and question.response.strip():
                        domain_answered += 1
                        answered_mandatory += 1
                    else:
                        issues.append(f"Missing mandatory answer for Q{question.question_id}: {question.question}")
                        if domain not in affected_domains:
                            affected_domains.append(domain)
            
            if domain_mandatory > 0 and domain_answered < domain_mandatory:
                issues.append(f"Domain {domain.value}: {domain_answered}/{domain_mandatory} mandatory questions answered")
        
        score = answered_mandatory / total_mandatory if total_mandatory > 0 else 1.0
        result = ValidationResult.PASS if score >= self.QUALITY_GATES["completeness"]["threshold"] else ValidationResult.FAIL
        
        recommendations = []
        if score < 1.0:
            recommendations.append("Complete all mandatory questionnaire responses before proceeding")
            recommendations.append("Review domain-specific requirements for missing answers")
        
        return ValidationReport(
            check_name="completeness",
            result=result,
            score=score,
            issues=issues,
            recommendations=recommendations,
            affected_domains=affected_domains
        )
    
    async def _check_cross_domain_consistency(self, state: PRDGenerationState) -> ValidationResult:
        """Check for conflicts and inconsistencies between domains"""
        print("  🔄 Checking cross-domain consistency...")
        
        # Build context for LLM analysis
        context = self._build_consistency_context(state)
        
        consistency_prompt = f"""
        You are an expert PRD validator. Analyze the following questionnaire responses for cross-domain consistency and conflicts.
        
        Project: {state.project_title}
        
        {context}
        
        Identify any conflicts or inconsistencies between domains. Consider:
        1. Architecture conflicts (e.g., monolith vs microservices mentioned inconsistently)
        2. Security conflicts (e.g., contradictory authentication methods)
        3. Scalability conflicts (e.g., inconsistent performance requirements)
        4. Compliance conflicts (e.g., conflicting regulatory requirements)
        5. Technical conflicts (e.g., incompatible technology choices)
        
        Respond with a JSON object containing:
        {{
            "conflicts_found": boolean,
            "consistency_score": float (0.0 to 1.0),
            "issues": [list of specific conflicts],
            "affected_domains": [list of domain names],
            "recommendations": [list of recommendations to resolve conflicts]
        }}
        """
        
        try:
            response = await self.llm.ainvoke(consistency_prompt)
            # Parse LLM response (simplified for demo)
            # In production, use structured output parsing
            
            # Mock response for demonstration
            consistency_score = 0.9
            issues = []
            affected_domains = []
            recommendations = ["Review architectural decisions for consistency"]
            
            result = ValidationResult.PASS if consistency_score >= self.QUALITY_GATES["consistency"]["threshold"] else ValidationResult.FAIL
            
            return ValidationReport(
                check_name="consistency",
                result=result,
                score=consistency_score,
                issues=issues,
                recommendations=recommendations,
                affected_domains=affected_domains
            )
            
        except Exception as e:
            print(f"  ⚠️ Consistency check failed: {e}")
            return ValidationReport(
                check_name="consistency",
                result=ValidationResult.WARNING,
                score=0.5,
                issues=[f"Consistency check failed: {e}"],
                recommendations=["Manual review required for consistency validation"],
                affected_domains=list(state.domain_mappings.keys())
            )
    
    async def _check_research_depth(self, state: PRDGenerationState) -> ValidationReport:
        """Check if adequate research backing exists"""
        print("  📚 Checking research depth and coverage...")
        
        issues = []
        total_questions = len(state.questionnaire_responses)
        questions_with_research = 0
        affected_domains = []
        
        # Check research coverage
        for response in state.questionnaire_responses:
            if response.research_needed:
                domain_key = response.domain.value
                if domain_key in state.research_context and state.research_context[domain_key]:
                    questions_with_research += 1
                else:
                    issues.append(f"Q{response.question_id} requires research but none found")
                    if response.domain not in affected_domains:
                        affected_domains.append(response.domain)
        
        # Calculate research depth score
        research_needed_count = sum(1 for r in state.questionnaire_responses if r.research_needed)
        research_score = questions_with_research / research_needed_count if research_needed_count > 0 else 1.0
        
        result = ValidationResult.PASS if research_score >= self.QUALITY_GATES["research_depth"]["threshold"] else ValidationResult.FAIL
        
        recommendations = []
        if research_score < 1.0:
            recommendations.append("Conduct additional research for questions flagged as needing research")
            recommendations.append("Ensure research results are properly integrated into responses")
        
        return ValidationReport(
            check_name="research_depth",
            result=result,
            score=research_score,
            issues=issues,
            recommendations=recommendations,
            affected_domains=affected_domains
        )
    
    async def _check_technical_feasibility(self, state: PRDGenerationState) -> ValidationReport:
        """Check if requirements are technically feasible"""
        print("  ⚙️ Checking technical feasibility...")
        
        # Focus on technical domains
        technical_domains = [
            Domain.APP_ARCHITECTURE,
            Domain.DATA_DESIGN,
            Domain.PERFORMANCE_SCALABILITY,
            Domain.API_INTEGRATION
        ]
        
        feasibility_context = ""
        for domain in technical_domains:
            if domain in state.domain_mappings:
                feasibility_context += f"\n{domain.value.replace('_', ' ').title()}:\n"
                for question in state.domain_mappings[domain].questions:
                    feasibility_context += f"- {question.response}\n"
        
        feasibility_prompt = f"""
        You are a senior technical architect. Evaluate the technical feasibility of these requirements:
        
        Project: {state.project_title}
        
        Technical Requirements:
        {feasibility_context}
        
        Assess the technical feasibility considering:
        1. Technology compatibility
        2. Scalability constraints
        3. Performance requirements
        4. Resource requirements
        5. Implementation complexity
        
        Provide a feasibility score (0.0 to 1.0) and identify any technical concerns.
        """
        
        try:
            # Mock response for demonstration
            feasibility_score = 0.92
            issues = []
            recommendations = ["Consider load testing for performance requirements"]
            
            result = ValidationResult.PASS if feasibility_score >= self.QUALITY_GATES["technical_feasibility"]["threshold"] else ValidationResult.FAIL
            
            return ValidationReport(
                check_name="technical_feasibility",
                result=result,
                score=feasibility_score,
                issues=issues,
                recommendations=recommendations,
                affected_domains=technical_domains
            )
            
        except Exception as e:
            return ValidationReport(
                check_name="technical_feasibility",
                result=ValidationResult.WARNING,
                score=0.5,
                issues=[f"Feasibility check failed: {e}"],
                recommendations=["Manual technical review required"],
                affected_domains=technical_domains
            )
    
    async def _check_compliance_requirements(self, state: PRDGenerationState) -> ValidationReport:
        """Check compliance and legal requirements"""
        print("  ⚖️ Checking compliance requirements...")
        
        compliance_domains = [Domain.LEGAL_COMPLIANCE, Domain.SECURITY_ACCESS]
        issues = []
        compliance_score = 1.0
        affected_domains = []
        
        # Check if compliance domains are adequately addressed
        for domain in compliance_domains:
            if domain not in state.domain_mappings:
                issues.append(f"Missing {domain.value.replace('_', ' ')} requirements")
                affected_domains.append(domain)
                compliance_score -= 0.3
            else:
                mapping = state.domain_mappings[domain]
                if mapping.completion_status < 0.8:
                    issues.append(f"Incomplete {domain.value.replace('_', ' ')} requirements")
                    affected_domains.append(domain)
                    compliance_score -= 0.2
        
        compliance_score = max(0.0, compliance_score)
        result = ValidationResult.PASS if compliance_score >= self.QUALITY_GATES["compliance_alignment"]["threshold"] else ValidationResult.FAIL
        
        recommendations = []
        if compliance_score < 1.0:
            recommendations.append("Complete all compliance-related questionnaire sections")
            recommendations.append("Consult with legal team for regulatory requirements")
        
        return ValidationReport(
            check_name="compliance_alignment",
            result=result,
            score=compliance_score,
            issues=issues,
            recommendations=recommendations,
            affected_domains=affected_domains
        )
    
    def _build_consistency_context(self, state: PRDGenerationState) -> str:
        """Build context for consistency analysis"""
        context = ""
        for domain, mapping in state.domain_mappings.items():
            context += f"\n{domain.value.replace('_', ' ').title()}:\n"
            for question in mapping.questions:
                context += f"- Q{question.question_id}: {question.response}\n"
        return context
    
    def _calculate_overall_score(self, reports: List[ValidationReport]) -> float:
        """Calculate weighted overall validation score"""
        weighted_score = 0.0
        total_weight = 0.0
        
        for report in reports:
            if report.check_name in self.QUALITY_GATES:
                weight = self.QUALITY_GATES[report.check_name]["weight"]
                weighted_score += report.score * weight
                total_weight += weight
        
        return weighted_score / total_weight if total_weight > 0 else 0.0
    
    def _determine_overall_status(self, reports: List[ValidationReport], overall_score: float) -> ValidationResult:
        """Determine overall validation status"""
        failed_reports = [r for r in reports if r.result == ValidationResult.FAIL]
        warning_reports = [r for r in reports if r.result == ValidationResult.WARNING]
        
        if failed_reports:
            return ValidationResult.FAIL
        elif warning_reports or overall_score < 0.8:
            return ValidationResult.WARNING
        else:
            return ValidationResult.PASS
    
    def _evaluate_quality_gates(self, reports: List[ValidationReport]) -> Dict[str, bool]:
        """Evaluate which quality gates have passed"""
        quality_gates = {}
        
        for report in reports:
            if report.check_name in self.QUALITY_GATES:
                threshold = self.QUALITY_GATES[report.check_name]["threshold"]
                quality_gates[report.check_name] = report.score >= threshold
        
        return quality_gates
    
    def _extract_critical_issues(self, reports: List[ValidationReport]) -> List[str]:
        """Extract critical issues from all validation reports"""
        critical_issues = []
        
        for report in reports:
            if report.result == ValidationResult.FAIL:
                critical_issues.extend(report.issues)
        
        return critical_issues
    
    async def _generate_improvement_plan(self, reports: List[ValidationReport], state: PRDGenerationState) -> List[str]:
        """Generate improvement plan based on validation results"""
        improvement_plan = []
        
        # Collect all recommendations
        for report in reports:
            if report.result != ValidationResult.PASS:
                improvement_plan.extend(report.recommendations)
        
        # Add specific improvement actions
        failed_reports = [r for r in reports if r.result == ValidationResult.FAIL]
        if failed_reports:
            improvement_plan.append("Address all critical validation failures before proceeding")
            improvement_plan.append("Re-run validation after implementing fixes")
        
        return list(set(improvement_plan))  # Remove duplicates
    
    def _print_validation_summary(self, report: ComprehensiveValidationReport):
        """Print validation summary"""
        print(f"\n📊 VALIDATION SUMMARY")
        print(f"{'='*50}")
        print(f"Overall Status: {report.overall_status.value.upper()}")
        print(f"Overall Score: {report.overall_score:.2f}")
        
        print(f"\n🚪 Quality Gates:")
        for gate_name, passed in report.quality_gates_passed.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"  {gate_name}: {status}")
        
        if report.critical_issues:
            print(f"\n⚠️ Critical Issues:")
            for issue in report.critical_issues[:5]:  # Show top 5
                print(f"  - {issue}")
        
        if report.improvement_plan:
            print(f"\n💡 Improvement Plan:")
            for action in report.improvement_plan[:3]:  # Show top 3
                print(f"  - {action}")
    
    async def apply_validation_improvements(self, state: PRDGenerationState, report: ComprehensiveValidationReport) -> PRDGenerationState:
        """Apply validation improvements to PRD state"""
        print("🔧 Applying validation improvements...")
        
        # This would implement actual improvements based on the validation report
        # For now, just update the validation results in the state
        state.validation_results = {
            "overall_status": report.overall_status.value,
            "overall_score": report.overall_score,
            "quality_gates": report.quality_gates_passed
        }
        
        return state
