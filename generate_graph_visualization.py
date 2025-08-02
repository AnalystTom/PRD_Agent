#!/usr/bin/env python3
"""
Script to generate and save LangGraph workflow visualization as PNG
"""

import asyncio
import os
from dotenv import load_dotenv
from prd_agent.react_agent import ReActAgent
from prd_agent.data_models import PRDGenerationState, Domain, DomainMapping, QuestionResponse

# Load environment variables
load_dotenv()

def create_sample_prd_state() -> PRDGenerationState:
    """Create a sample PRD state for visualization"""
    
    # Create some sample question responses
    sample_responses = [
        QuestionResponse(
            question_id=1,
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            question="What primary user problem or business goal will the application solve?",
            response="Build a mobile banking app for seamless financial management",
            mandatory=True,
            research_needed=False
        ),
        QuestionResponse(
            question_id=4,
            domain=Domain.APP_ARCHITECTURE,
            question="What architectural pattern best fits your needs?",
            response="Microservices architecture with API gateway",
            mandatory=True,
            research_needed=True
        )
    ]
    
    # Create domain mappings
    domain_mappings = {
        Domain.FUNCTIONAL_REQUIREMENTS: DomainMapping(
            domain=Domain.FUNCTIONAL_REQUIREMENTS,
            questions=sample_responses[:1],
            completion_status=1.0,
            research_results=[]
        ),
        Domain.APP_ARCHITECTURE: DomainMapping(
            domain=Domain.APP_ARCHITECTURE,
            questions=sample_responses[1:],
            completion_status=0.8,
            research_results=[]
        )
    }
    
    return PRDGenerationState(
        project_title="Mobile Banking Application PRD",
        questionnaire_responses=sample_responses,
        domain_mappings=domain_mappings,
        research_context={},
        validation_results={},
        generated_artifacts={},
        quality_gates={}
    )

def generate_graph_visualization():
    """Generate and save the LangGraph workflow visualization"""
    
    try:
        print("🎨 Generating LangGraph workflow visualization...")
        
        # Create sample PRD state
        sample_state = create_sample_prd_state()
        
        # Initialize ReAct agent
        react_agent = ReActAgent(sample_state)
        
        # Create the graph
        graph = react_agent.create_react_graph()
        
        # Generate the visualization
        try:
            # Try to get the graph as PNG
            graph_image = graph.get_graph().draw_mermaid_png()
            
            # Save to file
            output_path = "langgraph_workflow.png"
            with open(output_path, "wb") as f:
                f.write(graph_image)
            
            print(f"✅ Graph visualization saved as: {output_path}")
            print(f"📁 Full path: {os.path.abspath(output_path)}")
            
            # Also try to display basic graph info
            print("\n📊 Graph Structure:")
            print(f"Nodes: {list(graph.get_graph().nodes.keys())}")
            print(f"Edges: {[(edge.source, edge.target) for edge in graph.get_graph().edges]}")
            
        except Exception as e:
            print(f"⚠️ Could not generate PNG (missing dependencies): {e}")
            print("💡 Try installing: pip install 'langgraph[draw]' or graphviz")
            
            # Generate text representation instead
            print("\n📋 Graph Structure (Text):")
            try:
                graph_dict = graph.get_graph().to_json()
                import json
                print(json.dumps(graph_dict, indent=2))
            except Exception as text_error:
                print(f"Could not generate text representation: {text_error}")
                
                # Basic manual representation
                print("Basic workflow:")
                print("START -> agent -> [should_continue] -> tools|END")
                print("tools -> agent")
        
    except Exception as e:
        print(f"❌ Error generating visualization: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    generate_graph_visualization()
