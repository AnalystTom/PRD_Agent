"""
Planning and Memory Module for PRD Agent

Handles state management, question sequencing, and session planning
Functionality:
- Persistent storage of user interactions (SQLite)
- Questionnaire session management
- Intelligent research planning
- Adaptive questionnaire flow

"""

from typing import List, Dict, Optional
import sqlite3
import asyncio
import os
import uuid
import json
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Any
from .data_models import PRDGenerationState, QuestionResponse, DomainMapping, Domain
from .questionnaire import QUESTIONNAIRE_TEMPLATE

class SessionPlan:
    """Represents a planned questionnaire session"""
    def __init__(self, question_sequence: List[int], research_plan: List[str], validation_checkpoints: List[int]):
        self.question_sequence = question_sequence
        self.research_plan = research_plan
        self.validation_checkpoints = validation_checkpoints

class QuestionPlanner:
    """Plans intelligent question sequencing"""
    
    def sequence_questions(self, domain_priorities: Dict[Domain, float], existing_context: Dict) -> List[int]:
        """Generate optimal question sequence based on domain priorities"""
        # Start with high-priority domains first
        sorted_domains = sorted(domain_priorities.items(), key=lambda x: x[1], reverse=True)
        question_sequence = []
        
        for domain, priority in sorted_domains:
            if domain in QUESTIONNAIRE_TEMPLATE:
                domain_questions = QUESTIONNAIRE_TEMPLATE[domain]
                for question in domain_questions:
                    question_sequence.append(question["id"])
        
        return question_sequence

class ResearchPlanner:
    """Plans research activities during questionnaire"""
    
    async def identify_research_needs(self, project_context: str, question_sequence: List[int]) -> List[str]:
        """Identify when research should be triggered"""
        research_plan = []
        
        # Add research triggers based on question types
        for q_id in question_sequence:
            if q_id in [1, 5, 8, 12]:  # Key questions that benefit from research
                research_plan.append(f"Research needed after question {q_id}")
        
        return research_plan

