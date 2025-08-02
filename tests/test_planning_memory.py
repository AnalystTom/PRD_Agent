import unittest
import asyncio
from prd_agent.planning_memory import PlanningMemoryModule
from prd_agent.data_models import PRDGenerationState

class TestPlanningMemoryModule(unittest.TestCase):
    def setUp(self):
        # Using an in-memory SQLite database for testing
        self.module = PlanningMemoryModule(db_path=':memory:')

    def test_start_and_load_session(self):
        project_title = "Test Project"
        session_id = self.module.start_new_session(project_title)

        # Loaded session should match what was inserted
        state = self.module.load_session(session_id)
        self.assertEqual(state.project_title, project_title)

    def test_store_and_get_responses(self):
        session_id = self.module.start_new_session("Test Session")
        self.module.store_response(session_id, 1, "functional_requirements", "What is the main goal?", "Test response", 0.95)

        responses = self.module.get_session_responses(session_id)
        self.assertEqual(len(responses), 1)
        response_info = responses[0]
        self.assertEqual(response_info['question_id'], 1)
        self.assertEqual(response_info['domain'], "functional_requirements")
        self.assertEqual(response_info['response'], "Test response")
        self.assertEqual(response_info['confidence_score'], 0.95)

    def test_question_planning(self):
        # Placeholder for question planning logic
        state = PRDGenerationState(project_title="Test")
        questions = asyncio.run(self.module.plan_questions(state))
        self.assertEqual(questions, [])  # Empty until implemented

    def test_research_planning(self):
        # Placeholder for research planning logic
        state = PRDGenerationState(project_title="Test")
        research_steps = asyncio.run(self.module.plan_research(state))
        self.assertEqual(research_steps, [])  # Empty until implemented

if __name__ == '__main__':
    unittest.main()
