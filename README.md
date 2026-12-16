# 🤖 AI SRE Agent - Kubernetes Troubleshooting with LLM

An AI-powered SRE agent that troubleshoots Kubernetes pods using LangGraph + DeepSeek, running inside your cluster.

Ask it in plain English: "Why is crash-pod crashing?" - it calls real kubectl tools (get_pods, describe_pod, get_pod_logs) and gives you Root Cause + Fix.

## Architecture

User -> curl -> FastAPI (/chat) -> LangGraph ReAct Agent -> DeepSeek Chat
Agent uses tools: get_pods(), describe_pod(), get_pod_logs() -> Kubernetes API via ServiceAccount RBAC

## Tech Stack

- LLM: DeepSeek Chat via Anthropic-compatible API
- Agent: LangGraph ReAct Agent + LangChain
- Backend: FastAPI + Uvicorn
- K8s: KIND (kind-calico cluster), RBAC ServiceAccount
- Deploy: Docker + Kubernetes Deployment

## Project Structure

- app.py - FastAPI: POST /chat, GET /health
- agent.py - LangGraph agent + DeepSeek LLM
- tools.py - K8s tools: get_pods, logs, describe
- requirements.txt
- Dockerfile
- k8s/deployment.yaml - Deployment + Secret env
- k8s/rbac.yaml - ServiceAccount + ClusterRole + Binding
- README.md

## Quick Start

### 1. Create Secret

kubectl create secret generic sre-agent-secret --from-literal=anthropic-token='YOUR_DEEPSEEK_KEY' --from-literal=anthropic-base-url='https://api.deepseek.com/anthropic'

### 2. Build + Load + Deploy

docker build -t sre-agent:latest .
kind load docker-image sre-agent:latest --name kind-calico
kubectl apply -f k8s/rbac.yaml
kubectl apply -f k8s/deployment.yaml
kubectl get pods -w

### 3. Test It

kubectl run crash-pod --image=busybox:1.36 -- sh -c "exit 1"
kubectl port-forward deploy/sre-agent 8000:8000
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" -d '{"question": "Why is crash-pod crashing in default namespace?"}'

## Demo Results

Test 1 - Image Pull Pending: Agent correctly said "Not a crash - stuck on Pulling busybox image"

Test 2 - CrashLoopBackOff: Agent correctly said "Container exits immediately with exit 1, Kubernetes restarts with backoff. Give it a long-running command like sleep 3600"

## What I Learned

- Debugging FailedCreate (missing ServiceAccount), ErrImageNeverPull (KIND image load), CrashLoopBackOff (missing docstring in LangChain tools)
- RBAC least-privilege: only get/list/watch on pods/logs/events
- imagePullPolicy: Never + kind load workflow for local dev

## Future Improvements

- Streamlit UI
- More tools: get_events, get_deployments, OOMKilled detection
- Slack / PagerDuty integration
