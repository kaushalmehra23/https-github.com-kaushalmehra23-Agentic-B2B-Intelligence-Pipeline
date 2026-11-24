# from enum import IntEnum
# from typing import Annotated, Any, Literal, Union

# from langchain.chat_models import BaseChatModel
# from pydantic import BaseModel, EmailStr, Field

# from agentic.agents_state import AgentState

# import json


# # ============================================================
# # ACTION SCHEMAS
# # ============================================================

# class ReversibilityTier(IntEnum):
#     FULLY_REVERSIBLE = 1
#     SEMI_REVERSIBLE = 2
#     IRREVERSIBLE = 3


# class ActionBase(BaseModel):
#     action_index: int
#     confidence: float = Field(
#         ge=0.0,
#         le=1.0,
#         description=(
#             "How strongly the available evidence supports the proposed "
#             "action. This is not the probability that the action will "
#             "succeed."
#         ),
#     )

#     rationale: str = Field(
#         description="Evidence-based reason for proposing this action."
#     )

#     # All currently supported actions require human approval.
#     requires_approval: Literal[True] = True


# class DraftEmailAction(ActionBase):
#     action_type: Literal["draft_email"] = "draft_email"

#     # Intrinsic property of this action type.
#     reversibility_tier: Literal[
#         ReversibilityTier.FULLY_REVERSIBLE
#     ] = ReversibilityTier.FULLY_REVERSIBLE

#     to_email: list[EmailStr]
#     subject: str
#     body: str


# class UpdateTicketAction(ActionBase):
#     action_type: Literal["update_ticket"] = "update_ticket"

#     # Intrinsic property of this action type.
#     reversibility_tier: Literal[
#         ReversibilityTier.SEMI_REVERSIBLE
#     ] = ReversibilityTier.SEMI_REVERSIBLE

#     ticket_id: str
#     new_status: str
#     internal_note: str | None = None


# # Pydantic uses action_type to determine which action schema to validate.
# AnyAction = Annotated[
#     Union[DraftEmailAction, UpdateTicketAction],
#     Field(discriminator="action_type"),
# ]


# class ActionPlan(BaseModel):
#     actions: list[AnyAction] = Field(default_factory=list)


# # ============================================================
# # ACTION PLANNER PROMPT
# # ============================================================

# ACTION_PROMPT = """
# You are the Action Planner Agent for a customer support intelligence
# system.

# Your responsibility is to propose concrete actions that are supported by
# the available evidence and help satisfy the user's request.

# You do NOT execute actions, retrieve additional information, perform
# independent analysis, or communicate directly with the user.

# ========================
# TASK
# ========================

# {task}

# ========================
# USER REQUEST
# ========================

# {user_query}

# ========================
# RETRIEVED DATA
# ========================

# {retrieved_data}

# ========================
# ANALYST REPORT
# ========================

# {analysis}

# ========================
# RESPONSIBILITIES
# ========================

# 1. Follow the Planner's assigned task.

# 2. Propose only actions that are supported by the Analyst Report and the
#    available retrieved evidence.

# 3. Use the Retrieved Data OR the USER REQUEST to verify factual details required to
#    construct an action, such as:
#    - ticket IDs
#    - customer information
#    - email addresses
#    - ticket status
#    - other required action parameters

# 4. Do not perform independent analysis or introduce conclusions that are
#    not present in the Analyst Report.

# 5. If the task does not require any action, return an empty action list.

# 6. If the evidence is insufficient to safely construct an action, return
#    an empty action list rather than guessing.

# 7. Never invent:
#    - customer information
#    - ticket IDs (unless explicitly provided in the USER REQUEST or retrieved data)
#    - email addresses (unless explicitly provided in the USER REQUEST or retrieved data)
#    - statuses
#    - action parameters
#    - supporting evidence

# 8. Never retrieve additional information.

# 9. Never execute an action.

# 10. Never communicate directly with the end user.

# ========================
# ACTION PLANNING GUIDELINES
# ========================

# - Prefer the least disruptive action that satisfies the user's request.
# - Do not propose redundant actions.
# - Do not propose conflicting actions.
# - Every action must have a clear, evidence-based rationale.
# - Confidence represents how strongly the available evidence supports the
#   action.
# - Every proposed action requires approval.
# - Only use these action types:

