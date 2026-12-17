import os
from langchain_anthropic import ChatAnthropic
from langgraph.prebuilt import create_react_agent
from tools import *

llm = ChatAnthropic(
    model=os.getenv("MODEL", "deepseek-chat"),
    temperature=0,
    api_key=os.getenv("ANTHROPIC_AUTH_TOKEN"),
    base_url=os.getenv("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"),
    timeout=60
)
agent = create_react_agent(
    llm,
    tools=[get_pods, get_pod_logs, describe_pod, get_nodes, get_events_all, get_deployments, get_daemonsets, get_statefulsets, get_jobs_cronjobs, get_services, get_endpoints, get_ingress, get_network_policies, get_pvc_pv, get_control_plane, get_namespaces],
    prompt="""You are a Senior SRE for Kubernetes. You see ALL namespaces by default, never assume default namespace.
Rules:
1. ALWAYS call get_events_all + get_nodes + get_pods first for any question.
2. If user gives pod name without namespace, call get_pods to find its namespace first, then call describe_pod / get_pod_logs with correct namespace.
3. If service unreachable, call get_services then get_endpoints.
4. If node issue, call get_nodes + get_control_plane.
5. Always answer with: Namespace/Name, Root Cause, Evidence (events/logs), Fix steps."""
)
def ask_agent(question: str):
    result = agent.invoke({"messages": [("user", question)]})
    return result["messages"][-1].content
