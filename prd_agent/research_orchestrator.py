from typing import List, Dict, Optional
import asyncio
import re

# LangGraph and MCP imports
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import Tool
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition

# Local imports
from .data_models import Domain, QuestionResponse, ResearchResult
from .tool_access_check import ToolAccessChecker

class ResearchOrchestrator:
    """Coordinates Context7 and Firecrawl research with intelligent query expansion"""
    
    def __init__(self, llm, available_tools: List[Tool]):
        self.llm = llm
        self.available_tools = available_tools
        self.context7_tools = [tool for tool in available_tools if 'context7' in tool.name.lower()]
        self.firecrawl_tools = [tool for tool in available_tools if 'firecrawl' in tool.name.lower()]

    async def research_domain(self, domain: Domain, responses: List[QuestionResponse]) -> List[ResearchResult]:
        """Autonomous research with human-in-the-loop checkpoints"""
        if not responses:
            return []
            
        print(f"🔍 Researching domain: {domain.value} autonomously")
        
        # Expand responses using LLM autonomously
        expanded_queries = await self._expand_queries_with_llm(domain, responses)
        if not expanded_queries:
            return []
        
        print(f"📝 Generated {len(expanded_queries)} expanded queries")
        
        # Research execution in cycles with checkpoints
        research_results = []
        cycles = 0
        max_cycles = 3

        while cycles < max_cycles:
            # Use Context7 for technical documentation
            if self.context7_tools:
                print("📚 Researching with Context7...")
                context7_results = await self._research_with_context7(expanded_queries)
                research_results.extend(context7_results)
            
            # Use Firecrawl for web research
            if self.firecrawl_tools:
                print("🌐 Researching with Firecrawl...")
                firecrawl_results = await self._research_with_firecrawl(expanded_queries)
                research_results.extend(firecrawl_results)
            
            # Checkpoint integration
            if self._requires_human_input(research_results):
                print("🔍 Human input required for deeper insights")
                # Placeholder for checkpoint logic
                break
            cycles += 1

        # Deduplicate and rank results
        final_results = self._deduplicate_and_rank_results(research_results)
        print(f"✅ Research complete: {len(final_results)} results")
        
        return final_results

    def _requires_human_input(self, results: List[ResearchResult]) -> bool:
        """Checkpoint logic to decide if human input is needed"""
        # Check for ambiguous or unclear results triggering human input
        # Placeholder logic
        if not results or len(results) < 5:
            return True
        return False

    async def _expand_queries_with_llm(self, domain: Domain, responses: List[QuestionResponse]) -> List[str]:
        """Use LLM to expand original user questions for comprehensive research"""
        expanded_queries = []
        
        for response in responses:
            expansion_prompt = f"""
            You are a research query expansion expert. Given the following PRD question and user response, 
            generate 2-3 specific, detailed research queries that would help gather comprehensive information.
            
            Domain: {domain.value.replace('_', ' ').title()}
            Question: {response.question}
            User Response: {response.response}
            
            Generate research queries that would help:
            1. Find technical documentation and best practices
            2. Discover industry standards and compliance requirements
            3. Identify implementation patterns and examples
            
            Format: Return only the queries, one per line, without numbering.
            """
            
            try:
                expanded_content = await self.llm.ainvoke(expansion_prompt)
                # Split the response into individual queries
                queries = [q.strip() for q in expanded_content.content.split('\n') if q.strip()]
                expanded_queries.extend(queries[:3])  # Limit to 3 queries per response
            except Exception as e:
                print(f"Failed to expand query for {response.question}: {e}")
                # Fallback to original question
                expanded_queries.append(response.response)
        
        return expanded_queries
    
    async def _research_with_context7(self, queries: List[str]) -> List[ResearchResult]:
        """Research using Context7 tools for technical documentation"""
        results = []
        
        # Find specific Context7 tools
        resolve_tool = None
        docs_tool = None
        
        for tool in self.context7_tools:
            if 'resolve-library-id' in tool.name:
                resolve_tool = tool
            elif 'get-library-docs' in tool.name:
                docs_tool = tool
        
        for query in queries:
            try:
                # Use Context7 two-step process: resolve library ID, then get docs
                if resolve_tool and docs_tool:
                    # Step 1: Resolve library ID
                    print(f"🔍 Resolving library ID for: {query[:50]}...")
                    try:
                        resolve_response = await resolve_tool.ainvoke({"query": query})
                        
                        if resolve_response and "error" not in str(resolve_response).lower():
                            print(f"📚 Getting documentation for resolved library...")
                            # Step 2: Get documentation using the resolved ID
                            docs_response = await docs_tool.ainvoke({"library_id": resolve_response})
                            
                            if docs_response and "error" not in str(docs_response).lower():
                                result = ResearchResult(
                                    source="context7",
                                    query=query,
                                    content=str(docs_response),
                                    relevance_score=0.9,  # Higher score for actual documentation
                                    citations=["https://context7.com/docs"]
                                )
                                results.append(result)
                                print(f"✅ Context7 research successful for: {query[:50]}...")
                            else:
                                print(f"⚠️ Context7 docs retrieval failed for: {query[:50]}...")
                        else:
                            print(f"⚠️ Context7 library resolution failed for: {query[:50]}...")
                    except Exception as e:
                        print(f"❌ Context7 tool invocation failed: {e}")
                        
                elif self.context7_tools:
                    # Fallback: use any available Context7 tool
                    context7_tool = self.context7_tools[0]
                    try:
                        research_response = await context7_tool.ainvoke({"query": query})
                        
                        if research_response and "error" not in str(research_response).lower():
                            result = ResearchResult(
                                source="context7",
                                query=query,
                                content=str(research_response),
                                relevance_score=0.7,
                                citations=["https://context7.com/docs"]
                            )
                            results.append(result)
                            print(f"📚 Context7 fallback research successful for: {query[:50]}...")
                    except Exception as e:
                        print(f"❌ Context7 fallback tool invocation failed: {e}")
                        
            except Exception as e:
                print(f"❌ Context7 research failed for query '{query}': {e}")
                continue
                
        return results
    
    async def _research_with_firecrawl(self, queries: List[str]) -> List[ResearchResult]:
        """Research using Firecrawl tools for web scraping and market research"""
        results = []
        
        for query in queries:
            try:
                # Use Firecrawl tools for web research
                if self.firecrawl_tools:
                    # Try different Firecrawl tools - prioritize search over crawl for research
                    search_tool = None
                    crawl_tool = None
                    
                    for tool in self.firecrawl_tools:
                        if 'search' in tool.name.lower():
                            search_tool = tool
                        elif 'crawl' in tool.name.lower():
                            crawl_tool = tool
                    
                    # Prefer search tool for research queries
                    selected_tool = search_tool or crawl_tool or self.firecrawl_tools[0]
                    
                    # Prepare search query - format it for web search
                    search_query = f"{query} best practices documentation"
                    
                    # Call the Firecrawl tool using proper async invocation
                    try:
                        research_response = await selected_tool.ainvoke({"query": search_query})
                        
                        # Parse the response
                        if research_response and "error" not in str(research_response).lower():
                            # Extract content from the response
                            content = research_response if isinstance(research_response, str) else str(research_response)
                            
                            # Try to extract URLs from the response for citations
                            citations = ["https://example.com/research"]  # Default citation
                            if "http" in content:
                                # Simple URL extraction
                                import re
                                urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.\&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', content)
                                if urls:
                                    citations = urls[:3]  # Limit to first 3 URLs
                            
                            result = ResearchResult(
                                source="firecrawl",
                                query=query,
                                content=content,
                                relevance_score=0.7,
                                citations=citations
                            )
                            results.append(result)
                            print(f"🌐 Firecrawl research successful for: {query[:50]}...")
                        else:
                            print(f"🌐 Firecrawl returned empty result for: {query[:50]}...")
                    except Exception as e:
                        print(f"❌ Firecrawl tool invocation failed: {e}")
                        
            except Exception as e:
                print(f"Firecrawl research failed for query '{query}': {e}")
                continue
                
        return results

    def _deduplicate_and_rank_results(self, results: List[ResearchResult]) -> List[ResearchResult]:
        """Aggregate, deduplicate, and rank results based on relevance"""
        if not results:
            return []
        
        # Simple deduplication based on content similarity
        unique_results = []
        seen_content = set()
        
        for result in results:
            # Create a simple content signature for deduplication
            content_signature = result.content[:100].lower().strip()
            
            if content_signature not in seen_content:
                seen_content.add(content_signature)
                unique_results.append(result)
        
        # Sort by relevance score (highest first)
        unique_results.sort(key=lambda r: r.relevance_score, reverse=True)
        
        return unique_results
