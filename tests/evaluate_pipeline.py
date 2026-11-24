import asyncio
import json
import os
from langchain_core.messages import HumanMessage, ToolMessage
from agentic.llms_for_agents import LLMsForAgents
from agentic.agents.orchestrator import orchestrator_node
from agentic.agents.retriever import retrieval_node

async def evaluate():
    print("Loading golden dataset...")
    with open("data/evaluation_golden_dataset.json", "r") as f:
        dataset = json.load(f)

    print("Initializing LLMs...")
    llms = LLMsForAgents()
    planner_llm = llms.planner_llm
    retriever_llm = llms.retriever_llm

    total_queries = len(dataset)
    correct_trajectories = 0
    correct_tools = 0

    print(f"Starting evaluation of {total_queries} queries...\n")

    for i, item in enumerate(dataset):
        query = item["query"]
        expected_trajectory = item["expected_trajectory"]
        expected_tools = set(item["expected_tools"])
        
        print(f"--- Query {i+1}/{total_queries} ---")
        print(f"Q: {query}")

        # ==========================================
        # 1. EVALUATE ORCHESTRATOR (ROUTING)
        # ==========================================
        initial_state = {"messages": [HumanMessage(content=query)]}
        orch_update = None
        
        # Retry logic for Groq's intermittent tool name hallucination (400 error)
        for attempt in range(3):
            try:
                orch_update = await orchestrator_node(initial_state, planner_llm)
                break
            except Exception as e:
                if attempt == 2:
                    print(f"Error in orchestrator after 3 attempts: {e}")
                else:
                    print(f"Orchestrator error (retrying): {e}")
                    
        if not orch_update:
            continue
            
        # MANUALLY MERGE STATE (LangGraph usually does this for us)
        state = {**initial_state, **orch_update}
        
        skip_analysis = state.get("skip_analysis")
        needs_action = state.get("needs_action")

        # Reconstruct actual trajectory based on graph routing logic
        actual_trajectory = ["orchestrator", "customer_data_retriever", "tools", "collect_tool_result"]
        if skip_analysis:
            actual_trajectory.append("final_report_node")
        else:
            actual_trajectory.append("analyst")
            if needs_action:
                actual_trajectory.extend(["action_planner", "critic", "hitl_node", "final_report_node"])
            else:
                actual_trajectory.extend(["critic", "final_report_node"])
        
        traj_match = actual_trajectory == expected_trajectory
        if traj_match:
            correct_trajectories += 1
            print("✅ Trajectory Match")
        else:
            print(f"❌ Trajectory MISMATCH\n   Expected: {expected_trajectory}\n   Actual:   {actual_trajectory}")
        print(f"📈Trajectory Accuracy till test case {i+1}: {correct_trajectories/(i+1)}")

        # ==========================================
        # 2. EVALUATE RETRIEVER (TOOL SELECTION)
        # ==========================================
        actual_tools = set()
        current_state = state
        max_iterations = 3 # To handle multi-step tool calls like fuzzy_search -> get_profile
        
        for _ in range(max_iterations):
            try:
                retriever_result = await retrieval_node(current_state, retriever_llm)
            except Exception as e:
                print(f"Error in retriever: {e}")
                break
                
            if not retriever_result or not retriever_result.get("messages"):
                break
                
            last_message = retriever_result["messages"][-1]
            current_state["messages"].append(last_message)
            
            if hasattr(last_message, "tool_calls") and last_message.tool_calls:
                new_tools = [tc["name"] for tc in last_message.tool_calls]
                actual_tools.update(new_tools)
                
                # Mock tool responses so the LLM doesn't get blocked
                for tc in last_message.tool_calls:
                    name = tc["name"]
                    if name == "fuzzy_search":
                        mock_response = '{"account_id": "mock_id_123"}'
                    elif name == "get_at_risk_accounts":
                        mock_response = '{"at_risk_accounts": [{"account_id": "mock_id_1"}, {"account_id": "mock_id_2"}]}'
                    elif name == "semantic_retriever":
                        mock_response = '{"tickets": [{"account_id": "mock_id_1", "ticket_id": "TKT-123"}]}'
                    elif name in ["get_ticket_data", "get_ticket_messages"]:
                        mock_response = '{"ticket_id": "TKT-123", "account_id": "mock_id_1", "messages": []}'
                    elif name == "get_churn_risk_score":
                        mock_response = '{"risk_score": 85, "risk_tier": "critical"}'
                    else:
                        mock_response = '{"status": "success", "data": "mocked"}'
                        
                    tool_msg = ToolMessage(
                        name=name,
                        tool_call_id=tc["id"],
                        content=mock_response
                    )
                    current_state["messages"].append(tool_msg)
            else:
                break # LLM is done generating tool calls
                
        # Evaluate Tool Selection (Did it at least pick the expected tools?)
        tools_match = expected_tools.issubset(actual_tools)
        if tools_match:
            correct_tools += 1
            print("✅ Tool Selection Match")
        else:
            print(f"❌ Tools MISMATCH\n   Expected: {expected_tools}\n   Actual:   {actual_tools}")
            
        print(f"📈Tool Selection Accuracy till test case {i+1}: {correct_tools/(i+1)}")
            
        print("-" * 40)

    print("\n" + "=" * 40)
    print("🎯 EVALUATION RESULTS")
    print("=" * 40)
    print(f"Trajectory Accuracy:        {correct_trajectories}/{total_queries} ({(correct_trajectories/total_queries)*100:.2f}%)")
    print(f"Tool Selection Accuracy:    {correct_tools}/{total_queries} ({(correct_tools/total_queries)*100:.2f}%)")
    print("=" * 40)

if __name__ == "__main__":
    asyncio.run(evaluate())
