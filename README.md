# 🤖 AI SRE Agent - Kubernetes Troubleshooting with LLM

An AI-powered SRE agent that troubleshoots Kubernetes pods using LangGraph + DeepSeek, running inside your cluster.

Ask it in plain English: "Why is crash-pod crashing?" - it calls real kubectl tools (get_pods, describe_pod, get_pod_logs) and gives you Root Cause + Fix.

## Demo

- UI: http://localhost:8501 - ChatGPT-style UI with sidebar history
- API: POST /chat - FastAPI backend
- History: Saved in chat_history.json with timestamp, persists after restart

## Architecture

User -> Streamlit UI (localhost:8501) -> FastAPI (/chat) -> LangGraph ReAct Agent -> DeepSeek Chat
Agent uses tools: get_pods(), describe_pod(), get_pod_logs() -> Kubernetes API via ServiceAccount RBAC
Exposed via NodePort Service (30080) - no port-forward needed

## Tech Stack

- LLM: DeepSeek Chat via Anthropic-compatible API
- Agent: LangGraph ReAct Agent + LangChain
- Backend: FastAPI + Uvicorn
- Frontend: Streamlit
- K8s: KIND (kind-calico cluster), RBAC ServiceAccount, NodePort Service
- Deploy: Docker + Kubernetes Deployment

## Project Structure

- app.py - FastAPI: POST /chat, GET /health
- agent.py - LangGraph agent + DeepSeek LLM
- tools.py - K8s tools: get_pods, logs, describe
- ui.py - Streamlit UI + chat history (chat_history.json)
- start.sh - Start UI in background, no terminal held
- requirements.txt
- Dockerfile
- k8s/deployment.yaml - Deployment + Secret env
- k8s/rbac.yaml - ServiceAccount + ClusterRole + Binding
- k8s/service.yaml - NodePort Service 30080
- README.md

## Quick Start

### 1. Create Secret

kubectl create secret generic sre-agent-secret --from-literal=anthropic-token='YOUR_DEEPSEEK_KEY' --from-literal=anthropic-base-url='https://api.deepseek.com/anthropic'

### 2. Build + Load + Deploy

docker build -t sre-agent:latest .
kind load docker-image sre-agent:latest --name kind-calico
kubectl apply -f k8s/rbac.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl get pods
kubectl get svc sre-agent

### 3. Test API (no port-forward needed)

kubectl get nodes -o wide
curl http://172.18.0.2:30080/health
curl -X POST http://172.18.0.2:30080/chat -H "Content-Type: application/json" -d '{"question": "Why is crash-pod crashing in default namespace?"}'

### 4. Run UI

python3 -m venv venv
source venv/bin/activate
pip install streamlit requests
./start.sh
Open: http://localhost:8501

Stop UI: pkill -f streamlit

## Demo Results

Test 1 - Image Pull Pending: Agent correctly said "Not a crash - stuck on Pulling busybox image"

Test 2 - CrashLoopBackOff: Agent correctly said "Container exits immediately with exit 1, Kubernetes restarts with backoff. Give it a long-running command like sleep 3600"

## What I Learned

- Debugging FailedCreate (missing ServiceAccount), ErrImageNeverPull (KIND image load), CrashLoopBackOff (missing docstring in LangChain tools)
- RBAC least-privilege: only get/list/watch on pods/logs/events
- imagePullPolicy: Never + kind load workflow for local dev
- NodePort Service vs port-forward: NodePort is permanent, port-forward holds terminal
- YAML indentation, Python venv on Ubuntu (PEP 668), fixing broken apt repo
- Streamlit + chat history persistence

## Future Improvements

- Deploy UI inside KIND as well (NodePort 30081)
- More tools: get_events, get_deployments, OOMKilled detection
- SQLite / DB for history instead of JSON file
- Slack / PagerDuty integration
