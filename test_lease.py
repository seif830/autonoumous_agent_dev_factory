from memory.task_queue import TaskQueue
import time

def simulate_parallel_crash():
    print("--- Simulating Parallel Developer Deadlock Recovery ---")
    queue = TaskQueue()
    queue.reset_queue()

    print("1. Project Manager adding 2 tasks...")
    queue.add_tasks([
        {"id": "TASK-1", "title": "Setup DB", "status": "pending", "dependencies": []},
        {"id": "TASK-2", "title": "Build API", "status": "pending", "dependencies": ["TASK-1"]}
    ])

    print("2. Developer 1 (dev-1) claims TASK-1 with a short 2-second lease...")
    task = queue.claim_next_task(owner_id="dev-1", lease_seconds=2)
    print(f"   -> Claimed: {task['id']} by dev-1")

    print("3. Developer 2 (dev-2) attempts to claim a task...")
    task2 = queue.claim_next_task(owner_id="dev-2", lease_seconds=2)
    print(f"   -> Claimed: {task2} (Expected None because TASK-2 depends on TASK-1)")

    print("4. Developer 1 crashes before completing TASK-1! Waiting 3 seconds for lease to expire...")
    time.sleep(3)

    print("5. Developer 2 (dev-2) tries again...")
    recovered_task = queue.claim_next_task(owner_id="dev-2", lease_seconds=10)
    
    if recovered_task and recovered_task["id"] == "TASK-1":
        print(f"   -> SUCCESS! The queue autonomously recovered the deadlocked task and reassigned it to dev-2.")
    else:
        print(f"   -> FAILED! The queue did not release the expired lease.")

if __name__ == "__main__":
    simulate_parallel_crash()
