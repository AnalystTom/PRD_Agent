#!/usr/bin/env python3
"""
Interactive CLI script for communicating with the LangGraph-based PRD Agent.
"""

import asyncio
from prd_agent.langgraph_agent import PRDAgent

async def chat_with_agent(prd_agent):
    print("Welcome to the PRD Agent Chat Interface!")
    print("")
    print("Commands:")
    print("  - Just describe your app/system idea (e.g., 'I want to create a RAG chatbot')")
    print("  - Type 'generate' to create full PRD artifacts for your last request")
    print("  - Type 'exit' to quit")
    print("")
    
    last_project_description = None
    
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() == 'exit':
            break
        elif user_input.lower() == 'generate':
            if last_project_description:
                print("🚀 Generating complete PRD artifacts...")
                try:
                    artifacts = await prd_agent.generate_prd_from_description(last_project_description)
                    print("✅ PRD artifacts generated successfully!")
                    print("📁 Files created:")
                    for filename in artifacts.keys():
                        print(f"   - outputs/{filename}")
                except Exception as e:
                    print(f"❌ Error generating PRD: {e}")
            else:
                print("❓ Please describe your project first before generating PRD artifacts.")
        else:
            # Check if this looks like a project description
            project_keywords = ['create', 'build', 'develop', 'app', 'system', 'application', 'platform', 'tool', 'service']
            if any(keyword in user_input.lower() for keyword in project_keywords):
                last_project_description = user_input
                print(f"📝 Project description saved. Type 'generate' to create full PRD artifacts.")
            
            # Chat with agent
            try:
                response = await prd_agent.chat(user_input)
                print(f"Agent: {response}")
            except Exception as e:
                print(f"❌ Error: {e}")

async def main():
    prd_agent = PRDAgent()
    if not await prd_agent.initialize():
        print("Failed to initialize PRD agent.")
        return
    
    await chat_with_agent(prd_agent)

if __name__ == "__main__":
    asyncio.run(main())

