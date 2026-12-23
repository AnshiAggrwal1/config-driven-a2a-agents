import yaml
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from a2a_client import A2AClient

# Shared Graph state: data flows from node to node
class WorkflowState(TypedDict, total = False):
    topic: str
    research_notes: str
    final_brief: str
    revision_count: int
    audit_log: List[str]

def build_graph_from_config(
    agents_cfg_path: str = "config/agents.yaml",
    workflow_cfg_path: str = "config/workflow.yaml",
):
    with open(agents_cfg_path) as f:
        agents_cfg = yaml.safe_load(f)["agents"]
    with open(workflow_cfg_path) as f:
        workflow_cfg = yaml.safe_load(f)["workflow"]

    a2a = A2AClient()
    discovered_urls = {}     

    # Verify every agent referenced in workflow.yaml
    print("\n--- A2A Agent Discovery ---")

    for node_cfg in workflow_cfg["nodes"]:
        ref = node_cfg["agent_ref"]
        url = f"http://{agents_cfg[ref]["host"]}:{agents_cfg[ref]["port"]}"
        card = a2a.discover_agent(url)
        discovered_urls[ref] = card["url"]
        skill_names = [s["name"] for s in card.get("skills", [])]
        print(f"Discovered: {card['name']} ({card['url']}) | Skills: {skill_names}")

    # creating a langgraph node function from YAML
    def make_a2a_node(node_cfg: dict):
        ref = node_cfg["agent_ref"]
        in_field = node_cfg["input_field"]
        out_field = node_cfg["output_field"]
        target_url = discovered_urls[ref]

        def node_fn(state: WorkflowState) -> dict:
            print(f"\n[LangGraph Node: {node_cfg["id"]}] -> Calling A2A agent '{ref}'...")
            input_data = state.get(in_field, "")
            # If this is a retry, include context so the agent knows to refine
            if state.get("revision_count", 0)>0 and node_cfg["id"] == workflow_cfg["entry_point"]:
                input_data = f"Revise and deepen research for : {state["topic"]}"

            artifect_text = a2a.send_task(target_url, input_data)
            log = state.get("audit_log", []) + [f"{node_cfg["id"]} completed via {target_url}"]
            return {out_field: artifect_text, "audit_log": log}
        return node_fn

    # Assemble the langgraph stategraph dynamically
    builder = StateGraph(WorkflowState)
    for node_cfg in workflow_cfg["nodes"]:
        builder.add_node(node_cfg["id"], make_a2a_node(node_cfg))

    print("Registered nodes:", list(builder.nodes.keys()))
    builder.set_entry_point(workflow_cfg["entry_point"])
    for edge in workflow_cfg.get("edges", []):
        builder.add_edge(edge["from"], edge["to"])

    # Conditional revision loop for YAML
    routing = workflow_cfg.get("conditional_routing")
    if routing:
        max_revisions = workflow_cfg.get("max_revisions", 1)

        def decide_next(state: WorkflowState) -> str:
            output_text = state.get(routing["check_field"], "")
            revisions = state.get("revision_count", 0)
            if routing["retry_keyword"] in output_text and revisions < max_revisions:
                print("[LangGraph Router] Revision requested -> Looping back!")
                return "retry" 
            return "pass"

        builder.add_conditional_edges(
            routing["from"],
            decide_next,
            {
                "retry": routing["on_retry"],
                "pass": END if routing["on_pass"] == "END" else routing["on_pass"],
            },
        )

    print("Configured edges:", workflow_cfg.get("edges", []))
    print("Conditional routing:", routing)
    return builder.compile()

if __name__ == "__main__":
    graph = build_graph_from_config()

    user_topic = input("Enter the question you want to ask: ")
    print(f"\nRunning POC for topic: {user_topic}")

    final_state = graph.invoke({"topic": user_topic, "revision_count": 0, "audit_log": []})

    print("\n================ RESEARCH NOTES ================\n")
    print(final_state.get("research_notes", "No research output found"))

    print("\n================ FINAL EXECUTIVE BRIEF ================\n")
    print(final_state.get("final_brief", "No brief generated"))

    print("\n================ A2A AUDIT LOG ================\n")
    for entry in final_state["audit_log"]:
        print(f"- {entry}")

    