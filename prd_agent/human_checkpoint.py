"""
Human-in-the-Loop Checkpoint System for PRD Agent

This module provides checkpoints where the agent pauses to request human input
when encountering situations that require human judgment or clarification.
"""

import asyncio
from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from enum import Enum
import json
import time

class CheckpointType(Enum):
    RESEARCH_CLARIFICATION = "research_clarification"
    AMBIGUOUS_REQUIREMENTS = "ambiguous_requirements"
    DOMAIN_VALIDATION_ISSUE = "domain_validation_issue"
    QUALITY_GATE_FAILURE = "quality_gate_failure"
    TECHNICAL_DECISION = "technical_decision"
    COMPLIANCE_CONCERN = "compliance_concern"

@dataclass
class CheckpointRequest:
    """Represents a request for human input at a checkpoint."""
    checkpoint_id: str
    checkpoint_type: CheckpointType
    context: str
    question: str
    options: List[str]
    default_action: Optional[str] = None
    priority: str = "medium"  # low, medium, high, critical
    timeout_seconds: Optional[int] = None

@dataclass
class CheckpointResponse:
    """Represents human response to a checkpoint request."""
    checkpoint_id: str
    response: str
    additional_context: Optional[str] = None
    skip_similar: bool = False
    timestamp: float = 0.0

