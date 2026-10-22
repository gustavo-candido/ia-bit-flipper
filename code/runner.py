from __future__ import annotations
from jsonschema import Draft202012Validator
from pathlib import Path
import argparse
import json
import os
import statistics
import subprocess
import sys
import time
import psutil

ROOT = Path(__file__).resolve().parents[1]
RUNCONFIG = ROOT / "runConfig.json"
DEFAULT_OUTPUT = ROOT / "data" / "results.jsonl"

schema_configuracao = {
    "type": "object",
     "properties": {
        "engine": {"type": "string", "enum": ["bfs", "greedy"]},
        "initialSequence": {"type": "string"},
        "targetSequence": {"type": "string"}
     },
    "required": ["engine", "initialSequence", "targetSequence"], 
    "additionalProperties": False
}

schema_validator = Draft202012Validator(schema_configuracao)

def sample_process(proc: psutil.Process) -> dict | None:
    try:
        memory = proc.memory_info()
        cpu_times = proc.cpu_times()
        return {
            "rss_bytes": memory.rss,
            "vms_bytes": getattr(memory, "vms", None),
            "cpu_user_seconds": cpu_times.user,
            "cpu_system_seconds": cpu_times.system,
            "num_threads": proc.num_threads(),
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None


def run_once(engine: Path, args: dict, timeout: float,
             sample_interval: float) -> dict:
    started_at = time.perf_counter()

    process = subprocess.Popen(
        [str(engine), f"engine={args["engine"]}", f"initialSequence={args["initialSequence"]}", f"targetSequence={args["targetSequence"]}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=os.environ.copy(),
    )

    proc = psutil.Process(process.pid)
    proc.cpu_percent(None)

    samples: list[dict] = []
    cpu_samples: list[float] = []
    peak_rss = 0
    peak_vms = 0
    status = "completed"

    try:
        while process.poll() is None:
            sample = sample_process(proc)
            if sample:
                samples.append(sample)
                peak_rss = max(peak_rss, sample["rss_bytes"] or 0)
                peak_vms = max(peak_vms, sample["vms_bytes"] or 0)

            try:
                cpu_samples.append(proc.cpu_percent(None))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

            if time.perf_counter() - started_at > timeout:
                process.kill()
                status = "timeout"
                break

            time.sleep(sample_interval)
    finally:
        stdout, stderr = process.communicate()

    finished_at = time.perf_counter()

    return {
        "timestamp_unix": time.time(),
        "engine": str(engine),
        "algorithm": args["engine"],
        "args": args,
        "status": status,
        "exit_code": process.returncode,
        "wall_time_ms": (finished_at - started_at) * 1000,
        "peak_rss_bytes": peak_rss,
        "peak_vms_bytes": peak_vms,
        "avg_cpu_percent": (
            statistics.fmean(cpu_samples) if cpu_samples else None
        ),
        "last_num_threads": samples[-1]["num_threads"] if samples else None,
        "stdout": stdout.strip(),
        "stderr": stderr.strip(),
    }

def default_engine() -> Path:
    return  ROOT / "build" / "main.exe"

def parse_args() -> dict:
    with open(RUNCONFIG, "r") as file:
        data = json.load(file)
    return data


def main() -> int:
    args = parse_args()
    validSchema = schema_validator.is_valid(args)

    print(str(args))
    print(f"validade: {validSchema}")

    print(run_once(engine=default_engine(), args=args, timeout=30, sample_interval=2))

    # args.output.parent.mkdir(parents=True, exist_ok=True)

    # with args.output.open("w", encoding="utf-8") as output:
    #     for n in range(args.start, args.end + 1, args.step):
    #         for repetition in range(args.repetitions):
    #             result = run_once(
    #                 args.engine, n, args.timeout, args.sample_interval
    #             )
    #             result["repetition"] = repetition + 1

    #             output.write(json.dumps(result) + "\n")
    #             output.flush()

    #             print(
    #                 f"n={n:>3} run={repetition + 1} "
    #                 f"status={result['status']:<9} "
    #                 f"time={result['wall_time_ms']:.3f} ms "
    #                 f"peak_rss={result['peak_rss_bytes'] / 1024**2:.2f} MB"
    #             )

    # print(f"\nResults written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
