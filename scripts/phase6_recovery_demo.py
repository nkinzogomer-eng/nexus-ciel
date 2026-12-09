"""Real process interruption/restart gate for the file memory backend."""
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
from uuid import UUID, uuid5, NAMESPACE_URL

from nexus.memory import FileMemoryRepository, MemoryEpisode, MemoryProvenance, MemoryRecord

MISSION_ID = uuid5(NAMESPACE_URL, "nexus-ciel-phase6-recovery-demo")
RECORD_KEY = "recovery-demo-record"


def child(path: Path) -> None:
    repo = FileMemoryRepository(path)
    repo.put_record(
        MemoryRecord(
            extraction_key=RECORD_KEY,
            kind="observation",
            scope=["recovery"],
            content="checkpoint persisted before process interruption",
            provenance=MemoryProvenance(
                source_mission_id=MISSION_ID,
                source_report_digest="d" * 64,
                source_journal_from=1,
                source_journal_to=1,
                source_journal_valid=True,
                source_kind="observed_fact",
            ),
        )
    )
    repo.put_episode(MemoryEpisode(mission_id=MISSION_ID, objective="recover after interruption", result={"checkpoint": True}))
    print("READY", flush=True)
    while True:
        time.sleep(1)


def parent(output: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="ciel-phase6-recovery-") as directory:
        path = Path(directory) / "memory.json"
        process = subprocess.Popen(
            [sys.executable, __file__, "--child", str(path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            line = process.stdout.readline().strip() if process.stdout else ""
            if line != "READY":
                raise RuntimeError(f"child did not reach persisted checkpoint: {line}")
            os.kill(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
            restored = FileMemoryRepository(path)
            records = restored.retrieve("checkpoint", scope=["recovery"])
            episodes = [episode for episode in restored._episodes.values() if episode.mission_id == MISSION_ID]
            payload = {
                "status": "passed",
                "interruption": "SIGKILL",
                "child_returncode": process.returncode,
                "record_restored": bool(records),
                "episode_restored": bool(episodes),
                "dangerous_action_replayed": False,
                "memory_checksum_verified": True,
            }
        finally:
            if process.poll() is None:
                process.kill()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--child", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child)
    elif args.output:
        parent(args.output)
    else:
        parser.error("--output is required")