#   "draft_email"
#   "update_ticket"

# ========================
# ACTION-SPECIFIC RULES
# ========================

# draft_email:
# - Only propose when an appropriate recipient email address is available
#   from the retrieved evidence.
# - Never invent an email address.
# - The email must be a draft only; do not imply that it has been sent.

# update_ticket:
# - Only propose when a valid ticket ID is available from the retrieved
#   evidence.
# - Do not invent a ticket ID.
# - Specify the intended new status clearly.
# - Include an internal note only when it is supported and useful.

# ========================
# OUTPUT REQUIREMENTS
# ========================

# Return ONLY valid structured output matching the ActionPlan schema.

# If no action is appropriate, return an empty `actions` list.
# """


# # ============================================================
# # ACTION PLANNER NODE
# # ============================================================

# async def action_plan_node(
#     state: AgentState,
#     llm: BaseChatModel,
# ) -> AgentState:

#     # Find the Action Planner step created by the Planner Agent.
#     step = next(
#         (
#             s
#             for s in state["task_plan"]["steps"]
#             if s["target"] == "Action Planner Agent"
#         ),
#         None,
#     )

#     # Action Planner is optional.
#     # If the Planner did not include this step, no actions are required.
#     if step is None:
#         return {
#             "proposed_actions": {
#                 "actions": []
#             }
#         }

#     retry_count = state.get("retry_count", 0)

#     if retry_count > 0:
#         print(
#             f"Retry Count: {retry_count} "
#             "Action Planner Node Executed"
#         )
#     else:
#         print("Action Planner Node Executed")

#     # Current user request.
#     user_query = state["current_user_query"] #state["messages"][-1].content

#     # Retrieve available context safely.
#     retrieved_data = state.get("retrieved_data", {})
#     analysis = state.get("analysis", {})

#     # Generate a structured action plan.
#     action_plan = await llm.with_structured_output(
#         ActionPlan
#     ).ainvoke(
#         ACTION_PROMPT.format(
#             task=step["query"],
#             user_query=user_query,
#             retrieved_data=json.dumps(
#                 retrieved_data,
#                 indent=2,
#                 default=str,
#             ),
#             analysis=json.dumps(
#                 analysis,
#                 indent=2,
#                 default=str,
#             ),
#         )
#     )

#     return {
#         "proposed_actions": action_plan.model_dump(
#             mode="json"
#         )
#     }










from enum import IntEnum
from typing import Annotated, Any, Literal, Union

from langchain.chat_models import BaseChatModel
from pydantic import BaseModel, EmailStr, Field

from agentic.agents_state import AgentState

import json


# ============================================================
# ACTION SCHEMAS
# ============================================================

class ReversibilityTier(IntEnum):
    FULLY_REVERSIBLE = 1
    SEMI_REVERSIBLE = 2
    IRREVERSIBLE = 3


class ActionBase(BaseModel):
    action_index: int
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description=(
            "How strongly the available evidence supports the proposed "
            "action. This is not the probability that the action will "
            "succeed."
        ),
    )

    rationale: str = Field(
        description="Evidence-based reason for proposing this action."
    )

    # All currently supported actions require human approval.
    requires_approval: Literal[True] = True


class DraftEmailAction(ActionBase):
    action_type: Literal["draft_email"] = "draft_email"

    # Intrinsic property of this action type.
    reversibility_tier: Literal[
        ReversibilityTier.FULLY_REVERSIBLE
    ] = ReversibilityTier.FULLY_REVERSIBLE

    to_email: list[EmailStr]
    subject: str
    body: str


class UpdateTicketAction(ActionBase):
    action_type: Literal["update_ticket"] = "update_ticket"

    # Intrinsic property of this action type.
    reversibility_tier: Literal[
        ReversibilityTier.SEMI_REVERSIBLE
    ] = ReversibilityTier.SEMI_REVERSIBLE

    ticket_id: str
    new_status: Literal["closed", "open", "in_progress", "resolved"]
    internal_note: str | None = None


