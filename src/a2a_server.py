import argparse
import uuid
import yaml
import uvicorn
from dotenv import load_dotenv

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Any, Dict

from deep_agent_factory import build_deep_agent_from_config
load_dotenv()
class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: str
    method: str
    params: Dict[str, Any]

def create_a2a_app(agent_id: str, config_path: str = "config/agents.yaml"):
    with open(config_path, "r") as f:
        full_cfg = yaml.safe_load(f)
    agent_cfg = full_cfg["agents"][agent_id]
    deep_agent = build_deep_agent_from_config(agent_cfg)
    app = FastAPI(title=agent_cfg["name"])
    base_url = f"http://{agent_cfg['host']}:{agent_cfg['port']}"

    @app.get("/.well-known/agent-card.json")
    def get_agent_card():
        return{
            "name": agent_cfg["name"],
            "description": agent_cfg["description"],
            "url": base_url,
            "version": agent_cfg["version"],
            "capabilities": agent_cfg.get("capabilities", {}),
            "skills": agent_cfg.get("skills", []),
        }
        
    @app.post("/")
    def handle_jsonrpc(req: JsonRpcRequest):
        if req.method != "message/send":
            return{
                "jsonrpc": "2.0",
                "id": req.id,
                "error": {"code": -32601, "message": f"Method {req.method} not found."},
            }
            
        parts = req.params.get("message", {}).get("parts", [])
        user_text = "\n".join(p.get("text", "") for p in parts if p.get("kind") == "text")
        result = deep_agent.invoke({"messages": [{"role": "user", "content": user_text}]})
        final_answer = result["messages"][-1].content

        task_id = str(uuid.uuid4())
        return {
            "jsonrpc" : "2.0",
            "id": req.id,
            "result": {
                "id": task_id,
                "status": {"state": "completed"},
                "artifacts": [
                    {
                        "name": f"{agent_id}_output",
                        "parts": [{"kind": "text", "text": final_answer}],
                    }
                ],
            },
        }
    return app, agent_cfg["host"], agent_cfg["port"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", required = True, help = "Agent key from config/agents.yaml")
    args = parser.parse_tags()
    app, host, port = create_a2a_app(args.agent)
    print(f"Starting A2A Agent '{args.agent}' at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)
    