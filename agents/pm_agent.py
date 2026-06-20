import logging
import json
from core.state import AgentState, ProjectPlan, PlanStep
from llm.client import get_llm_client

logger = logging.getLogger("PMAgent")

def pm_node(state: AgentState) -> AgentState:
    """
    Project Manager Agent.
    Creates a detailed step-by-step project plan with assignments, status, and dependencies.
    """
    logger.info("=== PM Agent Active ===")
    
    # If plan already exists, we might be reviewing/updating it or repairing it
    if state.plan:
        current_step_id = state.plan.current_step_id
        if current_step_id:
            for step in state.plan.steps:
                if step.id == current_step_id:
                    # PM completes its own step if assigned
                    if step.assigned_to == "pm" and step.status == "in_progress":
                        logger.info(f"PM agent completing step: {step.title}")
                        step.status = "completed"
                        state.plan.current_step_id = None
                        state.add_message(
                            sender="pm_agent",
                            role="assistant",
                            content=f"Completed planning task: '{step.title}'. Specifications are updated in the project context."
                        )
            return state

    # Create new project plan
    state.add_message(
        sender="pm_agent",
        role="assistant",
        content=f"Creating specifications and development backlog for goal: '{state.goal}'"
    )

    llm = get_llm_client()
    
    # Let's try to get a structured plan from the LLM or build a standard high-quality plan
    # We will provide a robust simulation/scaffold plan if LLM is in demo mode or encounters issues
    if llm.is_mock:
        logger.info("Using high-fidelity simulated planning backlog...")
        # Simulate high-fidelity software engineering backlog based on user goal
        goal_lower = state.goal.lower()
        if "flask" in goal_lower or "api" in goal_lower:
            project_name = "FlaskAPI_Service"
            objective = "Deploy a secure, high-performance Flask API service with structured JSON endpoints and robust test coverage."
        else:
            project_name = "Autonomous_App"
            objective = f"Fulfill user goal: {state.goal}"

        steps = [
            PlanStep(
                id="step_1",
                title="Initialize codebase architecture & structure",
                description="Create core directories, main entry point, and verify base environment variables.",
                assigned_to="dev",
                dependencies=[]
            ),
            PlanStep(
                id="step_2",
                title="Implement core logic and functional modules",
                description="Write the main functional code, services, routing, and operational functions specified in the objective.",
                assigned_to="dev",
                dependencies=["step_1"]
            ),
            PlanStep(
                id="step_3",
                title="Write and run QA test suite",
                description="Implement pytest suites or verification tests, execute them, and debug any test-suite regressions.",
                assigned_to="qa",
                dependencies=["step_2"]
            ),
            PlanStep(
                id="step_4",
                title="Create containerization and DevOps deployment artifacts",
                description="Write Dockerfile, README setup guides, and setup basic execution scripts.",
                assigned_to="devops",
                dependencies=["step_3"]
            )
        ]
        
        state.plan = ProjectPlan(
            project_name=project_name,
            objective=objective,
            steps=steps
        )
    else:
        try:
            # Call actual LLM client with smart model selection (Claude Haiku for PM tasks)
            from llm.client import call_llm
            system_prompt = "You are an expert technical Project Manager. Generate a step-by-step backlog plan to implement the user's objective."
            prompt = f"Goal: {state.goal}\n\nCreate a Pydantic-compatible JSON project backlog. Use standard steps: initialize, implement core logic, test, configure DevOps."
            
            # Requesting JSON from LLM with smart model selection
            response_text = call_llm(system_prompt, prompt, agent="pm")
            data = json.loads(response_text)
            
            steps = []
            for idx, item in enumerate(data.get("steps", [])):
                steps.append(PlanStep(
                    id=item.get("id", f"step_{idx+1}"),
                    title=item.get("title", "Plan Step"),
                    description=item.get("description", ""),
                    assigned_to=item.get("assigned_to", "dev"),
                    dependencies=item.get("dependencies", [])
                ))
                
            state.plan = ProjectPlan(
                project_name=data.get("project_name", "Autonomous_Project"),
                objective=data.get("objective", state.goal),
                steps=steps
            )
        except Exception as e:
            logger.error(f"Error querying LLM, using fallback plan. Error: {e}")
            # Fallback high-quality plan
            state.plan = ProjectPlan(
                project_name="Custom_App",
                objective=state.goal,
                steps=[
                    PlanStep(id="step_1", title="Codebase structure & architecture initialization", description="Initialize folders and base configuration.", assigned_to="dev"),
                    PlanStep(id="step_2", title="Implement core application features", description="Write operational codebase modules.", assigned_to="dev", dependencies=["step_1"]),
                    PlanStep(id="step_3", title="Write automated tests & validate software functionality", description="Add unit tests and run validations.", assigned_to="qa", dependencies=["step_2"]),
                    PlanStep(id="step_4", title="Configure packaging and DevOps dockerization", description="Create Dockerfile, instructions and helper scripts.", assigned_to="devops", dependencies=["step_3"])
                ]
            )

    logger.info(f"Successfully generated backlog for '{state.plan.project_name}' containing {len(state.plan.steps)} tasks.")
    state.add_message(
        sender="pm_agent",
        role="assistant",
        content=f"Backlog initialized! Designed 4 core developmental steps. Moving execution to developer agent."
    )
    return state
