# Description:
# This script is designed to execute the C++ engine for the Bit Flipper
# ('build/main.exe'). If the 'build' folder is empty, refer to the
# 'main.cpp' file for compilation instructions before running this script.
# It is also recommended to run 'seeder.py' if no test subjects are
# available in the 'subjects' folder.
# Run:
# Execute the script to process all test subjects available in the
# 'subjects' folder. Each subject will be executed twice, once for
# each search strategy (BFS and Greedy).

# TODO: python3 -m venv .venv

from __future__ import annotations
from jsonschema import Draft202012Validator
from pathlib import Path
import json
import os
import statistics
import subprocess
import time
import psutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNCONFIG = ROOT / "runConfig.json"
DEFAULT_OUTPUT = ROOT / "data" / "results.jsonl"
DEFAULT_ENGINE = ROOT / "build" / "main.exe"
DEFAULT_TIMEOUT_SEC = 30
DEFAULT_SAMPLE_INTERVAL_SEC = 0.02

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

def sampleProcess(proc: psutil.Process) -> dict | None:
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


def createEngineProcess(
        engine: Path,
        args: dict,
        timeout: float,
        sample_interval_sec: float
    ) -> dict:
    with tempfile.TemporaryFile("w+", encoding="utf-8") as stdout_file, \
         tempfile.TemporaryFile("w+", encoding="utf-8") as stderr_file:

        started_at = time.perf_counter()

        process = subprocess.Popen(
            [
                str(engine),
                f"engine={args['engine']}",
                f"initialSequence={args['initialSequence']}",
                f"targetSequence={args['targetSequence']}",
            ],
            stdout=stdout_file,
            stderr=stderr_file,
            text=True,
            env=os.environ.copy(),
        )

        proc = psutil.Process(process.pid)

        last_sample: dict | None = None
        peak_rss = 0
        peak_vms = 0
        status = "completed"
        number_states_explored = 0

        while True:
            sample = sampleProcess(proc)

            log_file_path = ROOT / "logs" / f"{args['engine']}_log.txt"

            if log_file_path.exists():
                with log_file_path.open("r", encoding="utf-8") as log_file:
                    lines = log_file.readlines()
                    if lines:
                        try:
                            number_states_explored = int(lines[-1].strip())
                        except ValueError:
                            number_states_explored = -1
            if sample:
                last_sample = sample
                peak_rss = max(peak_rss, sample["rss_bytes"] or 0)
                peak_vms = max(peak_vms, sample["vms_bytes"] or 0)

            try:
                process.wait(timeout=sample_interval_sec)
                break
            except subprocess.TimeoutExpired:
                pass

            if time.perf_counter() - started_at > timeout:
                process.kill()
                process.wait()
                status = "timeout"
                break

        finished_at = time.perf_counter()

        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout = stdout_file.read()
        stderr = stderr_file.read()

    cpu_seconds = (
        last_sample["cpu_user_seconds"] + last_sample["cpu_system_seconds"]
        if last_sample else None
    )

    return {
        "timestamp_unix": time.time(),
        "engine": str(engine),
        "algorithm": args["engine"],
        "args": args,
        "status": status,
        "number_states_explored": number_states_explored,
        "exit_code": process.returncode,
        "wall_time_ms": (finished_at - started_at) * 1000,
        "peak_rss_bytes": peak_rss,
        "peak_vms_bytes": peak_vms,
        "cpu_seconds": cpu_seconds,
        "stdout": stdout.strip(),
        "stderr": stderr.strip(),
    }

def parseArgs(argsPath:str = RUNCONFIG) -> dict:
    with open(argsPath, "r") as file:
        data = json.load(file)
    return data

def triggerCase(subjectFileName: str, args: dict = parseArgs()) -> dict:
    # validSchema = schema_validator.is_valid(args)
    print(str(args))

    result = createEngineProcess(engine=DEFAULT_ENGINE, args=args, timeout=DEFAULT_TIMEOUT_SEC, sample_interval_sec=DEFAULT_SAMPLE_INTERVAL_SEC)

    defaultEngineFailedReport = {
        'isSolutionFound': "No",
        'solutionCost': -1,
        'numberOfStatesExplored': -1,
    }
   
    engineOutput = json.loads(result['stdout']) if result['stdout'] else defaultEngineFailedReport

    metrics = {
        'subject':  subjectFileName,
        'timestamp_unix': result['timestamp_unix'],
        'algorithm': result['algorithm'], 
        'status': result['status'],
        'sequenceLength' : len(args['initialSequence']),
        'isSolutionFound': engineOutput['isSolutionFound'],
        'solutionCost': engineOutput['solutionCost'],
        'numberOfStatesExplored': result['number_states_explored'],
        'wall_time_ms': result['wall_time_ms'], 
        'peak_rss_bytes': result['peak_rss_bytes'], 
        'peak_vms_bytes': result['peak_vms_bytes'], 
    }

    return metrics

def generateOutputFile(metrics: dict) -> Path: 
    filename = ROOT / "output" / (metrics['subject'].split('.')[0] + f"_{metrics['algorithm']}_output.json")

    with filename.open("w", encoding="utf-8") as file:
            json.dump(metrics, file, indent=4)

    return filename

    
def triggerAllCases() -> int:
    subjectsDir = ROOT / "subjects"

    subjectFiles = sorted(
        subjectsDir.glob("sequenceTest*.json"),
        key=lambda f: int(f.stem.replace("sequenceTest", ""))
    )

    if not subjectFiles:
        print("No subject files found.")
        return 1

    failedCases = 0

    print(f"Found {len(subjectFiles)} test cases.\n")
    for strategy in ["greedy", "bfs"]:
        for index, subjectFile in enumerate(subjectFiles, start=1):
            print(f"========== Test {index}/{len(subjectFiles)} ({strategy}): {subjectFile.name} ==========")

            try:
                with subjectFile.open("r", encoding="utf-8") as file:
                    args = json.load(file)

                args["engine"] = strategy

                result = triggerCase(subjectFile.name, args=args)
                print(generateOutputFile(result))
                print(result)

                if (result is None or result is False) or result.get("status") != "completed":
                    failedCases += 1

            except Exception as e:
                print(f"Error executing {subjectFile.name}: {e}")
                failedCases += 1

            print()

    print("========== TEST SUMMARY ==========")
    print(f"Total tests: {2*len(subjectFiles)}")
    print(f"Failed tests: {failedCases}")
    print(f"Successful tests: {2*len(subjectFiles) - failedCases}")

    return 1 if failedCases > 0 else 0


def main() -> int:
    triggerAllCases()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
