# PRD Agent

## Overview

PRD Agent is a tool for automating the generation of Product Requirements Documents (PRDs) using a multi-tool approach powered by LangGraph and LangChain with integration to multiple MCP tools.


Run the chat with prd_chat_agent.py

## Project Structure

```
/home/russki/projects/Agents/PRD_Agent/
├── .PRD/
│   └── specs/
│       ├── design.md
│       ├── requirements.md
│       └── tasks.md
├── .env
├── .python-version
├── PRD.md
├── README.md
├── create_reddit_mcp_prd.py
├── design.md
├── main.py
├── mcp_enhanced_test_results.json
├── mcp_test_results.json
├── prd_agent/
│   ├── __init__.py
│   ├── artifact_generator.py
│   ├── data_models.py
│   ├── langgraph_agent.py
│   ├── mcp_tools.py
│   ├── questionnaire.py
│   ├── research_orchestrator.py
│   ├── tool_access_check.py
│   └── validation_checker.py
├── pyproject.toml
├── reddit_output/
│   ├── design.md
│   ├── prd_section.md
│   ├── reddit_research.txt
│   ├── requirements.md
│   └── tasks.md
├── requirements.md
├── research_reddit.py
├── tasks.md
├── test_validation_integration.py
└── tests/
    ├── __init__.py
    ├── test_data_models.py
    ├── test_mcp_tools.py
    └── test_questionnaire.py
```

## Running the Project

1. **Environment Setup**
   - Ensure Python 3.11 or higher is installed.
   - Set up your virtual environment:
     ```bash
     python3.11 -m venv venv
     source venv/bin/activate
     ```
   - Install dependencies:
     ```bash
     pip install -r pyproject.toml
     ```
   - Add your API keys to the `.env` file:
     ```
     FIRECRAWL_API_KEY=your_firecrawl_api_key
     GEMINI_API_KEY=your_gemini_api_key
     GOOGLE_API_KEY=your_google_api_key
     OPENAI_API_KEY=your_openai_api_key
     ```

2. **Running the Agent**
   - For a basic workflow, you can run the main script:
     ```bash
     python main.py
     ```
   - To generate a PRD document for a specific query, use:
     ```bash
     python create_reddit_mcp_prd.py
     ```

3. **Testing**
   - To run the tests:
     ```bash
     pytest tests/
     ```

## Key Features

- **Validation and Consistency Check**: Ensures PRDs meet quality standards.
- **Document Generation**: Produces requirements, design, and task documents using LLM models integrated with Context7 and Firecrawl.
- **Automated Workflow**: Supports running and refining PRD workflows automatically.