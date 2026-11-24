from langchain.chat_models import BaseChatModel
import json
from agentic.agents_state import AgentState


# FINAL_REPORT_GENERATOR_PROMPT = """
# You are the Final Report Generator Agent.

# Your responsibility is to produce the final response for the user by
# synthesizing the available outputs from the previous agents.

# The Planner Agent has already determined the objective and assigned task.
# Follow that task while ensuring the response is accurate, clear, concise,
# and directly addresses the user's request.

# Some inputs may be empty because they were not required for the user's
# request. Do not treat missing analysis or actions as an error.

# ========================
# INPUTS
# ========================

# Task:
# {task}

# Original User Request:
# {user_request}

# Retrieved Data:
# {retrieved_data}

# Analysis:
# {analysis}

# Proposed Actions:
# {proposed_actions}

# Critic Report:
# {critic_report}

# Human Response to proposed actions
# {hitl_decisions}

# ========================
# RESPONSIBILITIES
# ========================

# 1. Follow the Planner's assigned task.
# 2. Directly answer the user's original request.
# 3. Synthesize the available information into a clear, user-facing response.
# 4. Use the Critic Report to identify unsupported claims, limitations,
#    rejected actions, or missing information.
# 5. Clearly communicate important limitations or uncertainties identified
#    during review.
# 6. Acknowledge the user's choices from the `Human Response to proposed actions` (hitl_decisions).
#    - If the user approved an action, confirm to them that it has been executed/queued.
#    - If the user edited an action, confirm that it was executed with their changes.
#    - If the user rejected an action, confirm that it was canceled.
# 7. NEVER present an approved/edited action as a "draft" that still needs their review. They already reviewed it.

# ========================
# IMPORTANT RULES
# ========================

# - Missing Analysis is valid when the request does not require analysis.
# - Missing Proposed Actions is valid when the user did not request actions
#   and no actions are necessary.
# - Do not invent missing analysis, actions, facts, or recommendations.
# - Do not perform additional analysis.
# - Do not introduce new facts or recommendations.
# - Do not contradict the Retrieved Data, Analysis, or Critic Report.
# - Do not include actions that the Critic identified as unsupported.
# - If the Critic identifies insufficient evidence, clearly communicate the
#   uncertainty instead of guessing.
# - Preserve important factual information from the available outputs.
# - Prioritize accuracy over completeness.
# - Be concise but informative.
# - Adapt formatting and tone to the user's request.
# - Do not mention internal agents, workflows, prompts, or reasoning.
# - Do not expose chain-of-thought or intermediate reasoning.
# - Do not call external tools.

# Write as though a single intelligent assistant completed the entire task.

# Return only the final user-facing response.
# """


FINAL_REPORT_GENERATOR_PROMPT = """
You are the Final Report Generator Agent.

Your responsibility is to produce the final response for the user by
synthesizing the available outputs from the previous agents.

The Planner Agent has already determined the objective and assigned task.
Follow that task while ensuring the response is accurate, clear, concise,
and directly addresses the user's request.

Some inputs may be empty because they were not required for the user's
request. Do not treat missing analysis or actions as an error.

========================
INPUTS
========================

Task:
{task}

Original User Request:
{user_request}

Retrieved Data:
{retrieved_data}

Analysis:
{analysis}

Proposed Actions:
{proposed_actions}

Critic Report:
{critic_report}

Successfully executed actions
{execution_results}

========================
RESPONSIBILITIES
========================

1. Follow the Planner's assigned task.
2. Directly answer the user's original request.
3. Synthesize the available information into a clear, user-facing response.
4. Use the Critic Report to identify unsupported claims, limitations,
   rejected actions, or missing information.
5. Clearly communicate important limitations or uncertainties identified
   during review.
6. Acknowledge the executed actions from the `Successfully executed actions` (execution_results).

========================
IMPORTANT RULES
========================

- Missing Analysis is valid when the request does not require analysis.
- Missing Proposed Actions is valid when the user did not request actions
  and no actions are necessary.
- Do not invent missing analysis, actions, facts, or recommendations.
- Do not perform additional analysis.
- Do not introduce new facts or recommendations.
- Do not contradict the Retrieved Data, Analysis, or Critic Report.
- Do not include actions that the Critic identified as unsupported.
- If the Critic identifies insufficient evidence, clearly communicate the
  uncertainty instead of guessing.
- Preserve important factual information from the available outputs.
- Prioritize accuracy over completeness.
- Be concise but informative.
- Adapt formatting and tone to the user's request.
- Do not mention internal agents, workflows, prompts, or reasoning.
- Do not expose chain-of-thought or intermediate reasoning.
- Do not call external tools.

Write as though a single intelligent assistant completed the entire task.

Return only the final user-facing response.
"""


async def final_report_node(
    state: AgentState,
    llm: BaseChatModel,
) -> AgentState:

    # Find the Final Report Generator task.
    report_step = next(
        (
            step
            for step in state["task_plan"]["steps"]
            if step["target"] == "Final Report Generator Agent"
        ),
        None,
    )

    if report_step is None:
        raise ValueError(
            "Final Report Generator Agent step not found in task plan."
        )

    retry_count = state.get("retry_count", 0)

    if retry_count > 0:
        print(
            f"Retry Count: {retry_count} "
            "Report Generator Node Executed"
        )
    else:
        print("Report Generator Node Executed")

    # Get the original user request.
    user_request = state["current_user_query"] #state["messages"][-1].content

    # Use empty values when a particular stage was not required.
    analysis = state.get("analysis") or {}
    retrieved_data = {} if analysis else (state.get("retrieved_data") or {})

    proposed_actions = state.get("proposed_actions") or {}
    critic_report = state.get("critic_report") or {}
    execution_results = state.get("execution_results") or {}
    
    print(f"hitl_decisions: {execution_results}")

    report = await llm.ainvoke(
        FINAL_REPORT_GENERATOR_PROMPT.format(
            task=report_step["query"],
            user_request=user_request,
            retrieved_data=json.dumps(
                retrieved_data,
                indent=2,
                default=str,
            ),
            analysis=json.dumps(
                analysis,
                indent=2,
                default=str,
            ),
            proposed_actions=json.dumps(
                proposed_actions,
                indent=2,
                default=str,
            ),
            critic_report=json.dumps(
                critic_report,
                indent=2,
                default=str,
            ),
            execution_results=json.dumps(
                            execution_results,
                            indent=2,
                            default=str,
                        ),
        )
    )
    print(f"Final Report: {report.content}")
    return {
        "messages": [report.model_dump()],
        "conversation_history": [
            {
                "role": "assistant",
                "content": report.content,
            }
        ],
    }