from fastapi import FastAPI
from agent import ask_agent
app = FastAPI()
@app.post("/chat")
def chat(q: dict):
    return {"answer": ask_agent(q["question"])}
@app.get("/health")
def health():
    return {"status": "ok"}
