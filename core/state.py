from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    user_request: str
    goal: str
    steps: List[Dict[str, Any]]
    current_task: Dict[str, Any]

    code: Optional[str]
    qa_report: Optional[Dict[str, Any]]

    status: str
    retry_count: int
    max_retries: int

    messages: List[Dict[str, str]]
    
    # ARR Metrics Tracking
    failed_task_ids: List[str]      # Track tasks that failed at least once
    recovered_task_ids: List[str]   # Track failed tasks that eventually passed
