import sqlite3
import json
import os
from datetime import datetime

class SharedMemory:
    def __init__(self, db_path="memory/shared_memory.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Architectural Memory: High-level design, tech stack, rules
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS architectural_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT
                )
            ''')
            
            # Error Memory: Past failures to learn from
            # Includes occurrences and confidence score for weighted context
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS error_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    error_summary TEXT NOT NULL,
                    resolution TEXT,
                    occurrences INTEGER DEFAULT 1,
                    confidence REAL DEFAULT 0.5,
                    created_at TEXT,
                    updated_at TEXT
                )
            ''')
            
            # Implementation Memory: Components built, API endpoints, etc.
            # Includes ownership and dependencies for parallel multi-agent tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS implementation_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    component_name TEXT NOT NULL,
                    details TEXT NOT NULL,
                    owner TEXT,
                    developers TEXT,
                    dependencies TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
            ''')
            conn.commit()

    # --- Architectural Memory ---
    def add_architecture_decision(self, topic: str, content: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO architectural_memory (topic, content, created_at) VALUES (?, ?, ?)",
                (topic, content, datetime.now().isoformat())
            )
            conn.commit()

    def get_architectural_context(self) -> str:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT topic, content FROM architectural_memory ORDER BY created_at ASC")
            rows = cursor.fetchall()
            
            if not rows:
                return "No architectural constraints defined yet."
            
            context = "=== ARCHITECTURAL CONTEXT ===\n"
            for topic, content in rows:
                context += f"- {topic}: {content}\n"
            return context

    # --- Error Memory ---
    def log_error(self, task_id: str, error_summary: str, resolution: str = ""):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Basic deduplication logic based on task_id or exact error_summary
            # In a robust system, we would use semantic similarity. We normalize the string to deduplicate.
            normalized_summary = error_summary.lower().strip()
            
            # Look for an existing error that is similar
            cursor.execute("SELECT id, occurrences, confidence, error_summary FROM error_memory")
            all_errors = cursor.fetchall()
            
            matched_id = None
            occ = 0
            conf = 0.0
            
            # Simple heuristic deduplication: if 70% of words overlap, it's the same error
            query_words = set(normalized_summary.split())
            for err_id, err_occ, err_conf, err_sum in all_errors:
                err_words = set(err_sum.lower().split())
                if len(query_words) > 0 and len(err_words) > 0:
                    overlap = len(query_words.intersection(err_words)) / max(len(query_words), len(err_words))
                    if overlap > 0.7:
                        matched_id = err_id
                        occ = err_occ
                        conf = err_conf
                        break
            
            now = datetime.now().isoformat()
            
            if matched_id:
                new_occ = occ + 1
                # Increase confidence logarithmically as occurrences increase
                new_conf = min(0.99, conf + (0.5 / new_occ))
                cursor.execute(
                    "UPDATE error_memory SET occurrences = ?, confidence = ?, updated_at = ? WHERE id = ?",
                    (new_occ, new_conf, now, matched_id)
                )
            else:
                cursor.execute(
                    "INSERT INTO error_memory (task_id, error_summary, resolution, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (task_id, error_summary, resolution, now, now)
                )
            conn.commit()

    def get_error_context(self, limit: int = 5, query: str = "") -> str:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Automatic Pruning: Delete errors with low confidence (<0.2) that haven't occurred more than once
            cursor.execute("DELETE FROM error_memory WHERE occurrences = 1 AND confidence < 0.2")
            conn.commit()
            
            # Expiration Policy: Only load highest confidence errors that are relevant, capped tightly to prevent poisoning.
            if query:
                keywords = [word for word in query.split() if len(word) > 4]
                if keywords:
                    like_clauses = " OR ".join(["error_summary LIKE ?"] * len(keywords))
                    params = [f"%{k}%" for k in keywords] + [limit]
                    sql = f"SELECT error_summary, resolution, confidence, occurrences FROM error_memory WHERE ({like_clauses}) ORDER BY confidence DESC LIMIT ?"
                    cursor.execute(sql, tuple(params))
                else:
                    cursor.execute("SELECT error_summary, resolution, confidence, occurrences FROM error_memory ORDER BY confidence DESC LIMIT ?", (limit,))
            else:
                cursor.execute("SELECT error_summary, resolution, confidence, occurrences FROM error_memory ORDER BY confidence DESC LIMIT ?", (limit,))
                
            rows = cursor.fetchall()
            if not rows:
                return ""
            
            context = "=== PREVIOUS ERRORS TO AVOID ===\n"
            for error_summary, resolution, confidence, occurrences in rows:
                context += f"- [Conf: {confidence:.2f} | Occurred {occurrences}x]: {error_summary}\n"
                if resolution:
                    context += f"  Resolution: {resolution}\n"
            return context

    # --- Implementation Memory ---
    def log_implementation(self, component_name: str, details: str, owner: str = "dev_1", developers: list | None = None, dependencies: list | None = None):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            developers_str = json.dumps(developers if developers is not None else [])
            deps_str = json.dumps(dependencies if dependencies is not None else [])
            
            # Upsert implementation (Expiration Policy: Overwrite with latest successful version)
            cursor.execute("SELECT id FROM implementation_memory WHERE component_name = ?", (component_name,))
            row = cursor.fetchone()
            
            if row:
                cursor.execute(
                    "UPDATE implementation_memory SET details=?, owner=?, developers=?, dependencies=?, updated_at=? WHERE id=?",
                    (details, owner, developers_str, deps_str, now, row[0])
                )
            else:
                cursor.execute(
                    "INSERT INTO implementation_memory (component_name, details, owner, developers, dependencies, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (component_name, details, owner, developers_str, deps_str, now, now)
                )
            conn.commit()

    def get_implementation_context(self, query: str = "") -> str:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Simple keyword retrieval
            if query:
                keywords = [word for word in query.split() if len(word) > 4]
                like_clauses = " OR ".join(["component_name LIKE ? OR details LIKE ?"] * len(keywords))
                
                params = []
                for k in keywords:
                    params.extend([f"%{k}%", f"%{k}%"])
                    
                sql = f"SELECT component_name, details, owner, dependencies FROM implementation_memory WHERE {like_clauses} ORDER BY updated_at DESC" if keywords else "SELECT component_name, details, owner, dependencies FROM implementation_memory ORDER BY updated_at DESC"
                cursor.execute(sql, tuple(params))
            else:
                cursor.execute("SELECT component_name, details, owner, dependencies FROM implementation_memory ORDER BY updated_at DESC")
                
            rows = cursor.fetchall()
            
            if not rows:
                return "No components implemented yet."
            
            context = "=== EXISTING IMPLEMENTATIONS ===\n"
            for name, details, owner, deps in rows:
                context += f"- Component: {name} (Owner: {owner})\n  Details: {details}\n"
            return context
            
    def get_full_context(self, task_query: str = "") -> str:
        """Helper to get a combined string of all active memory for prompt injection, filtered by relevance."""
        parts = []
        arch = self.get_architectural_context()
        if "No architectural" not in arch:
            parts.append(arch)
            
        impl = self.get_implementation_context(query=task_query)
        if "No components" not in impl:
            parts.append(impl)
            
        errs = self.get_error_context(limit=10, query=task_query)
        if errs:
            parts.append(errs)
            
        return "\n\n".join(parts)
        
    def reset_memory(self):
        """Clear all memory (useful for starting a new benchmark)."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM architectural_memory")
            cursor.execute("DELETE FROM error_memory")
            cursor.execute("DELETE FROM implementation_memory")
            conn.commit()
