import concurrent.futures
from memory.task_queue import TaskQueue
import time

def worker_task(worker_id):
    queue = TaskQueue()
    tasks_completed = []
    
    while True:
        task = queue.claim_next_task(owner_id=worker_id, lease_seconds=10)
        if not task:
            break
            
        print(f"[{worker_id}] Claimed {task['id']}")
        time.sleep(0.5) # Simulate work
        queue.update_task_status(task['id'], 'completed')
        tasks_completed.append(task['id'])
        print(f"[{worker_id}] Completed {task['id']}")
        
    return tasks_completed

def test_parallel_queue():
    queue = TaskQueue()
    queue.reset_queue()
    
    print("--- Populating Queue with 50 Tasks ---")
    tasks = []
    for i in range(1, 51):
        tasks.append({
            "id": f"TASK-{i:03d}",
            "title": f"Task {i}",
            "status": "pending",
            "dependencies": []
        })
    queue.add_tasks(tasks)
    
    print("--- Spawning 5 Parallel Workers ---")
    workers = ["dev_1", "dev_2", "dev_3", "dev_4", "dev_5"]
    
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(worker_task, worker): worker for worker in workers}
        for future in concurrent.futures.as_completed(futures):
            worker = futures[future]
            results[worker] = future.result()
            
    print("\n--- Parallel Execution Results ---")
    total_completed = 0
    all_tasks = set()
    for worker, tasks in results.items():
        print(f"{worker} completed {len(tasks)} tasks.")
        total_completed += len(tasks)
        for t in tasks:
            if t in all_tasks:
                print(f"ERROR: Deadlock / Double Claim on {t}")
            all_tasks.add(t)
            
    print(f"\nTotal tasks processed: {total_completed}/50")
    if total_completed == 50 and len(all_tasks) == 50:
        print("SUCCESS! No deadlocks and perfectly isolated queue claims.")
    else:
        print("FAILED!")

if __name__ == '__main__':
    test_parallel_queue()
