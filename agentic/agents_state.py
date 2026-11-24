import operator
from typing import TypedDict, Annotated, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

class RetrievedData(TypedDict):
    data: dict[str, Any]
    retrieval_context: str

class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    current_user_query: str
    conversation_history: Annotated[
        list[dict[str, str]],
        operator.add
    ]
    task_plan: dict
    retrieved_data: RetrievedData
    aggregate_results: dict | None
    analysis: dict | None
    proposed_actions: list[dict] | None
    critic_report: list[dict] | None
    hitl_decisions: list[dict] | None
    execution_results: list | None
    retry_count: int

    # Orchestrator control flags
    query_classification: str       # "lookup" | "metric" | "search" | "aggregate" | "action"
    skip_analysis: bool             # True => skip Analyst/Critic, go straight to Report
    needs_action: bool              # True => route through Action Planner after Analyst