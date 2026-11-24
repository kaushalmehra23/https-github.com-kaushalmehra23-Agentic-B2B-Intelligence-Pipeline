from agentic.agents_state import AgentState
from langgraph.types import interrupt

from backend.utils.mail import send_email
from backend.services.controller import update_ticket
from db_scripts.db_connect import SessionLocal

async def human_approval_node(state: AgentState):

    actions = state["proposed_actions"].get("actions")
    reviews = state["critic_report"].get("action_reviews")

    action_by_index = {
            action.get("action_index"): action
            for action in actions
        }
    
    review_by_index = {
        review.get("action_index"): review
        for review in reviews
        if review.get("approved")
    }
    
    
    actions_for_review = []
    for action_index, review in review_by_index.items():
        action = action_by_index.get(action_index)
        actions_for_review.append({
            "action": action,
            "critic_approved": review.get("approved"),
            "critic_reasoning": review.get("reasoning"),
        })

    decisions = interrupt({
        "type": "action_approval",
        "actions": actions_for_review,
    })

    execution_results = []
    
    # Process the list of decisions
    for decision_model in decisions:
        # Convert the Pydantic model to a dictionary
        decision = decision_model.model_dump() if hasattr(decision_model, "model_dump") else decision_model
        
        action_idx = decision.get("action_index")
        decision_type = decision.get("type")
        
        if decision_type == "reject":
            continue
            
        # Get the original action
        action_to_execute = action_by_index.get(action_idx)
        
        # If the user edited it, override the original fields with their changes
        if decision_type == "edit" and decision.get("changes"):
            action_to_execute.update(decision["changes"])
            
        # ==========================================
        # 🚀 EXECUTE THE ACTION HERE
        # ==========================================
        action_type = action_to_execute.get("action_type")
        
        if action_type == "draft_email":
            await send_email(action_to_execute)
            execution_results.append(f"Successfully sent email to {action_to_execute['to_email']}")
            
        elif action_type == "update_ticket":
            with SessionLocal() as db:
                success = update_ticket(
                    ticket_id=action_to_execute.get("ticket_id"),
                    new_status=action_to_execute.get("new_status"),
                    internal_note=action_to_execute.get("internal_note"),
                    db=db
                )
            if success:
                execution_results.append(f"Successfully updated ticket {action_to_execute['ticket_id']}")
            else:
                execution_results.append(f"Failed to update ticket {action_to_execute['ticket_id']}")
            
    # Convert decisions to dicts for state
    hitl_decisions_state = [d.model_dump() if hasattr(d, "model_dump") else d for d in decisions]
    
    return {
        "execution_results": execution_results,
        "hitl_decisions": hitl_decisions_state
    }