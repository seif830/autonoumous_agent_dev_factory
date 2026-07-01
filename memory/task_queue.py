import sqlite3
import json
import os
from datetime import datetime
import uuid

class TaskQueue:
    def __init__(self, db_path="memory/tasks.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL,
                    priority INTEGER DEFAULT 1,
                    owner TEXT,
                    lease_until TEXT,
                    dependencies TEXT,
                    acceptance_criteria TEXT,
                    qa_feedback TEXT,
                    retry_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT
                )
            ''')
            conn.commit()

    def add_tasks(self, tasks_data):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            
            for task in tasks_data:
                task_id = task.get("id", f"TASK-{str(uuid.uuid4())[:8].upper()}")
                cursor.execute('''
                    INSERT OR REPLACE INTO tasks 
                    (id, title, description, status, priority, owner, lease_until, dependencies, acceptance_criteria, qa_feedback, retry_count, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    task_id,
                    task.get("title", "Untitled Task"),
                    task.get("description", ""),
                    task.get("status", "pending"),
                    task.get("priority", 1),
                    task.get("owner", None),
                    None,
                    json.dumps(task.get("dependencies", [])),
                    json.dumps(task.get("acceptance_criteria", [])),
                    json.dumps(task.get("qa_feedback", [])),
                    task.get("retry_count", 0),
                    task.get("created_at", now),
                    now
                ))
            conn.commit()

    def _release_expired_leases(self, cursor):
        """Release tasks where lease_until has passed"""
        now = datetime.now().isoformat()
        cursor.execute("UPDATE tasks SET status='pending', owner=NULL, lease_until=NULL WHERE status='in_progress' AND lease_until < ?", (now,))

    def claim_next_task(self, owner_id="dev-1", lease_seconds=300):
        """Atomically find the highest priority pending task with resolved dependencies and assign it a lease"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # First, release any expired leases
            self._release_expired_leases(cursor)
            
            # Fetch all tasks to resolve dependencies
            cursor.execute("SELECT id, dependencies, status FROM tasks")
            all_tasks = cursor.fetchall()
            
            # Map of task ID to status
            status_map = {row[0]: row[2] for row in all_tasks}
            
            # Find eligible tasks
            cursor.execute("SELECT id, title, description, dependencies, acceptance_criteria, qa_feedback, retry_count FROM tasks WHERE status='pending' ORDER BY priority DESC, created_at ASC")
            pending_tasks = cursor.fetchall()
            
            for row in pending_tasks:
                task_id, title, description, deps_json, ac_json, qa_json, retry_count = row
                deps = json.loads(deps_json)
                
                # Check if all dependencies are completed
                deps_met = all(status_map.get(d) == "completed" for d in deps)
                
                if deps_met:
                    # Claim the task
                    import time
                    now = datetime.now().isoformat()
                    # Calculate lease expiration
                    lease_until = datetime.fromtimestamp(time.time() + lease_seconds).isoformat()
                    
                    cursor.execute("UPDATE tasks SET status='in_progress', owner=?, lease_until=?, updated_at=? WHERE id=?", (owner_id, lease_until, now, task_id))
                    conn.commit()
                    
                    return {
                        "id": task_id,
                        "title": title,
                        "description": description,
                        "dependencies": deps,
                        "acceptance_criteria": json.loads(ac_json),
                        "qa_feedback": json.loads(qa_json),
                        "retry_count": retry_count
                    }
            return None

    def heartbeat(self, task_id, lease_seconds=300):
        """Extend the lease for a task currently being worked on"""
        with sqlite3.connect(self.db_path) as conn:
            import time
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            lease_until = datetime.fromtimestamp(time.time() + lease_seconds).isoformat()
            cursor.execute("UPDATE tasks SET lease_until=?, updated_at=? WHERE id=? AND status='in_progress'", (lease_until, now, task_id))
            conn.commit()

    def update_task_status(self, task_id, status, qa_feedback=None):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            
            if qa_feedback is not None:
                cursor.execute("SELECT qa_feedback FROM tasks WHERE id=?", (task_id,))
                row = cursor.fetchone()
                current_feedback = json.loads(row[0]) if row and row[0] else []
                current_feedback.append(qa_feedback)
                
                cursor.execute("UPDATE tasks SET status=?, updated_at=?, qa_feedback=? WHERE id=?", 
                               (status, now, json.dumps(current_feedback), task_id))
            else:
                cursor.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (status, now, task_id))
            conn.commit()

    def get_all_tasks(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tasks")
            return [dict(row) for row in cursor.fetchall()]
    
    def reset_queue(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks")
            conn.commit()
