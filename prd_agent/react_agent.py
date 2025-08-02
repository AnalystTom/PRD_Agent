from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage, BaseMessage
from langgraph.graph import StateGraph, END, MessagesState
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Dict, Any, List
from .data_models import PRDGenerationState, Domain, QuestionResponse
from .artifact_generator import ArtifactGenerator
import json
import os

# Initialize the LLM
model = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=os.getenv("GEMINI_API_KEY"))

# The ReAct agent
class ReActAgent:
    def __init__(self, state: PRDGenerationState):
        self.state = state
        self.tools_by_name = {}
        
        # Initialize artifact generator
        self.artifact_generator = ArtifactGenerator(model)
        
        # Define tools here
        self.define_tools()
        
        # Bind tools to the model
        self.model = model.bind_tools(self.tools_by_name.values())

    def define_tools(self):
        """Define the tools to assist the agent's workflow"""
        @tool
        def refine_design(input_text: str) -> str:
            """Refine design specifications using given input text."""
            # Placeholder implementation
            return f"Refined design from: {input_text}"

        @tool
        def refine_requirements(input_text: str) -> str:
            """Refine requirements documentation using given input text."""
            # Placeholder implementation
            return f"Refined requirements from: {input_text}"

        @tool
        def refine_tasks(input_text: str) -> str:
            """Refine task documentation using given input text."""
            # Placeholder implementation
            return f"Refined tasks from: {input_text}"

        tools = [refine_design, refine_requirements, refine_tasks]
        self.tools_by_name = {tool.name: tool for tool in tools}

    def create_react_graph(self) -> StateGraph:
        """Construct and compile the ReAct agent workflow graph"""

        def tool_node(state: MessagesState):
            outputs = []
            for tool_call in state["messages"][-1].tool_calls:
                tool_result = self.tools_by_name[tool_call["name"]].invoke(tool_call["args"])
                outputs.append(ToolMessage(content=str(tool_result), name=tool_call["name"], tool_call_id=tool_call["id"]))
            return {"messages": outputs}

        def call_model(state: MessagesState, config: RunnableConfig = None):
            system_prompt = SystemMessage("You are a PRD refinement agent. Refine the provided content based on user input and tool assistance for the Reddit Scraper Agent project.")
            response = self.model.invoke([system_prompt] + state["messages"], config)
            return {"messages": [response]}

        def should_continue(state: MessagesState):
            messages = state["messages"]
            last_message = messages[-1]
            return "tools" if hasattr(last_message, 'tool_calls') and last_message.tool_calls else END

        workflow = StateGraph(MessagesState)
        workflow.add_node("agent", call_model)
        workflow.add_node("tools", tool_node)
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
        workflow.add_edge("tools", "agent")
        return workflow.compile()

    def run_react_agent(self):
        """Execute the ReAct agent"""
        graph = self.create_react_graph()
        for domain_name, domain_data in self.state.domain_mappings.items():
            query = f"Refine {domain_name} based on detailed analysis."
            input_message = HumanMessage(content=query)
            stream = graph.stream({"messages": [input_message]}, stream_mode="values")
            for s in stream:
                s["messages"][-1].pretty_print()

