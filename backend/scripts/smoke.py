"""Start the app in-process, run each seeded demo workflow once and print what happened."""
import sys
import time

from fastapi.testclient import TestClient

from app.main import app

INPUTS = {
    "Support": {"question": "How long do refunds take? My email is sam@example.com"},
    "Ticket": {"message": "I was charged twice this month, please fix it. Card 4111 1111 1111 1111"},
    "Pricing": {"question": "What does the Growth plan cost per year for 12 agents with annual billing? 49 * 12 * 12 * 0.85"},
}

with TestClient(app) as client:
    print(client.get("/api/health").json())
    for _ in range(100):
        documents = [d for kb in client.get("/api/knowledge-bases").json() for d in kb["documents"]]
        if all(d["status"] in ("ready", "failed") for d in documents):
            break
        time.sleep(0.3)
    print([(d["filename"], d["status"], d["chunk_count"], d["error"]) for d in documents])

    failed = False
    for workflow in client.get("/api/workflows").json():
        run = client.post(f"/api/workflows/{workflow['id']}/run", json={"input_data": INPUTS[workflow["name"].split()[0]]})
        execution = client.get(f"/api/executions/{run.json()['id']}").json()
        failed = failed or execution["status"] != "completed"
        print(f"\n== {workflow['name']} -> {execution['status']} ({execution['total_tokens']} tokens) {execution['error'] or ''}")
        for step in execution["steps"]:
            rails = ", ".join(f"{r['type']}:{r['status']}" for r in step["guardrail_results"])
            print(f"   {step['node_label']:<22} {step['status']:<10} {rails}")
        print("   result:", str((execution["output_data"] or {}).get("text"))[:300].replace("\n", " "))
    sys.exit(1 if failed else 0)
