import os
from langchain_anthropic import ChatAnthropic
from langgraph.prebuilt import create_react_agent
from tools import get_pods, get_pod_logs, describe_pod

llm = ChatAnthropic(
    model=os.getenv("MODEL", "deepseek-chat"),
    temperature=0,
    api_key=os.getenv("ANTHROPIC_AUTH_TOKEN"),
    base_url=os.getenv("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"),
    timeout=60
)
agent = create_react_agent(
    llm,
    tools=[get_pods, get_pod_logs, describe_pod],
    prompt="You are a Senior SRE for Kubernetes. Always call get_pods first, then describe_pod and get_pod_logs. Give root cause + fix in simple steps."
)
def ask_agent(question: str):
    result = agent.invoke({"messages": [("user", question)]})
    return result["messages"][-1].content
