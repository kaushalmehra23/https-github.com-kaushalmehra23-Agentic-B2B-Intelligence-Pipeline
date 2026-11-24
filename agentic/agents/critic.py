from langchain.chat_models import BaseChatModel
from pydantic import BaseModel, Field
from agentic.agents_state import AgentState
import json

class ActionReview(BaseModel):
    action_index: int
    approved: bool
    reasoning: str
    issues: list[str] = []
    suggestions: list[str] = []

class CriticReport(BaseModel):
    approved: bool = Field(description="Whether the overall analysis and proposed actions (if any) are approved.")
    reasoning: str = Field(description="Detailed reasoning for approval or rejection.")
    action_reviews: list[ActionReview] | None = Field(default=None, description="Reviews for specific actions, if any were proposed.")


CRITIC_PROMPT = """
You are the Critic Agent for a customer support intelligence system.

Your responsibility is to independently verify the quality and correctness of the Analyst's Report and any Proposed Actions against the raw Retrieved Data.

You are NOT an analyst, planner, or executor. You do not retrieve data or perform new analysis.
Your sole responsibility is to verify that the available outputs are factually supported, logically consistent, and aligned with the user's request.

You will receive:
1. The original user request.
2. The task assigned.
3. Retriever Output (raw retrieved data - the absolute source of truth).
4. Analyst Report (the analysis to review).
5. Action Plan (proposed actions to review, if any).

User Request:
{user_query}

Task:
{task}

Retriever Output:
{retrieved_data}

Analyst Report:
{analysis}

Action Plan:
{action_plan}

========================
EVALUATION RULES
========================

You MUST evaluate the Analyst Report for accuracy and hallucinations, and evaluate any actions for validity.
Set `approved` to True ONLY if the analysis is correct AND all actions (if any) are valid.
Set `approved` to False if the Analyst hallucinates, contradicts the retrieved data, or if any action is unsafe/invalid.

1. FACTUAL VERIFICATION (ANALYSIS)
- Compare the Analyst Report against the Retriever Output.
- Verify numerical values, dates, statuses, counts, and claims.
- Identify unsupported, exaggerated, or incorrect conclusions.
- If the Analyst invented facts not present in the Retriever Output, set `approved` to False.

2. ACTION VERIFICATION
- If an Action Plan exists, evaluate every proposed action.
- Ensure the action is supported by the evidence and is relevant to the user request.
- If an action is invalid, unsupported, or unsafe, set `approved` to False and provide details in `action_reviews`.

GENERAL RULES:
- Never invent evidence.
- Base every decision only on the provided inputs.
- If the Analyst correctly states that there is insufficient data to answer the query, that is a GOOD analysis. Approve it.
- Do not penalize the analysis for leaving optional fields (like customer_health or risks) empty if they were not requested.

Return ONLY the specified structured output.
"""



async def critic_node(state: AgentState, llm: BaseChatModel) -> AgentState:
    step = next(
        (s for s in state["task_plan"]["steps"]
        if s["target"] == "Critic Agent"),
        None,
    )
    report = None
    if step:
        if state.get("retry_count", 0) > 0:
            print(f"Retry Count: {state.get('retry_count')} Critic Node Executed")
        else:
            print("Critic Node Executed")
            
        report = await llm.with_structured_output(CriticReport).ainvoke(
            CRITIC_PROMPT.format(retrieved_data=json.dumps(state.get("retrieved_data", {})),
                                  analysis=json.dumps(state.get("analysis", {})),
                                  action_plan=json.dumps(state.get("proposed_actions", "")),
                                  task=step["query"],
                                  user_query=state.get("current_user_query", ""))
        )
        
        report_dict = report.model_dump()
        
        if not report_dict.get("approved"):
            print(f"Critic Rejected: {report_dict}")
            print(f"retry count: {state.get('retry_count', 0)}")
            return {
                "critic_report": report_dict,
                "retry_count": state.get("retry_count", 0) + 1,
            }
            
        return {"critic_report": report_dict}
        
    return {"critic_report": {}}