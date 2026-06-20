import json

FILE = "memory/memory.jsonl"

def save(entry):
    with open(FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")