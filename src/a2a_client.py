import uuid
import httpx

class A2AClient:
    """Lightweight A2A client card discovery and JSON-RPC task designation"""
    def discover_agent(self, base_url: str) -> dict:
        """Fetches the remote agent's public Agent Card"""

        resp = httpx.get(f"{base_url}/.well-known/agent-card.json", timeout=10.0)  #.well-known is a url path convention which is used in publishing standardized information on web servers
        resp.raise_for_status()
        return resp.json()

    def send_task(self, base_url: str, prompt_text: str)-> str:
        """Sends an A2A JSON-RPC message/send request and txtracts the returned Artifact text"""
        payload =  {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "message/send","method": "message/send",
            "params":{
                "message":{
                    "role": "user",
                    "parts": [{"kind": "text", "text": prompt_text}],

                }
            }
        }
        resp = httpx.post(f"{base_url}/", json = payload, timeout = 120.0)
        resp.raise_for_status()
        body = resp.json()

        if "error" in body:
            raise RuntimeError(f"A2A Error: {body["error"]}")

        # Extract the text from the first returned artifact
        artifacts = body["result"].get("artifacts", [])
        return artifacts[0]["parts"][0]["text"]