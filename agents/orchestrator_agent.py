import logging
from core.state import AgentState

logger = logging.getLogger("Orchestrator")

def orchestrator_node(state: AgentState) -> AgentState:
    """
    Orchestrator Agent Node.
    Monitors overall progress, handles step failures, and prepares the state for routing.
    """
    logger.info("=== Orchestrator Agent Active ===")
    
    # Initialize messages list if empty
    if not state.messages:
        state.add_message(
            sender="orchestrator",
            role="system",
            content=f"Starting task execution for goal: '{state.goal}'"
        )
        logger.info(f"Initialized workspace goal: {state.goal}")
        return state

    # Check if there are any errors or failures to address
    if state.errors:
        last_error = state.errors[-1]
        logger.warning(f"Orchestrator detected error: {last_error}")
        
        # Handle failures on active steps
        if state.plan and state.plan.current_step_id:
            current_step = next((s for s in state.plan.steps if s.id == state.plan.current_step_id), None)
            if current_step and current_step.status == "in_progress":
                logger.info(f"Marking step '{current_step.title}' (ID: {current_step.id}) as failed.")
                current_step.status = "failed"
                
                # Check remediation attempts
                attempts = state.remediation_attempts.get(current_step.assigned_to, 0)
                if attempts < 3:
                    logger.info(f"Retrying step '{current_step.title}' (Attempt {attempts + 1}/3)")
                    current_step.status = "pending"  # Reset to pending for retry
                    # Clear errors to allow fresh run
                    state.errors.clear()
                else:
                    logger.error(f"Step '{current_step.title}' failed after {attempts} attempts. Aborting execution.")
                    state.next_agent = "END"
                    return state

    # Assess overall state and log progress
    if state.plan:
        completed = [s.title for s in state.plan.steps if s.status == "completed"]
        pending = [s.title for s in state.plan.steps if s.status == "pending"]
        in_progress = [s.title for s in state.plan.steps if s.status == "in_progress"]
        failed = [s.title for s in state.plan.steps if s.status == "failed"]
        
        logger.info(f"--- Plan Progress ---")
        logger.info(f"Completed: {completed}")
        logger.info(f"In Progress: {in_progress}")
        logger.info(f"Pending: {pending}")
        if failed:
            logger.info(f"Failed: {failed}")
        logger.info(f"---------------------")

    return state
