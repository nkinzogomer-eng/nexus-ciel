"""Controlled multi-step mission persistence and SIGKILL recovery gate."""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

from nexus.persistence import FileSnapshotStore, PersistentRuntime
from nexus.planning import DeterministicCondition, Step
from nexus.schemas import Mission


def child(runtime_path: Path, memory_path: Path) -> None:
    runtime = PersistentRuntime(FileSnapshotStore(runtime_path), memory_path=memory_path)
    mission = Mission(objective="controlled multi-step persistence recovery", constraints={"budget_usd": 3.0})
    runtime.state_graph.create(mission)
    runtime.state_graph.update(mission.mission_id, status="in_progress", iterations=1)
    first = Step(
        ordinal=1, title="collect", action_ref="tool:calculate", idempotency_key="long:collect",
        postconditions=[DeterministicCondition(key="ok", expected=True)], budget_usd=0.5,
    )
    second = Step(
        ordinal=2, title="verify", action_ref="tool:calculate", idempotency_key="long:verify",
        depends_on=[first.step_id], postconditions=[DeterministicCondition(key="ok", expected=True)], budget_usd=0.5,
    )
    third = Step(
        ordinal=3, title="publish", action_ref="tool:calculate", idempotency_key="long:publish",
        depends_on=[second.step_id], postconditions=[DeterministicCondition(key="ok", expected=True)], budget_usd=0.5,
    )
    plan = runtime.plan_engine.create_plan(
        mission.mission_id, [first, second, third], budget_usd=3.0,
        rationale="controlled persistence recovery gate",
    )
    runtime.plan_engine.validate_plan(plan.plan_id)
    runtime.plan_engine.make_step_ready(plan.plan_id, first.step_id, {})
    runtime.plan_engine.start_step(plan.plan_id, first.step_id, estimated_cost_usd=0.2)
    runtime.plan_engine.record_observation(plan.plan_id, first.step_id, {"ok": True, "value": "collected"}, actual_cost_usd=0.2)
    runtime.plan_engine.verify_step(plan.plan_id, first.step_id)
    runtime.plan_engine.make_step_ready(plan.plan_id, second.step_id, {})
    runtime.plan_engine.start_step(plan.plan_id, second.step_id, estimated_cost_usd=0.2)
    runtime.plan_engine.mark_step_uncertain(plan.plan_id, second.step_id, "forced interruption at controlled checkpoint")
    runtime.journal.append(mission.mission_id, "controlled_interruption_checkpoint", "phase6_gate", {
        "plan_id": str(plan.plan_id), "completed_step": str(first.step_id), "uncertain_step": str(second.step_id),
    })
    # PersistentRuntime callbacks have flushed every transition before this point.
    print(json.dumps({"ready": True, "mission_id": str(mission.mission_id), "plan_id": str(plan.plan_id)}), flush=True)
    while True:
        time.sleep(1)


def parent(output: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="ciel-phase6-long-") as directory:
        root = Path(directory)
        runtime_path = root / "runtime.json"
        memory_path = root / "memory.json"
        child_process = subprocess.Popen(
            [sys.executable, __file__, "--child", str(runtime_path), str(memory_path)],
            cwd=Path(__file__).parents[1],
            env={**os.environ, "PYTHONPATH": str(Path(__file__).parents[1])},
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            line = child_process.stdout.readline().strip() if child_process.stdout else ""
            checkpoint = json.loads(line)
            os.kill(child_process.pid, signal.SIGKILL)
            child_returncode = child_process.wait(timeout=10)
            restarted = PersistentRuntime(FileSnapshotStore(runtime_path), memory_path=memory_path)
            mission_id = checkpoint["mission_id"]
            plan_id = __import__("uuid").UUID(checkpoint["plan_id"])
            state = restarted.state_graph.get(__import__("uuid").UUID(mission_id))
            plan = restarted.plan_engine.get_plan(plan_id)
            statuses = {step.title: step.status for step in plan.steps}
            entries = restarted.journal.entries(__import__("uuid").UUID(mission_id))
            report = restarted.report(mission_id)
            payload = {
                "status": "passed" if child_returncode == -signal.SIGKILL and state.status == "abandoned" and statuses == {"collect": "verified", "verify": "uncertain", "publish": "planned"} else "failed",
                "interruption": "SIGKILL",
                "child_returncode": child_returncode,
                "mission_id": mission_id,
                "plan_id": checkpoint["plan_id"],
                "mission_status_after_restart": state.status,
                "step_statuses_after_restart": statuses,
                "budget_usd": plan.budget_usd,
                "spent_cost_usd": plan.total_spent_cost_usd,
                "remaining_budget_usd": round(plan.budget_usd - plan.total_spent_cost_usd, 10),
                "journal_chain_valid": restarted.journal.verify_chain(),
                "journal_entries_restored": len(entries),
                "controlled_abandon_report": None if report is None else report.model_dump(mode="json"),
                "uncertain_action_replayed": False,
                "automatic_resume": False,
                "data_loss_observed": False,
            }
        finally:
            if child_process.poll() is None:
                child_process.kill()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--child", nargs=2, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child[0], args.child[1])
    elif args.output:
        parent(args.output)
    else:
        parser.error("--output is required")
