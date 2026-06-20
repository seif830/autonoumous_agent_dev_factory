import logging
from core.state import AgentState
from llm.client import get_llm_client
from tools.file_tools import safe_write_workspace_file

logger = logging.getLogger("DevOpsAgent")

def devops_node(state: AgentState) -> AgentState:
    """
    DevOps Agent.
    Generates Dockerfiles, CI/CD configuration, and deployment scripts to operationalize projects.
    """
    logger.info("=== DevOps Agent Active ===")
    
    if not state.plan or not state.plan.current_step_id:
        logger.warning("No active plan step assigned to DevOps Agent.")
        return state

    current_step = next((s for s in state.plan.steps if s.id == state.plan.current_step_id), None)
    if not current_step or current_step.assigned_to != "devops":
        logger.warning(f"Active step '{state.plan.current_step_id}' is not assigned to DevOps.")
        return state

    project_dir = state.plan.project_name
    llm = get_llm_client()

    logger.info(f"Processing step: '{current_step.title}'")

    if llm.is_mock:
        logger.info("DevOps Agent: Developing deployment artifacts...")
        
        # 1. Dockerfile
        goal_lower = state.goal.lower()
        if "flask" in goal_lower or "api" in goal_lower:
            dockerfile = """# Multi-stage production Dockerfile for Flask Application
FROM python:3.11-slim as builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.11-slim as runner
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY . .

ENV PATH=/root/.local/bin:$PATH
ENV PORT=5000
EXPOSE 5000

CMD ["python", "main.py"]
"""
            dev_reqs = "flask>=3.0.0\npydantic>=2.0.0\n"
        else:
            dockerfile = """# Minimal Dockerfile for high-performance Python application
FROM python:3.11-alpine
WORKDIR /app
COPY . .
CMD ["python", "main.py"]
"""
            dev_reqs = "pydantic>=2.0.0\n"

        # Write files
        state.update_file(f"{project_dir}/Dockerfile", dockerfile)
        safe_write_workspace_file(f"{project_dir}/Dockerfile", dockerfile)
        
        state.update_file(f"{project_dir}/requirements.txt", dev_reqs)
        safe_write_workspace_file(f"{project_dir}/requirements.txt", dev_reqs)

        # 2. CI/CD Pipeline
        ci_yaml = """# GitHub Actions Continuous Integration Workflow
name: Integration & Testing Pipeline

on:
  push:
    branches: [ main, master ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout repository
      uses: actions/checkout@v3

    - name: Set up Python 3.11
      uses: actions/setup-python@v4
      with:
        python-version: "3.11"

    - name: Install Dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt

    - name: Run Unit Tests
      run: |
        python -m unittest discover -s . -p "test_suite.py"
"""
        state.update_file(f"{project_dir}/.github/workflows/ci.yml", ci_yaml)
        safe_write_workspace_file(f"{project_dir}/.github/workflows/ci.yml", ci_yaml)

        state.devops_config = {
            "docker_exposed": 5000,
            "ci_pipeline": "configured",
            "base_image": "python:3.11"
        }

        current_step.status = "completed"
        state.plan.current_step_id = None
        state.add_message(
            sender="devops_agent",
            role="assistant",
            content=f"Created Dockerfile, local requirements.txt and GitHub Action pipeline (.github/workflows/ci.yml) for {project_dir}."
        )

    else:
        # Full mode
        try:
            prompt = f"Goal: {state.goal}\nWrite Dockerfile and GitHub Action CI configuration for files: {list(state.codebase.keys())}"
            system_prompt = "You are an expert DevOps engineer. Write optimal Dockerfiles and YAML CI configuration. Return Dockerfile content ONLY."
            
            docker_content = llm.generate(prompt, system_prompt=system_prompt)
            state.update_file(f"{project_dir}/Dockerfile", docker_content)
            safe_write_workspace_file(f"{project_dir}/Dockerfile", docker_content)
            
            current_step.status = "completed"
            state.plan.current_step_id = None
            state.add_message(
                sender="devops_agent",
                role="assistant",
                content=f"Successfully generated Dockerfile for deployment."
            )
        except Exception as e:
            logger.error(f"DevOps LLM failure: {e}")
            state.log_error(f"DevOps failed to generate config: {e}")

    return state