class PlanningMemoryModule:
    """Main planning and memory management class"""
    
    def __init__(self, db_path: str = "prd_memory.db"):
        self.db_path = db_path
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.question_planner = QuestionPlanner()
        self.research_planner = ResearchPlanner()
        self._create_tables()

    def _create_tables(self):
        """Create database tables for persistent storage"""
        with self.connection:
            # Sessions table
            self.connection.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                project_title TEXT NOT NULL,
                project_description TEXT,
                status TEXT DEFAULT 'active' CHECK(status IN ('active', 'completed', 'paused')),
                completion_percentage REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            
            # Question responses table
            self.connection.execute("""
            CREATE TABLE IF NOT EXISTS responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question_id INTEGER NOT NULL,
                domain TEXT NOT NULL,
                question_text TEXT NOT NULL,
                response TEXT NOT NULL,
                confidence_score REAL DEFAULT 1.0,
                research_needed BOOLEAN DEFAULT FALSE,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
            """)
            
            # Research cache table
            self.connection.execute("""
            CREATE TABLE IF NOT EXISTS research_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_hash TEXT UNIQUE NOT NULL,
                source TEXT CHECK(source IN ('context7', 'firecrawl')),
                query TEXT NOT NULL,
                results TEXT NOT NULL,
                relevance_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP
            )
            """)
            
            # Validation history table
            self.connection.execute("""
            CREATE TABLE IF NOT EXISTS validation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                validation_type TEXT NOT NULL,
                score REAL NOT NULL,
                issues TEXT,
                improvement_plan TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
            """)

    def store_response(self, session_id: str, question_id: int, domain: str, question_text: str, response: str, confidence: float):
        """Store a question response with all required fields"""
        with self.connection:
            self.connection.execute("""
            INSERT INTO responses (session_id, question_id, domain, question_text, response, confidence_score) 
            VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, question_id, domain, question_text, response, confidence))

    def get_session_responses(self, session_id: str) -> List[Dict]:
        """Get all responses for a session"""
        cursor = self.connection.cursor()
        cursor.execute("""
        SELECT question_id, domain, question_text, response, confidence_score 
        FROM responses WHERE session_id = ? ORDER BY question_id
        """, (session_id,))
        return [{
            'question_id': row[0],
            'domain': row[1], 
            'question_text': row[2],
            'response': row[3],
            'confidence_score': row[4]
        } for row in cursor.fetchall()]

    def start_new_session(self, project_title: str) -> str:
        session_id = "session_" + str(int.from_bytes(os.urandom(8), 'big')) # Random ID
        with self.connection:
            self.connection.execute("""
            INSERT INTO sessions (id, project_title) VALUES (?, ?)
            """, (session_id, project_title))
        return session_id

    def load_session(self, session_id: str) -> PRDGenerationState:
        """Load a session from the database"""
        # Get session details
        cursor = self.connection.cursor()
        cursor.execute("SELECT project_title FROM sessions WHERE id = ?", (session_id,))
        session_data = cursor.fetchone()
        
        if not session_data:
            raise ValueError(f"Session {session_id} not found")
            
        project_title = session_data[0]
        
        # Get responses
        responses = self.get_session_responses(session_id)
        
        # Convert to QuestionResponse objects
        questionnaire_responses = []
        for resp in responses:
            questionnaire_responses.append(QuestionResponse(
                question_id=resp['question_id'],
                domain=Domain(resp['domain']),
                question=resp['question_text'],
                response=resp['response'],
                mandatory=True,
                research_needed=False
            ))
        
        return PRDGenerationState(
            project_title=project_title,
            questionnaire_responses=questionnaire_responses,
            domain_mappings={},
            research_context={},
            validation_results={},
            generated_artifacts={},
            quality_gates={}
        )

    def calculate_domain_priorities(self, project_description: str, existing_responses: List[QuestionResponse]) -> Dict[Domain, float]:
        """Calculate domain priorities based on project context and existing responses"""
        priorities = {domain: 0.5 for domain in Domain}  # Base priority
        
        # Analyze project description for keywords
        description_lower = project_description.lower()
        
        # Increase priorities based on keywords
        keyword_mappings = {
            Domain.CORE: ['core', 'main', 'primary', 'essential', 'basic'],
            Domain.UI_UX: ['ui', 'ux', 'interface', 'design', 'user', 'frontend'],
            Domain.API_INTEGRATION: ['api', 'integration', 'service', 'endpoint', 'rest'],
            Domain.DATA_SECURITY: ['security', 'auth', 'permission', 'encrypt', 'safe'],
            Domain.PERFORMANCE: ['performance', 'speed', 'scale', 'fast', 'optimize'],
            Domain.DEPLOYMENT: ['deploy', 'production', 'hosting', 'server', 'cloud'],
            Domain.TESTING: ['test', 'quality', 'validation', 'verify'],
            Domain.ANALYTICS: ['analytics', 'metrics', 'tracking', 'insights'],
            Domain.COMPLIANCE: ['compliance', 'regulation', 'legal', 'privacy'],
            Domain.INTEGRATION: ['integrate', 'connect', 'sync', 'import'],
            Domain.MAINTENANCE: ['maintain', 'support', 'update', 'monitor']
        }
        
        for domain, keywords in keyword_mappings.items():
            for keyword in keywords:
                if keyword in description_lower:
                    priorities[domain] += 0.2
        
        # Adjust based on existing responses - lower priority for completed domains
        domain_response_count = {}
        for response in existing_responses:
            domain_response_count[response.domain] = domain_response_count.get(response.domain, 0) + 1
        
        for domain, count in domain_response_count.items():
            if count >= 3:  # If domain has many responses, lower priority
                priorities[domain] *= 0.7
        
        return priorities

    def get_next_questions(self, session_id: str, count: int = 5) -> List[Dict[str, Any]]:
        """Get the next questions to ask based on current session state"""
        # Get session and responses
        cursor = self.connection.cursor()
        cursor.execute("SELECT project_title, project_description FROM sessions WHERE id = ?", (session_id,))
        session_data = cursor.fetchone()
        
        if not session_data:
            return []
        
        project_title, project_description = session_data
        existing_responses = self.get_session_responses(session_id)
        
        # Calculate domain priorities
        domain_priorities = self.calculate_domain_priorities(
            project_description or project_title, 
            [QuestionResponse(
                question_id=r['question_id'],
                domain=Domain(r['domain']),
                question=r['question_text'],
                response=r['response'],
                mandatory=True,
                research_needed=False
            ) for r in existing_responses]
        )
        
        # Get answered question IDs
        answered_ids = {r['question_id'] for r in existing_responses}
        
        # Find next questions to ask
        next_questions = []
        for domain in sorted(domain_priorities.keys(), key=lambda d: domain_priorities[d], reverse=True):
            if domain in QUESTIONNAIRE_TEMPLATE:
                for question_data in QUESTIONNAIRE_TEMPLATE[domain]:
                    if question_data['id'] not in answered_ids and len(next_questions) < count:
                        next_questions.append({
                            'id': question_data['id'],
                            'domain': domain.value,
                            'question': question_data['question'],
                            'mandatory': question_data.get('mandatory', True),
                            'priority': domain_priorities[domain]
                        })
        
        return next_questions

    def update_session_progress(self, session_id: str):
        """Update session completion percentage"""
        # Get total questions and answered questions
        total_questions = sum(len(questions) for questions in QUESTIONNAIRE_TEMPLATE.values())
        answered_count = len(self.get_session_responses(session_id))
        
        completion_percentage = min(1.0, answered_count / total_questions) if total_questions > 0 else 0.0
        
        with self.connection:
            self.connection.execute("""
            UPDATE sessions SET 
                completion_percentage = ?, 
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """, (completion_percentage, session_id))

    def cache_research_result(self, query: str, source: str, results: str, relevance_score: float = 1.0, ttl_hours: int = 24):
        """Cache research results for future use"""
        import hashlib
        query_hash = hashlib.md5(query.encode()).hexdigest()
        expires_at = datetime.now() + timedelta(hours=ttl_hours)
        
        with self.connection:
            self.connection.execute("""
            INSERT OR REPLACE INTO research_cache 
            (query_hash, source, query, results, relevance_score, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (query_hash, source, query, results, relevance_score, expires_at))

    def get_cached_research(self, query: str) -> Optional[Dict[str, Any]]:
        """Get cached research results if available and not expired"""
        import hashlib
        query_hash = hashlib.md5(query.encode()).hexdigest()
        
        cursor = self.connection.cursor()
        cursor.execute("""
        SELECT source, results, relevance_score, created_at 
        FROM research_cache 
        WHERE query_hash = ? AND expires_at > CURRENT_TIMESTAMP
        """, (query_hash,))
        
        result = cursor.fetchone()
        if result:
            return {
                'source': result[0],
                'results': result[1],
                'relevance_score': result[2],
                'created_at': result[3]
            }
        return None

    def store_validation_result(self, session_id: str, validation_type: str, score: float, issues: List[str], improvement_plan: Dict[str, Any]):
        """Store validation results for tracking improvement over time"""
        with self.connection:
            self.connection.execute("""
            INSERT INTO validation_history 
            (session_id, validation_type, score, issues, improvement_plan)
            VALUES (?, ?, ?, ?, ?)
            """, (session_id, validation_type, score, json.dumps(issues), json.dumps(improvement_plan)))

    def get_validation_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get validation history for a session"""
        cursor = self.connection.cursor()
        cursor.execute("""
        SELECT validation_type, score, issues, improvement_plan, timestamp
        FROM validation_history 
        WHERE session_id = ? 
        ORDER BY timestamp DESC
        """, (session_id,))
        
        return [{
            'validation_type': row[0],
            'score': row[1],
            'issues': json.loads(row[2]) if row[2] else [],
            'improvement_plan': json.loads(row[3]) if row[3] else {},
            'timestamp': row[4]
        } for row in cursor.fetchall()]

    async def plan_questions(self, state: PRDGenerationState) -> SessionPlan:
        """Plan intelligent question sequence for a session"""
        # Calculate domain priorities
        domain_priorities = self.calculate_domain_priorities(
            state.project_title, 
            state.questionnaire_responses
        )
        
        # Generate question sequence
        question_sequence = self.question_planner.sequence_questions(domain_priorities, {})
        
        # Plan research activities
        research_plan = await self.research_planner.identify_research_needs(
            state.project_title, 
            question_sequence
        )
        
        # Set validation checkpoints (every 5 questions)
        validation_checkpoints = [i for i in range(5, len(question_sequence) + 1, 5)]
        
        return SessionPlan(question_sequence, research_plan, validation_checkpoints)

    async def plan_research(self, state: PRDGenerationState) -> List[Dict[str, Any]]:
        """Plan comprehensive research activities based on current state"""
        research_tasks = []
        
        # Analyze responses to identify research needs
        for response in state.questionnaire_responses:
            if response.research_needed or response.domain in [Domain.API_INTEGRATION, Domain.PERFORMANCE, Domain.DATA_SECURITY]:
                # Check cache first
                cached = self.get_cached_research(response.response)
                if not cached:
                    research_tasks.append({
                        'type': 'domain_research',
                        'domain': response.domain.value,
                        'query': f"Best practices for {response.domain.value.replace('_', ' ')} in {state.project_title}",
                        'priority': 'high' if response.mandatory else 'medium',
                        'source_preference': 'context7' if response.domain in [Domain.API_INTEGRATION, Domain.DATA_SECURITY] else 'firecrawl'
                    })
        
        # Add market research if UI/UX or Core functionality domains are present
        ui_ux_responses = [r for r in state.questionnaire_responses if r.domain == Domain.UI_UX]
        if ui_ux_responses:
            research_tasks.append({
                'type': 'market_research',
                'domain': 'market_analysis',
                'query': f"Market trends and user expectations for {state.project_title} type applications",
                'priority': 'medium',
                'source_preference': 'firecrawl'
            })
        
        return research_tasks

    def create_adaptive_workflow(self, session_id: str) -> Dict[str, Any]:
        """Create an adaptive workflow plan for the session"""
        session_responses = self.get_session_responses(session_id)
        next_questions = self.get_next_questions(session_id, 3)
        
        # Determine workflow phase
        completion = len(session_responses) / sum(len(qs) for qs in QUESTIONNAIRE_TEMPLATE.values())
        
        if completion < 0.3:
            phase = 'discovery'
            focus = 'Core requirements and basic functionality'
        elif completion < 0.7:
            phase = 'elaboration'
            focus = 'Technical details and integration requirements'
        else:
            phase = 'refinement'
            focus = 'Quality attributes and deployment considerations'
        
        return {
            'session_id': session_id,
            'current_phase': phase,
            'focus_area': focus,
            'completion_percentage': completion,
            'next_questions': next_questions,
            'research_needed': len([q for q in next_questions if q.get('priority', 0) > 0.7]) > 0,
            'validation_checkpoint': completion >= 0.5 and len(session_responses) % 5 == 0
        }

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get comprehensive session summary"""
        cursor = self.connection.cursor()
        
        # Get session info
        cursor.execute("""
        SELECT project_title, project_description, status, completion_percentage, created_at, updated_at
        FROM sessions WHERE id = ?
        """, (session_id,))
        session_info = cursor.fetchone()
        
        if not session_info:
            return {}
        
        # Get response statistics
        responses = self.get_session_responses(session_id)
        domain_stats = {}
        for resp in responses:
            domain = resp['domain']
            if domain not in domain_stats:
                domain_stats[domain] = {'count': 0, 'avg_confidence': 0}
            domain_stats[domain]['count'] += 1
            domain_stats[domain]['avg_confidence'] += resp['confidence_score']
        
        # Calculate averages
        for domain in domain_stats:
            domain_stats[domain]['avg_confidence'] /= domain_stats[domain]['count']
        
        # Get validation history
        validation_history = self.get_validation_history(session_id)
        
        return {
            'session_id': session_id,
            'project_title': session_info[0],
            'project_description': session_info[1],
            'status': session_info[2],
            'completion_percentage': session_info[3],
            'created_at': session_info[4],
            'updated_at': session_info[5],
            'total_responses': len(responses),
            'domain_coverage': domain_stats,
            'validation_history': validation_history,
            'adaptive_workflow': self.create_adaptive_workflow(session_id)
        }

    def cleanup_expired_cache(self):
        """Clean up expired research cache entries"""
        with self.connection:
            self.connection.execute("""
            DELETE FROM research_cache WHERE expires_at < CURRENT_TIMESTAMP
            """)

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
