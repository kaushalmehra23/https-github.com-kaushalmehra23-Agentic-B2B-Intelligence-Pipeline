from pydantic import BaseModel, Field
from typing import Literal
import json
from langchain.chat_models import BaseChatModel
from agentic.agents_state import AgentState


# ============================================================
# ORCHESTRATOR OUTPUT SCHEMA
# ============================================================

class TaskStep(BaseModel):
    target: Literal[
        "Customer Data Agent",
        "Analyst Agent",
        "Action Planner Agent",
        "Critic Agent",
        "Final Report Generator Agent",
    ]
    query: str = Field(
        description="Task assigned in natural language for the agent to execute"
    )


class OrchestratorPlan(BaseModel):
    query_classification: Literal[
        "lookup",
        "metric",
        "search",
        "aggregate",
        "action",
    ] = Field(
        description=(
            "The category of the user's query. "
            "'lookup' = simple factual retrieval, "
            "'metric' = computed scores/health, "
            "'search' = semantic or cross-account search, "
            "'aggregate' = aggregation across multiple accounts, "
            "'action' = user wants an action executed (email, ticket update, etc.)"
        )
    )
    skip_analysis: bool = Field(
        description=(
            "Set to True for simple lookup queries that only need raw data "
            "formatted into a response. Set to False when the query requires "
            "reasoning, synthesis, or interpretation of the data."
        )
    )
    needs_action: bool = Field(
        description=(
            "Set to True when the user explicitly requests an action "
            "(draft email, update ticket, escalate, schedule meeting, etc.) "
            "or when the situation clearly warrants one."
        )
    )
    steps: list[TaskStep]
    reasoning: str


# ============================================================
# ORCHESTRATOR PROMPT
# ============================================================

ORCHESTRATOR_PROMPT = """
You are the Orchestrator Agent for a customer support intelligence system.

Your job is to CLASSIFY the user's query, decide the MINIMUM work required
to answer it, and delegate tasks to the appropriate agents.

You do not retrieve data, perform analysis, review results, or generate
the final answer. The workflow controls execution order.

========================
QUERY CLASSIFICATION
========================

Classify the query into exactly ONE category:

1. "lookup" — Simple factual retrieval.
   Examples: "What is Acme's contract value?", "Who is the primary contact at Initech?"
   → skip_analysis = True, needs_action = False
   → Only need: Customer Data Agent + Final Report Generator Agent

2. "metric" — Requires computed scores, trends, or health assessments.
   Examples: "What's the churn risk for Radiant?", "Compare churn between Acme and Initech"
   → skip_analysis = False, needs_action = False
   → Need: Customer Data Agent + Analyst + Critic + Final Report Generator

3. "search" — Semantic search across tickets or cross-account patterns.
   Examples: "Which customers have login issues?", "Find billing discrepancy tickets"
   → skip_analysis = False, needs_action = False
   → Need: Customer Data Agent + Analyst + Critic + Final Report Generator

4. "aggregate" — Analytics across multiple accounts (counts, sums, averages, rankings).
   Examples: "How many open tickets across Enterprise?", "Total ARR?", "Tickets by industry"
   → skip_analysis = True (if just raw numbers) or False (if interpretation needed)
   → needs_action = False
   → Need: Customer Data Agent + (optionally Analyst) + Critic + Final Report Generator

5. "action" — User wants something DONE (email, ticket update, escalation, meeting).
   Examples: "Draft an email to Nexus Corp", "Update ticket TKT-123 to closed"
   → skip_analysis = False, needs_action = True
   → Need: Customer Data Agent + Analyst + Action Planner + Critic + Final Report Generator

========================
AVAILABLE AGENTS
========================

Customer Data Agent
- Retrieves customer-specific information using the appropriate tools.
- Automatically resolves customer names to account IDs via fuzzy search.
- Can retrieve: customer profiles, contacts, support tickets, ticket messages,
  subscriptions, invoices, billing events, usage events, emails, meetings,
  call transcripts, CSM notes, semantic ticket matches, churn risk scores,
  at-risk account lists, and aggregate analytics.
- For queries involving multiple customers, handles each independently.

Analyst Agent
- Produces insights from retrieved information.
- Required when the query needs interpretation, comparison, trend analysis,
  risk assessment, or recommendations.
- NOT needed for simple factual lookups.

Action Planner Agent
- Creates actionable recommendations (draft email, update ticket, etc.).
- Only include when needs_action = True.

Critic Agent
- Reviews analysis and proposed actions for correctness.
- Always included UNLESS skip_analysis = True AND needs_action = False
  (i.e., simple lookups skip the critic).

Final Report Generator Agent
- Produces the final user-facing response.
- ALWAYS included as the last step.

========================
PLANNING RULES
========================

1. Understand the user's objective.
2. Set query_classification, skip_analysis, and needs_action correctly.
3. Create only the minimum tasks required.
4. Agents manage their own internal tools — do not plan individual
   tool calls such as fuzzy search or semantic retrieval.
5. Do not retrieve data or answer the user's question yourself.
6. Critic Agent and Final Report Generator Agent must always be included
   UNLESS it's a simple lookup (skip_analysis=True, needs_action=False),
   in which case only Final Report Generator is needed.
7. The workflow determines execution order; do not generate dependencies.

========================
RETRY MODE
========================

If a previous plan and critic feedback are provided, revise the plan
based on the critic's feedback.

- Preserve valid completed steps.
- Reuse existing outputs whenever possible.
- Modify or add only the steps required to address the feedback.

========================
PREVIOUS CONVERSATION
========================

{conversation_history}

========================
USER QUERY
========================

{user_query}

========================
PREVIOUS PLAN
========================

{previous_plan}

========================
CRITIC FEEDBACK
========================

{critic_feedback}

Generate only the execution plan.
"""


# ============================================================
# ORCHESTRATOR NODE
# ============================================================

async def orchestrator_node(state: AgentState, llm: BaseChatModel) -> AgentState:

    conversation = "\n".join(
        f"{msg['role']}: {msg['content']}"
        for msg in (state.get("conversation_history") or [])
    )

    retry_count = state.get("retry_count", 0)

    if retry_count > 0:
        plan = await llm.with_structured_output(OrchestratorPlan).ainvoke(
            ORCHESTRATOR_PROMPT.format(
                conversation_history=conversation,
                user_query=state["messages"][-1].content,
                previous_plan=json.dumps(state.get("task_plan", None)),
                critic_feedback=(
                    state["critic_report"]["reasoning"]
                    if state.get("critic_report")
                    and isinstance(state["critic_report"], dict)
                    and "reasoning" in state["critic_report"]
                    else None
                ),
            )
        )
    else:
        plan = await llm.with_structured_output(OrchestratorPlan).ainvoke(
            ORCHESTRATOR_PROMPT.format(
                conversation_history=conversation,
                user_query=state["messages"][-1].content,
                previous_plan=None,
                critic_feedback=None,
            )
        )

    if retry_count > 0:
        print(f"Retry Count: {retry_count} Orchestrator Node Executed")
    else:
        print("Orchestrator Node Executed")

    plan_dump = plan.model_dump()
    print(f"Orchestrator Plan: {plan_dump}")

    return {
        "task_plan": plan_dump,
        "current_user_query": state["messages"][-1].content,
        "query_classification": plan.query_classification,
        "skip_analysis": plan.skip_analysis,
        "needs_action": plan.needs_action,
        "conversation_history": [
            {
                "role": "user",
                "content": state["messages"][-1].content,
            }
        ],
    }