class HumanCheckpointManager:
    """
    Manages human-in-the-loop checkpoints for the PRD agent.
    
    This system allows the agent to pause and request human input when:
    - Research results are ambiguous or insufficient
    - Requirements need clarification
    - Domain validation fails
    - Quality gates are not met
    - Technical decisions require human judgment
    """
    
    def __init__(self, enable_interactive_mode: bool = True):
        self.enable_interactive_mode = enable_interactive_mode
        self.checkpoint_history: List[CheckpointResponse] = []
        self.skip_patterns: List[str] = []
        
    async def request_checkpoint(self, request: CheckpointRequest) -> CheckpointResponse:
        """
        Request human input at a checkpoint.
        
        Args:
            request: The checkpoint request details
            
        Returns:
            CheckpointResponse: Human response to the checkpoint
        """
        print(f"\n🔍 CHECKPOINT: {request.checkpoint_type.value}")
        print("=" * 60)
        print(f"Context: {request.context}")
        print(f"Question: {request.question}")
        
        if request.options:
            print("\nOptions:")
            for i, option in enumerate(request.options, 1):
                print(f"  {i}. {option}")
        
        if request.default_action:
            print(f"\nDefault action (if no input): {request.default_action}")
        
        if not self.enable_interactive_mode:
            # Auto-proceed with default action in non-interactive mode
            response_text = request.default_action or "proceed"
            print(f"🤖 Auto-proceeding with: {response_text}")
        else:
            # Interactive mode - wait for human input
            if request.timeout_seconds:
                print(f"\n⏰ Timeout in {request.timeout_seconds} seconds...")
            
            print("\nYour response (or 'skip' to use default, 'auto' to skip similar):")
            try:
                response_text = input(">>> ").strip()
                
                if not response_text and request.default_action:
                    response_text = request.default_action
                    print(f"Using default: {response_text}")
                    
            except KeyboardInterrupt:
                print("\n🚫 Checkpoint interrupted by user")
                response_text = "skip"
        
        # Process special responses
        skip_similar = False
        additional_context = None
        
        if response_text.lower() == "auto":
            skip_similar = True
            response_text = request.default_action or "proceed"
            print(f"🔄 Will auto-handle similar checkpoints with: {response_text}")
            
        elif response_text.lower() == "skip":
            response_text = request.default_action or "proceed"
            
        # Create response
        checkpoint_response = CheckpointResponse(
            checkpoint_id=request.checkpoint_id,
            response=response_text,
            additional_context=additional_context,
            skip_similar=skip_similar,
            timestamp=time.time()
        )
        
        # Store in history
        self.checkpoint_history.append(checkpoint_response)
        
        # Update skip patterns if requested
        if skip_similar:
            self.skip_patterns.append(request.checkpoint_type.value)
            
        print(f"✅ Checkpoint resolved: {response_text}")
        print("=" * 60)
        
        return checkpoint_response
    
    def should_skip_checkpoint(self, checkpoint_type: CheckpointType) -> bool:
        """Check if this type of checkpoint should be automatically skipped."""
        return checkpoint_type.value in self.skip_patterns
    
    async def research_clarification_checkpoint(self, context: str, unclear_query: str, 
                                              research_results: List[Any]) -> CheckpointResponse:
        """
        Checkpoint for research clarification when results are ambiguous.
        """
        request = CheckpointRequest(
            checkpoint_id=f"research_clarification_{int(time.time())}",
            checkpoint_type=CheckpointType.RESEARCH_CLARIFICATION,
            context=f"Research Context: {context}",
            question=f"The query '{unclear_query}' returned ambiguous results. How should we proceed?",
            options=[
                "Refine the query and research again",
                "Use the available results as-is",
                "Skip this research topic",
                "Provide additional search terms"
            ],
            default_action="Use the available results as-is",
            priority="medium"
        )
        
        if self.should_skip_checkpoint(CheckpointType.RESEARCH_CLARIFICATION):
            return CheckpointResponse(
                checkpoint_id=request.checkpoint_id,
                response=request.default_action,
                timestamp=time.time()
            )
            
        return await self.request_checkpoint(request)
    
    async def ambiguous_requirements_checkpoint(self, requirement: str, 
                                             interpretations: List[str]) -> CheckpointResponse:
        """
        Checkpoint for ambiguous requirements that need clarification.
        """
        request = CheckpointRequest(
            checkpoint_id=f"ambiguous_req_{int(time.time())}",
            checkpoint_type=CheckpointType.AMBIGUOUS_REQUIREMENTS,
            context="Requirement Analysis",
            question=f"The requirement '{requirement}' has multiple interpretations:",
            options=interpretations + ["Provide your own interpretation"],
            default_action=interpretations[0] if interpretations else "Use best judgment",
            priority="high"
        )
        
        if self.should_skip_checkpoint(CheckpointType.AMBIGUOUS_REQUIREMENTS):
            return CheckpointResponse(
                checkpoint_id=request.checkpoint_id,
                response=request.default_action,
                timestamp=time.time()
            )
            
        return await self.request_checkpoint(request)
    
    async def domain_validation_checkpoint(self, domain: str, issues: List[str], 
                                         score: float) -> CheckpointResponse:
        """
        Checkpoint for domain validation issues that need human review.
        """
        request = CheckpointRequest(
            checkpoint_id=f"domain_validation_{int(time.time())}",
            checkpoint_type=CheckpointType.DOMAIN_VALIDATION_ISSUE,
            context=f"Domain: {domain} (Score: {score:.2f})",
            question=f"Domain validation issues found: {', '.join(issues)}",
            options=[
                "Continue with current requirements",
                "Pause to gather more requirements",
                "Mark this domain as out-of-scope",
                "Request expert consultation"
            ],
            default_action="Continue with current requirements",
            priority="medium"
        )
        
        if self.should_skip_checkpoint(CheckpointType.DOMAIN_VALIDATION_ISSUE):
            return CheckpointResponse(
                checkpoint_id=request.checkpoint_id,
                response=request.default_action,
                timestamp=time.time()
            )
            
        return await self.request_checkpoint(request)
    
    async def quality_gate_checkpoint(self, gate_name: str, expected_score: float, 
                                    actual_score: float, issues: List[str]) -> CheckpointResponse:
        """
        Checkpoint for quality gate failures that need human decision.
        """
        request = CheckpointRequest(
            checkpoint_id=f"quality_gate_{int(time.time())}",
            checkpoint_type=CheckpointType.QUALITY_GATE_FAILURE,
            context=f"Quality Gate: {gate_name}",
            question=f"Quality gate failed: expected {expected_score:.2f}, got {actual_score:.2f}. Issues: {', '.join(issues)}",
            options=[
                "Continue despite quality issues",
                "Attempt to fix issues automatically",
                "Request manual review and fixes",
                "Lower quality threshold for this project"
            ],
            default_action="Attempt to fix issues automatically",
            priority="high"
        )
        
        if self.should_skip_checkpoint(CheckpointType.QUALITY_GATE_FAILURE):
            return CheckpointResponse(
                checkpoint_id=request.checkpoint_id,
                response=request.default_action,
                timestamp=time.time()
            )
            
        return await self.request_checkpoint(request)
    
    async def technical_decision_checkpoint(self, decision_context: str, 
                                          options: List[str]) -> CheckpointResponse:
        """
        Checkpoint for technical decisions that require human judgment.
        """
        request = CheckpointRequest(
            checkpoint_id=f"tech_decision_{int(time.time())}",
            checkpoint_type=CheckpointType.TECHNICAL_DECISION,
            context="Technical Decision Required",
            question=decision_context,
            options=options,
            default_action=options[0] if options else "Proceed with best practices",
            priority="medium"
        )
        
        if self.should_skip_checkpoint(CheckpointType.TECHNICAL_DECISION):
            return CheckpointResponse(
                checkpoint_id=request.checkpoint_id,
                response=request.default_action,
                timestamp=time.time()
            )
            
        return await self.request_checkpoint(request)
    
    def get_checkpoint_summary(self) -> Dict[str, Any]:
        """Get a summary of all checkpoint interactions."""
        summary = {
            "total_checkpoints": len(self.checkpoint_history),
            "checkpoint_types": {},
            "skip_patterns": self.skip_patterns,
            "recent_checkpoints": []
        }
        
        for checkpoint in self.checkpoint_history:
            # Count by type
            checkpoint_type = checkpoint.checkpoint_id.split('_')[0]
            summary["checkpoint_types"][checkpoint_type] = summary["checkpoint_types"].get(checkpoint_type, 0) + 1
            
            # Recent checkpoints (last 5)
            if len(summary["recent_checkpoints"]) < 5:
                summary["recent_checkpoints"].append({
                    "id": checkpoint.checkpoint_id,
                    "response": checkpoint.response,
                    "timestamp": checkpoint.timestamp
                })
        
        return summary
    
    def save_checkpoint_history(self, filepath: str):
        """Save checkpoint history to file."""
        history_data = {
            "checkpoints": [
                {
                    "checkpoint_id": cp.checkpoint_id,
                    "response": cp.response,
                    "additional_context": cp.additional_context,
                    "skip_similar": cp.skip_similar,
                    "timestamp": cp.timestamp
                }
                for cp in self.checkpoint_history
            ],
            "skip_patterns": self.skip_patterns
        }
        
        with open(filepath, 'w') as f:
            json.dump(history_data, f, indent=2)
    
    def load_checkpoint_history(self, filepath: str):
        """Load checkpoint history from file."""
        try:
            with open(filepath, 'r') as f:
                history_data = json.load(f)
            
            self.checkpoint_history = [
                CheckpointResponse(
                    checkpoint_id=cp["checkpoint_id"],
                    response=cp["response"],
                    additional_context=cp.get("additional_context"),
                    skip_similar=cp.get("skip_similar", False),
                    timestamp=cp.get("timestamp", 0.0)
                )
                for cp in history_data.get("checkpoints", [])
            ]
            
            self.skip_patterns = history_data.get("skip_patterns", [])
            
        except (FileNotFoundError, json.JSONDecodeError):
            print("No checkpoint history found or invalid format, starting fresh")


# Example usage and testing
async def test_checkpoint_system():
    """Test the checkpoint system functionality."""
    checkpoint_manager = HumanCheckpointManager(enable_interactive_mode=False)
    
    # Test research clarification checkpoint
    response1 = await checkpoint_manager.research_clarification_checkpoint(
        context="API Integration Research",
        unclear_query="best practices for authentication",
        research_results=[]
    )
    print(f"Research checkpoint response: {response1.response}")
    
    # Test ambiguous requirements checkpoint
    response2 = await checkpoint_manager.ambiguous_requirements_checkpoint(
        requirement="The system should be fast",
        interpretations=["Sub-second response time", "High throughput", "Low latency"]
    )
    print(f"Requirements checkpoint response: {response2.response}")
    
    # Print summary
    summary = checkpoint_manager.get_checkpoint_summary()
    print(f"Checkpoint summary: {summary}")

if __name__ == "__main__":
    asyncio.run(test_checkpoint_system())
