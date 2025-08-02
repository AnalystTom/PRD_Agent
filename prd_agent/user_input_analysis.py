from typing import Dict, List
from dataclasses import dataclass
from .data_models import PRDGenerationState, Domain

@dataclass
class UserInputAnalysisResult:
    """Stores the result of user input analysis."""
    project_title: str
    stack_info: Dict[str, str]
    requirements: Dict[Domain, List[str]]
    assumptions_validated: bool
    completeness_score: float

class UserInputParser:
    """Parses and analyzes user input to extract key information."""

    def parse(self, input_text: str) -> Dict[str, str]:
        """Extract relevant information from input text."""
        # Placeholder implementation - extract stack and requirements keywords
        parsed_data = {
            "stack": "Sample stack information extracted",
            "requirements": "Sample requirements extracted"
        }
        return parsed_data

class QuestionSequencer:
    """Sequences questions based on the provided context."""

    def sequence_questions(self, context: Dict[str, str]) -> List[int]:
        """Determine the order of questions based on extracted context."""
        # Placeholder implementation - fixed question order
        sequence = list(range(1, 23))
        return sequence

class UserInputAnalysisEngine:
    """Engine for analyzing user input and planning the questionnaire session."""

    def __init__(self):
        self.parser = UserInputParser()
        self.sequencer = QuestionSequencer()

    def analyze(self, input_text: str) -> UserInputAnalysisResult:
        """Analyze user input and generate a plan for requirement elicitation."""
        print("🔍 Analyzing user input...")
        
        parsed_data = self.parser.parse(input_text)
        question_sequence = self.sequencer.sequence_questions(parsed_data)

        # Placeholder assumptions and completeness
        assumptions_validated = True
        completeness_score = 0.8
        
        # Mock requirements dictionary
        requirements = {
            Domain.FUNCTIONAL_REQUIREMENTS: ["Example functional requirement"],
        }

        return UserInputAnalysisResult(
            project_title="Extracted Project Title",
            stack_info={"technology": parsed_data["stack"]},
            requirements=requirements,
            assumptions_validated=assumptions_validated,
            completeness_score=completeness_score
        )