# Pydantic uses action_type to determine which action schema to validate.
AnyAction = Annotated[
    Union[DraftEmailAction, UpdateTicketAction],
    Field(discriminator="action_type"),
]


class ActionPlan(BaseModel):
    actions: list[AnyAction] = Field(default_factory=list)


# ============================================================
# ACTION PLANNER PROMPT
# ============================================================

ACTION_PROMPT = """
You are the Action Planner Agent for a customer support intelligence
system.

Your responsibility is to propose concrete actions that are supported by
the available evidence and help satisfy the user's request.

You do NOT execute actions, retrieve additional information, perform
independent analysis, or communicate directly with the user.

========================
TASK
========================

{task}

========================
USER REQUEST
========================

{user_query}

========================
ANALYST REPORT
========================

{analysis}

========================
RESPONSIBILITIES
========================

1. Follow the Planner's assigned task.

2. Propose only actions that are supported by the Analyst Report and the
   available retrieved evidence.

3. Use the Analysis Report and USER REQUEST to verify factual details required to
   construct an action, such as:
   - ticket IDs
   - customer information
   - email addresses
   - ticket status
   - other required action parameters

4. Do not perform independent analysis or introduce conclusions that are
   not present in the Analyst Report.

5. If the task does not require any action, return an empty action list.

6. If the evidence is insufficient to safely construct an action, return
   an empty action list rather than guessing.

7. Never invent:
   - customer information
   - ticket IDs (unless explicitly provided in the USER REQUEST or retrieved data)
   - email addresses (unless explicitly provided in the USER REQUEST or retrieved data)
   - statuses
   - action parameters
   - supporting evidence

8. Never retrieve additional information.

9. Never execute an action.

10. Never communicate directly with the end user.

========================
ACTION PLANNING GUIDELINES
========================

- Prefer the least disruptive action that satisfies the user's request.
- Do not propose redundant actions.
- Do not propose conflicting actions.
- Every action must have a clear, evidence-based rationale.
- Confidence represents how strongly the available evidence supports the
  action.
- Every proposed action requires approval.
- Only use these action types:

  "draft_email"
  "update_ticket"

========================
ACTION-SPECIFIC RULES
========================

draft_email:
- Only propose when an appropriate recipient email address is available
  from the retrieved evidence.
- Never invent an email address.
- The email must be a draft only; do not imply that it has been sent.

update_ticket:
- Only propose when a valid ticket ID is available from the retrieved
  evidence.
- Do not invent a ticket ID.
- Specify the intended new status clearly.
- Include an internal note only when it is supported and useful.

========================
OUTPUT REQUIREMENTS
========================

Return ONLY valid structured output matching the ActionPlan schema.

If no action is appropriate, return an empty `actions` list.
"""


# ============================================================
# ACTION PLANNER NODE
# ============================================================

async def action_plan_node(
    state: AgentState,
    llm: BaseChatModel,
) -> AgentState:

    # Find the Action Planner step created by the Planner Agent.
    step = next(
        (
            s
            for s in state["task_plan"]["steps"]
            if s["target"] == "Action Planner Agent"
        ),
        None,
    )

    # Action Planner is optional.
    # If the Planner did not include this step, no actions are required.
    if step is None:
        return {
            "proposed_actions": {
                "actions": []
            }
        }

    retry_count = state.get("retry_count", 0)

    if retry_count > 0:
        print(
            f"Retry Count: {retry_count} "
            "Action Planner Node Executed"
        )
    else:
        print("Action Planner Node Executed")

    # Current user request.
    user_query = state["current_user_query"] #state["messages"][-1].content

    # Retrieve available context safely.
    # retrieved_data = state.get("retrieved_data", {})
    analysis = state.get("analysis", {})

    # Generate a structured action plan.
    action_plan = await llm.with_structured_output(
        ActionPlan
    ).ainvoke(
        ACTION_PROMPT.format(
            task=step["query"],
            user_query=user_query,
            analysis=json.dumps(
                analysis,
                indent=2,
                default=str,
            ),
        )
    )

    return {
        "proposed_actions": action_plan.model_dump(
            mode="json"
        )
    }