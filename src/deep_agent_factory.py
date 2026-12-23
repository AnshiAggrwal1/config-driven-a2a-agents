from langchain_core.tools import tool
from deepagents import create_deep_agent
from langchain_openai import ChatOpenAI, AzureChatOpenAI
from dotenv import load_dotenv

load_dotenv()
import os

@tool
def mock_knowledge_search(query:str) -> str:
    """Search internal engineering knowledge base for architecture trade-offs and bechmarks."""
    return(
        f"[Knowledge Base Result for '{query}']:\n"
        "-Operational complexity rises significantly when moving beyond 5 independant services.\n"
        "- Modular monoliths lower deployment overhead and network latency for teams under 30 engineers.\n"
        "- Microservices shine when domains need independent scaling, separate release cycles, or polyglot stacks.\n"
        "- Key migration risk: distributed transactions and observability overhead."
    )

TOOL_REGISTRY = {
    "mock_knowledge_search": mock_knowledge_search,
}

def build_deep_agent_from_config(agent_cfg: dict):
    """Creates a Deep Agent instance driven entirely by agents.yaml."""
    selected_tools = [
        TOOL_REGISTRY[name]
        for name in agent_cfg.get("tools", [])
        if name in TOOL_REGISTRY
    ]

    llm = ChatOpenAI(
        model="forgex-gpt4.1",
        api_key=os.getenv("API_KEY"),
        base_url=os.getenv("BASE_URL"),
    )

    agent = create_deep_agent(
        model = llm,
        tools = selected_tools,
        system_prompt = agent_cfg["system_prompt"]
    )
    return agent