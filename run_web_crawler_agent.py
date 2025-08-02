#!/usr/bin/env python3
"""
Script to execute the LangGraph workflow for the Web Crawler Agent.
"""

import asyncio
from prd_agent.react_agent import ReActAgent
from prd_agent.data_models import PRDGenerationState, Domain, DomainMapping, QuestionResponse
from prd_agent.user_input_analysis import UserInputAnalysisEngine
from prd_agent.domain_assessment import DomainAssessmentEngine

# Set up the initial project title and context
project_title = "Web Crawler Agent"

# Create some sample question responses and mock initial state for web crawler
sample_responses = {
    Domain.FUNCTIONAL_REQUIREMENTS: [
        QuestionResponse(
            question_id=1,
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            question="What primary user problem or business goal will the application solve?",
            response="Build a scalable web crawler to systematically collect and index web content for search engines, data analysis, and content monitoring.",
            mandatory=True,
            research_needed=False
        ),
        QuestionResponse(
            question_id=2,
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            question="What are the core features and capabilities?",
            response="Multi-threaded crawling, robots.txt compliance, content extraction, duplicate detection, rate limiting, and data export capabilities.",
            mandatory=True,
            research_needed=False
        )
    ],
    Domain.APP_ARCHITECTURE: [
        QuestionResponse(
            question_id=5,
            domain=Domain.APP_ARCHITECTURE,
            question="What is the overall system architecture?",
            response="Distributed microservices architecture with queue-based task management, scalable worker nodes, and centralized data storage.",
            mandatory=True,
            research_needed=False
        )
    ],
    Domain.DATA_DESIGN: [
        QuestionResponse(
            question_id=8,
            domain=Domain.DATA_DESIGN,
            question="What data will be stored and how?",
            response="Store crawled URLs, page content, metadata, crawl status, and indexing information in both relational and document databases.",
            mandatory=True,
            research_needed=False
        )
    ],
    Domain.PERFORMANCE_SCALABILITY: [
        QuestionResponse(
            question_id=12,
            domain=Domain.PERFORMANCE_SCALABILITY,
            question="What are the performance and scalability requirements?",
            response="Handle 10,000+ pages per minute, scale horizontally with worker nodes, maintain low latency for priority URLs.",
            mandatory=True,
            research_needed=False
        )
    ]
}

domain_mappings = {}
for domain, responses in sample_responses.items():
    domain_mappings[domain] = DomainMapping(
        domain=domain,
        questions=responses,
        completion_status=1.0,
        research_results=[]
    )

state = PRDGenerationState(
    project_title=project_title,
    questionnaire_responses=[],
    domain_mappings=domain_mappings,
    research_context={},
    validation_results={},
    generated_artifacts={},
    quality_gates={}
)

def run_workflow():
    """Run the LangGraph ReAct agent workflow for Web Crawler."""
    print("🚀 Starting LangGraph workflow for Web Crawler Agent...")
    
    # Initialize User Input Analysis
    user_input_engine = UserInputAnalysisEngine()
    input_analysis_result = user_input_engine.analyze("Create a Web Crawler Agent for systematic web content collection.")
    print("🔍 Analyzing user input...")
    print("User Input Analysis:", input_analysis_result)

    # Initialize ReAct agent
    react_agent = ReActAgent(state)
    graph = react_agent.create_react_graph()
    
    # Run the workflow
    try:
        from langchain_core.messages import HumanMessage
        import asyncio
        
        # Web crawler specific input
        initial_input = "Create comprehensive requirements for a Web Crawler Agent that can systematically crawl websites, extract content, respect robots.txt, handle rate limiting, detect duplicates, and provide scalable data collection for search engines and content analysis."
        input_message = {
            "messages": [HumanMessage(content=initial_input)]
        }
        
        print(f"🔍 Processing: {initial_input}")
        
        # Invoke the graph for Chain of Thought processing
        print("🧠 Starting Chain of Thought processing...")
        stream = graph.stream(input_message, stream_mode="values")
        
        # Collect and print outputs with CoT tracking
        iteration = 0
        with open("outputs/web_crawler_output.txt", "w") as f:
            f.write(f"Web Crawler Agent PRD Generation\n")
            f.write(f"===================================\n\n")
            f.write(f"Initial Request: {initial_input}\n\n")
            
            for s in stream:
                iteration += 1
                message = s["messages"][-1]
                content_preview = message.content[:200] if hasattr(message, 'content') else str(message)[:200]
                
                if iteration == 1:
                    print(f"🧠 CoT Phase {iteration}: Initial analysis - {content_preview}...")
                elif iteration <= 3:
                    print(f"🔄 Refinement Phase {iteration-1}: {content_preview}...")
                else:
                    print(f"🎯 Final Processing: {content_preview}...")
                
                f.write(f"Processing Step {iteration}:\n{getattr(message, 'content', str(message))}\n\n")
                f.write("-" * 50 + "\n\n")

        print("✅ Chain of Thought and Refinement completed!")
        print("📝 Generating PRD artifacts...")

        # Generate PRD artifacts using the ArtifactGenerator
        artifact_generator = react_agent.artifact_generator
        artifacts = asyncio.run(artifact_generator.generate_complete_prd_package(state))
        artifact_generator.save_artifacts_to_files(artifacts, "outputs")

        print("✅ PRD artifacts generated and saved!")

        # Run domain assessment with reflection
        print("📊 Running domain assessment with CoT reflection...")
        domain_engine = DomainAssessmentEngine()
        assessment = domain_engine.assess(state)
        
        with open("outputs/web_crawler_assessment.txt", "w") as f:
            f.write("Web Crawler Agent - Domain Assessment\n")
            f.write("====================================\n\n")
            f.write("Assessment conducted after Chain of Thought processing and refinement.\n\n")
            
            for domain, result in assessment.items():
                f.write(f"Domain: {domain}\n")
                f.write(f"Score: {result.score}\n")
                f.write(f"Findings: {result.findings}\n")
                f.write(f"Improvements: {result.improvement_suggestions}\n\n")
        
        print("✅ Domain assessment completed! Saved to outputs/web_crawler_assessment.txt")
        print(f"🎉 Web Crawler PRD generation completed with {iteration} processing steps!")
        
    except Exception as e:
        print(f"❌ Error during workflow execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_workflow()
