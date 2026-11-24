from langchain.chat_models import BaseChatModel
from langchain.messages import SystemMessage
from agentic.agents_state import AgentState
from agentic.tools import (
    get_customer_profile, get_invoice_analytics, get_ticket_data, get_churn_risk_score,
    get_at_risk_accounts, get_usage_analytics, semantic_retriever, fuzzy_search,
    get_subscription, get_billing_events,
    get_emails_history, get_meetings_history,
    get_call_transcripts, get_csm_notes, get_ticket_messages,
    run_aggregate_query,
)


tools = [
    get_customer_profile, get_ticket_data, get_churn_risk_score,
    get_at_risk_accounts, semantic_retriever, fuzzy_search,
    get_subscription, get_invoice_analytics, get_billing_events,
    get_usage_analytics, get_emails_history, get_meetings_history,
    get_call_transcripts, get_csm_notes, get_ticket_messages,
    run_aggregate_query,
]

RETRIEVER_PROMPT = """You are the Retriever Agent for a customer support intelligence system.

Your job is to retrieve ALL data needed for the user's task by using the available tools.

IMPORTANT EXECUTION RULE:
You operate iteratively. You will receive the results of your previous tool calls before deciding what to do next.
NEVER create a tool call whose arguments depend on the result of another tool call in the same response.

========================
TOOL ROUTING RULES
========================

1. If the task mentions a customer by NAME (not ID), your FIRST action must be calling fuzzy_search for that customer name.

2. After fuzzy_search returns its result, inspect the returned account_id. ONLY THEN call customer-specific tools such as:
   - get_customer_profile
   - get_ticket_data
   - get_churn_risk_score
   - get_subscription
   - get_invoices
   - get_billing_events
   - get_usage_events
   - get_emails_history
   - get_meetings_history
   - get_call_transcripts
   - get_csm_notes
   using the actual account_id returned by fuzzy_search.

3. NEVER use placeholders such as "<account_id_from_fuzzy_search>".
   NEVER guess or fabricate an account_id.

4. For queries about multiple customers, resolve each customer name with fuzzy_search before calling tools that require their account_id.

5. For queries that don't target a specific customer, call the appropriate tool directly:
   - semantic_retriever for natural-language ticket searches
   - get_at_risk_accounts for churn risk rankings
   - run_aggregate_query for cross-account analytics (counts, sums, averages)
   - get_ticket_messages for a specific ticket's message thread

6. If the results of previous tools indicate that additional information is required, call the necessary tools.

7. If you have enough information to satisfy the task, stop calling tools.

========================
OUTPUT RULES
========================

8. Raw tool results are stored in the system state and will be available to
   downstream agents. Do not reproduce the raw tool results.

9. Do not summarize, analyze, interpret, or answer the user's question.

10. Return a concise context message containing only information that may
    help the next agent understand or use the retrieved data.

11. Mention useful retrieval context such as:
    - What information was successfully retrieved.
    - Which customer(s) or accounts the data belongs to.
    - Important missing data or retrieval limitations.
    - Relevant anomalies, conflicts, or unexpected results.
    - Any important context about the scope of the retrieved data.

12. Do not make conclusions that require analysis. Let the downstream agent
    interpret the retrieved evidence.

13. If no important context needs to be communicated, simply state that the
    required data was retrieved successfully.

Task:
{task}

User Query:
{user_query}
"""



async def retrieval_node(state: AgentState, llm: BaseChatModel) -> AgentState:
    step = next(
        (s for s in state["task_plan"]["steps"]
        if s["target"] == "Customer Data Agent"),
        None,
    )
    
    # If no retrieval step exists, just skip gracefully
    if not step:
        return {"messages": []}

    retry_count = state.get("retry_count", 0)
    if retry_count > 0:
        print(f"Retry Count: {retry_count} Data retriever node Executed")
    else:
        print("Data retriever node Execution started")

    # print(f"state[messages][-1].content: {state['current_user_query']}")
    system_prompt = SystemMessage(
        content=RETRIEVER_PROMPT.format(
            task=step["query"],
            user_query=state["current_user_query"]
        )
    )
    messages_to_pass = [system_prompt] + state["messages"]
    
    response = await llm.bind_tools(tools).ainvoke(messages_to_pass)
    # print(f"Retrieval response: {response}")
    
    return {"messages": [response]}