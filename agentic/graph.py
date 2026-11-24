import asyncio
import os
from functools import partial
from langgraph.graph import StateGraph, END
from agentic.agents_state import AgentState
from langgraph.prebuilt import ToolNode, tools_condition
from agentic.tools import (
    get_customer_profile,
    get_invoice_analytics,
    get_ticket_data,
    get_churn_risk_score,
    get_at_risk_accounts,
    get_usage_analytics,
    semantic_retriever,
    fuzzy_search,
    get_subscription,
    get_billing_events,
    get_emails_history,
    get_meetings_history,
    get_call_transcripts,
    get_csm_notes,
    get_ticket_messages,
    run_aggregate_query,
)
from agentic.agents import (
    hitl, retriever, analyst,
    action_planner, critic, report_gen,
)
from agentic.agents.orchestrator import orchestrator_node
from agentic.llms_for_agents import LLMsForAgents
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from configs.db_config import Settings

from agentic.utils.helper_fuctions import (
    collect_tool_results_node,
    route_after_retrieval,
    route_after_analyst,
    route_after_critic,
)

# ── All tools available to the Retriever ──
tools = [
    get_customer_profile, get_ticket_data, get_churn_risk_score,
    get_at_risk_accounts, semantic_retriever, fuzzy_search,
    get_subscription, get_invoice_analytics, get_billing_events,
    get_usage_analytics, get_emails_history, get_meetings_history,
    get_call_transcripts, get_csm_notes, get_ticket_messages,
    run_aggregate_query,
]

llms = LLMsForAgents()

workflow = StateGraph(AgentState)

# ── 1. Define Nodes ──
workflow.add_node("orchestrator", partial(orchestrator_node, llm=llms.planner_llm))
workflow.add_node("customer_data_retriever", partial(retriever.retrieval_node, llm=llms.retriever_llm))
workflow.add_node("tools", ToolNode(tools))
workflow.add_node("collect_tool_result", collect_tool_results_node)
workflow.add_node("analyst", partial(analyst.analyst_node, llm=llms.analyst_llm))
workflow.add_node("action_planner", partial(action_planner.action_plan_node, llm=llms.action_plan_llm))
workflow.add_node("critic", partial(critic.critic_node, llm=llms.critic_llm))
workflow.add_node("hitl_node", hitl.human_approval_node)
workflow.add_node("final_report_node", partial(report_gen.final_report_node, llm=llms.report_gen_llm))


# ── 2. Entry Point ──
workflow.set_entry_point("orchestrator")
workflow.add_edge("orchestrator", "customer_data_retriever")

# ── 3. Retriever ↔ Tools ReAct Loop ──
workflow.add_conditional_edges(
    "customer_data_retriever",
    tools_condition,
    {
        "tools": "tools",
        "__end__": "collect_tool_result",
    },
)
workflow.add_edge("tools", "customer_data_retriever")

# ── 4. After tool collection: conditional routing ──
workflow.add_conditional_edges(
    "collect_tool_result",
    route_after_retrieval,
    {
        "skip_to_report": "final_report_node",
        "go_to_analyst": "analyst",
    },
)

# ── 5. After Analyst: conditional routing ──
workflow.add_conditional_edges(
    "analyst",
    route_after_analyst,
    {
        "go_to_action_planner": "action_planner",
        "go_to_critic": "critic",
    },
)

# ── 6. Action Planner always goes to Critic ──
workflow.add_edge("action_planner", "critic")

# ── 7. After Critic: conditional routing ──
workflow.add_conditional_edges(
    "critic",
    route_after_critic,
    {
        "ready_for_final_report": "final_report_node",
        "ready_for_hitl": "hitl_node",
        "needs_more_info": "orchestrator",
    },
)

# ── 8. HITL → Report → END ──
workflow.add_edge("hitl_node", "final_report_node")
workflow.add_edge("final_report_node", END)

# ── Compile ──
async def create_graph():
    checkpointer_cm = AsyncPostgresSaver.from_conn_string(
        Settings().postgres_conn_string
    )
    checkpointer = await checkpointer_cm.__aenter__()
    graph = workflow.compile(checkpointer=checkpointer)
    return graph, checkpointer_cm

if __name__ == "__main__":
    async def main():
        graph, checkpointer_cm = await create_graph()

        # Save graph visualization
        png_data = graph.get_graph().draw_mermaid_png()

        with open("graph.png", "wb") as f:
            f.write(png_data)

        print("Graph saved as graph.png")

        await checkpointer_cm.__aexit__(None, None, None)

    asyncio.run(main())