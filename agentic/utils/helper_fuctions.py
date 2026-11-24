from langchain.messages import ToolMessage
from agentic.agents_state import AgentState
import json



def extract_text(content) -> str:
    """
    Extracts text content from llm output
    """
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        texts = []

        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(item.get("text", ""))

        return "\n".join(texts)

    return str(content)


async def collect_tool_results_node(state: AgentState) -> AgentState:
    print("collect_tool_results_node Executed")

    tool_results = {}

    messages = state.get("messages", [])

    for msg in messages:
        if isinstance(msg, ToolMessage):
            try:
                result = json.loads(msg.content)
            except Exception:
                result = msg.content

            tool_results.setdefault(msg.name, []).append(result)

    # Find the latest non-tool message for retrieval context
    retrieval_context = ""

    for msg in reversed(messages):
        if not isinstance(msg, ToolMessage):
            retrieval_context = extract_text(msg.content)
            break

    return {
        "retrieved_data": {
            "data": tool_results,
            "retrieval_context": retrieval_context,
        }
    }


def route_after_orchestrator(state: AgentState) -> str:
    """Routes after the Orchestrator based on query classification flags."""
    skip_analysis = state.get("skip_analysis", False)
    needs_action = state.get("needs_action", False)

    print(f"Routing after orchestrator: skip_analysis={skip_analysis}, needs_action={needs_action}")

    # All paths start with data retrieval
    return "retrieve_data"


def route_after_retrieval(state: AgentState) -> str:
    """Routes after data retrieval is complete."""
    skip_analysis = state.get("skip_analysis", False)

    if skip_analysis:
        # Simple lookups / pure aggregates → skip analyst, go to report
        print("Routing: skip_analysis=True → final_report_node")
        return "skip_to_report"
    else:
        print("Routing: skip_analysis=False → analyst")
        return "go_to_analyst"


def route_after_analyst(state: AgentState) -> str:
    """Routes after the Analyst based on whether actions are needed."""
    needs_action = state.get("needs_action", False)

    if needs_action:
        print("Routing: needs_action=True → action_planner")
        return "go_to_action_planner"
    else:
        print("Routing: needs_action=False → critic")
        return "go_to_critic"


def route_after_critic(state: AgentState) -> str:
    """Routes after the Critic: HITL if actions exist, retry or report otherwise."""
    print("Routing after critic")

    # Check if there are proposed actions that need approval
    proposed_actions = state.get("proposed_actions")
    has_actions = (
        proposed_actions
        and isinstance(proposed_actions, dict)
        and len(proposed_actions.get("actions", [])) > 0
    )

    if has_actions:
        print("Routing: has proposed actions → hitl_node")
        return "ready_for_hitl"

    # No actions — check retry
    retry_count = state.get("retry_count", 0)
    if retry_count >= 1:
        print(f"Routing: retry_count={retry_count} → final_report_node")
        return "ready_for_final_report"

    # Check critic approval
    critic_report = state.get("critic_report")
    if critic_report and isinstance(critic_report, dict):
        approved = critic_report.get("approved", True)
        if not approved:
            print("Routing: critic rejected → needs_more_info (retry)")
            return "needs_more_info"

    print("Routing: critic passed → final_report_node")
    return "ready_for_final_report"