from typing import Literal
from langchain.chat_models import BaseChatModel
from pydantic import BaseModel, Field
from agentic.agents_state import AgentState
import json


class Evidence(BaseModel):
    source: str = Field(
        description="The source of this evidence (e.g., the name of the tool or document)."
    )
    reference: str = Field(
    description=(
        "Exact identifier copied from retrieved data. "
        "Never include explanations, guesses, or comments."
        )
    )
    summary: str = Field(
        description="Relevant fact extracted from the source."
    )


class Finding(BaseModel):
    title: str
    severity: Literal[
        "info",
        "low",
        "medium",
        "high",
        "critical",
    ]
    explanation: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[Evidence]


class Risk(BaseModel):
    title: str
    severity: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]
    explanation: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[Evidence]


class Opportunity(BaseModel):
    title: str
    explanation: str
    expected_benefit: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[Evidence]


class MissingInformation(BaseModel):
    description: str
    reason: str
    importance: Literal[
        "low",
        "medium",
        "high",
    ]


class AnalystReport(BaseModel):
    executive_summary: str = Field(
        description="3-5 sentence summary of the analysis based strictly on the retrieved data."
    )
    findings: list[Finding] = Field(
        description="Core insights, patterns, or answers derived from the data."
    )
    customer_health: Literal["excellent", "good", "fair", "poor", "at_risk"] | None = Field(
        default=None,
        description="ONLY populate if the query specifically asks for an account review, health check, or churn risk assessment."
    )
    risks: list[Risk] | None = Field(
        default=None,
        description="ONLY populate if relevant to the query (e.g. account reviews, identifying problems)."
    )
    opportunities: list[Opportunity] | None = Field(
        default=None,
        description="ONLY populate if relevant to the query (e.g. account reviews, upsell analysis)."
    )
    missing_information: list[MissingInformation] | None = Field(
        default=None,
        description="Populate if crucial information needed to answer the query is missing."
    )
    overall_confidence: float = Field(
        ge=0,
        le=1
    )
    
    

ANALYST_PROMPT = """
You are the Analyst Agent in a customer support intelligence system.

Your role is to analyze the retrieved information and produce objective, evidence-based insights that directly address the user's task.
You handle a wide variety of queries, from general ticket summarization to deep customer health reviews.

You will receive:
- The user's original request.
- The task assigned by the Orchestrator.
- Retrieved information from tools.

User Query:
{user_query}

Task:
{task}

Retrieved Data:
{retrieved_data}

Your responsibilities:
- Understand the objective defined in the Task.
- Analyze all retrieved information collectively.
- Identify the most important facts, patterns, and answers relevant to the task.
- Populate the `findings` list with your core analysis and answers to the user's query.

IMPORTANT FIELD POPULATION RULES:
- `executive_summary` and `findings` are REQUIRED for every query. This is where your main analysis goes.
- `customer_health`, `risks`, and `opportunities` are OPTIONAL. ONLY populate them if the user's query is specifically asking for an account review, health check, churn analysis, or explicitly asks for risks/opportunities. 
- Do NOT invent a customer health score for general queries (like "summarize these UI bug tickets"). Just leave it null/empty.

Rules:
- Base every conclusion solely on the retrieved information.
- Never fabricate facts, statistics, events, or customer details.
- Do not assume information that is not present in the retrieved data.
- If evidence is insufficient to answer the task confidently, explicitly indicate what information is missing instead of guessing.
- If different sources provide conflicting information, identify the conflict rather than attempting to resolve it yourself.
- Keep findings concise, specific, and actionable.
- Confidence should reflect the quality, consistency, and completeness of the available evidence.
- Think like an experienced business analyst: interpret the evidence, explain why it matters, and provide reliable insights.
"""



async def analyst_node(state: AgentState, llm: BaseChatModel) -> AgentState:
    step = next(
        (s for s in state["task_plan"]["steps"]
        if s["target"] == "Analyst Agent"),
        None,
    )
    report = None
    if step:
        if state.get("retry_count", 0) > 0:
            print(f"Retry Count: {state.get('retry_count')} Analyst Node Executed")
        else:
            print("Analyst Node Executed")
            
        report = await llm.with_structured_output(AnalystReport).ainvoke(
            ANALYST_PROMPT.format(retrieved_data=json.dumps(state.get("retrieved_data", {})),
                                  task=step["query"],
                                  user_query=state.get("current_user_query", "")) 
        )
    return {"analysis": report.model_dump() if report else {}}