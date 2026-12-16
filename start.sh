#!/bin/bash
cd ~/sre-agent
source venv/bin/activate
nohup streamlit run ui.py --server.headless true > /tmp/ui.log 2>&1 &
echo "UI running at http://localhost:8501"
echo "Stop with: pkill -f streamlit"
