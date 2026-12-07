# Description:
# This script is designed to execute the C++ engine for the Bit Flipper
# ('build/main.exe'). If the 'build' folder is empty, the script compiles the
# engine automatically (see 'main.cpp' for the compilation instructions).
# It is also recommended to run 'seeder.py' if no test subjects are
# available in the 'subjects' folder.
# Run:
# Execute the script to process all test subjects available in the
# 'subjects' folder. Each subject will be executed twice, once for
# each search strategy (BFS and Greedy). One JSON file per run is written to
# the 'output' folder.
#
#   python code/runner.py                      all subjects in subjects/
#   python code/runner.py --config runConfig.json
#                                              a single run described by a
#                                              JSON file (engine, initialSequence,
#                                              targetSequence)
#   python code/runner.py --experiment --pairs 10 --seed 42
#                                              performance study of the project
#                                              (item II-E): generates N random
#                                              pairs for every length L, runs both
#                                              algorithms and stores the results in
#                                              output/experiment (old results are removed).
#                                              Use --lengths 2,4,8 to change L.
#   Other options: --subjects DIR --output DIR --timeout SECONDS
#                  --algorithms bfs greedy --rebuild
# After running, execute plotter.py to build the tables and figures.
#
# The engine writes its progress to 'logs/<engine>_log.txt' while it runs. The
# runner reads it, so the number of states explored is known even when a run is
# killed by the timeout.

# Setup (once): python3 -m venv .venv && source .venv/bin/activate
#               pip install numpy matplotlib psutil jsonschema

from __future__ import annotations
from jsonschema import Draft202012Validator
from pathlib import Path
import argparse
import json
import os
import subprocess
import time
import psutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNCONFIG = ROOT / "runConfig.json"
OUTPUT_DIR = ROOT / "output"
SUBJECTS_DIR = ROOT / "subjects"
LOGS_DIR = ROOT / "logs"
EXPERIMENT_SUBJECTS_DIR = SUBJECTS_DIR / "experiment"
EXPERIMENT_OUTPUT_DIR = OUTPUT_DIR / "experiment"
DEFAULT_ENGINE = ROOT / "build" / "main.exe"
DEFAULT_TIMEOUT_SEC = 30
DEFAULT_SAMPLE_INTERVAL_SEC = 0.02

schema_configuracao = {
    "type": "object",
     "properties": {
        "engine": {"type": "string", "enum": ["bfs", "greedy"]},
        "initialSequence": {"type": "string", "pattern": "^[01]+$"},
        "targetSequence": {"type": "string", "pattern": "^[01]+$"}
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

def readProgress(engineName: str, previous: int) -> int:
    """Last number written by the engine in logs/<engine>_log.txt (keeps the previous value if unreadable)."""
    log_file_path = LOGS_DIR / f"{engineName}_log.txt"
    try:
        lines = log_file_path.read_text(encoding="utf-8").split()
        return int(lines[-1]) if lines else previous
    except (OSError, ValueError):
        return previous

def createEngineProcess(
        engine: Path,
        args: dict,
        timeout: float,
        sample_interval_sec: float
    ) -> dict:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (LOGS_DIR / f"{args['engine']}_log.txt").unlink(missing_ok=True)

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
            cwd=ROOT,  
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
            number_states_explored = readProgress(args['engine'], number_states_explored)

            if sample:
                last_sample = sample
                peak_rss = max(peak_rss, sample["rss_bytes"] or 0)
                peak_vms = max(peak_vms, sample["vms_bytes"] or 0)

            wait_time = 0.002 if time.perf_counter() - started_at < 0.1 else sample_interval_sec

            try:
                process.wait(timeout=wait_time)
                break
            except subprocess.TimeoutExpired:
                pass

            if time.perf_counter() - started_at > timeout:
                process.kill()
                process.wait()
                status = "timeout"
                number_states_explored = readProgress(args['engine'], number_states_explored)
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

def parseArgs(argsPath: str | Path = RUNCONFIG) -> dict:
    with open(argsPath, "r") as file:
        data = json.load(file)
    return data

def optimalCost(initialSequence: str, targetSequence: str) -> int:
    """Closed form of the optimal cost: number of maximal blocks of consecutive
    mismatching bits (each block needs one range flip and one flip cannot fix
    two blocks, see main.cpp)."""
    blocks = 0
    inside = False
    for a, b in zip(initialSequence, targetSequence):
        mismatch = a != b
        if mismatch and not inside:
            blocks += 1
        inside = mismatch
    return blocks

def triggerCase(subjectFileName: str, args: dict | None = None, timeout: float = DEFAULT_TIMEOUT_SEC) -> dict:
    if args is None:
        args = parseArgs()  

    errors = sorted(error.message for error in schema_validator.iter_errors(args))
    if len(args.get("initialSequence", "")) != len(args.get("targetSequence", "")):
        errors.append("initialSequence and targetSequence must have the same length")
    if errors:
        raise ValueError(f"Invalid case {subjectFileName}: {'; '.join(errors)}")

    print(f"{args['engine']}: L={len(args['initialSequence'])}")

    result = createEngineProcess(engine=DEFAULT_ENGINE, args=args, timeout=timeout, sample_interval_sec=DEFAULT_SAMPLE_INTERVAL_SEC)

    try:
        engineOutput = json.loads(result['stdout']) if result['stdout'] else {}
    except json.JSONDecodeError:
        engineOutput = {}

    status = result['status']
    if status == "completed" and (result['exit_code'] != 0 or "error" in engineOutput or not engineOutput):
        status = "error"

    metrics = {
        'subject':  subjectFileName,
        'timestamp_unix': result['timestamp_unix'],
        'algorithm': result['algorithm'],
        'status': status,
        'sequenceLength' : len(args['initialSequence']),
        'isSolutionFound': engineOutput.get('isSolutionFound', 'No'),
        'terminationReason': engineOutput.get('terminationReason', status),
        'solutionCost': engineOutput.get('solutionCost'),
        'referenceOptimalCost': optimalCost(args['initialSequence'], args['targetSequence']),
        'numberOfStatesExplored': engineOutput.get('numberOfStatesExplored', result['number_states_explored']),
        'numberOfExpansions': engineOutput.get('numberOfExpansions'),
        'search_time_ms': engineOutput.get('searchTimeMs'),
        'wall_time_ms': result['wall_time_ms'],
        'peak_rss_bytes': result['peak_rss_bytes'],
        'peak_vms_bytes': result['peak_vms_bytes'],
        'cpu_seconds': result['cpu_seconds'],
        'solutionPath': engineOutput.get('solutionPath', []),
    }

    if status == "error":
        metrics['error'] = engineOutput.get('error') or result['stderr'][-500:]

    return metrics

def skippedCase(subjectFileName: str, algorithm: str, length: int, reason: str) -> dict:
    return {
        'subject': subjectFileName,
        'timestamp_unix': time.time(),
        'algorithm': algorithm,
        'status': 'skipped',
        'sequenceLength': length,
        'isSolutionFound': 'No',
        'terminationReason': reason,
        'solutionCost': None,
        'referenceOptimalCost': None,
        'numberOfStatesExplored': None,
        'numberOfExpansions': None,
        'search_time_ms': None,
        'wall_time_ms': None,
        'peak_rss_bytes': None,
        'peak_vms_bytes': None,
        'cpu_seconds': None,
        'solutionPath': [],
    }

def generateOutputFile(metrics: dict, outputDir: Path = OUTPUT_DIR) -> Path:
    outputDir.mkdir(parents=True, exist_ok=True)
    filename = outputDir / (metrics['subject'].split('.')[0] + f"_{metrics['algorithm']}_output.json")

    with filename.open("w", encoding="utf-8") as file:
            json.dump(metrics, file, indent=4)

    return filename

def isFailure(result: dict) -> bool:
    return result.get("status") != "completed" or result.get("isSolutionFound") != "Yes"

def readSubjects(subjectsDir: Path) -> list[tuple[Path, dict]]:
    subjectFiles = sorted(
        subjectsDir.glob("sequenceTest*.json"),
        key=lambda f: int(f.stem.replace("sequenceTest", ""))
    )

    subjects = []
    for subjectFile in subjectFiles:
        with subjectFile.open("r", encoding="utf-8") as file:
            subjects.append((subjectFile, json.load(file)))

    return subjects

def triggerAllCases(
        subjectsDir: Path = SUBJECTS_DIR,
        outputDir: Path = OUTPUT_DIR,
        strategies: list[str] = ["greedy", "bfs"],
        timeout: float = DEFAULT_TIMEOUT_SEC,
        skipHopelessCases: bool = True
    ) -> int:
    try:
        subjects = readSubjects(subjectsDir)
    except (OSError, ValueError) as error:
        print(f"Could not read the subjects: {error}")
        return 1

    if not subjects:
        print("No subject files found.")
        return 1

    subjects.sort(key=lambda item: len(item[1].get("initialSequence", "")))

    failedCases = 0
    skippedCases = 0
    totalCases = len(subjects) * len(strategies)

    print(f"Found {len(subjects)} test cases.\n")
    for strategy in strategies:
        giveUpFromLength = None 
        lengthResults: dict[int, list[bool]] = {}

        for index, (subjectFile, args) in enumerate(subjects, start=1):
            length = len(args.get("initialSequence", ""))
            print(f"========== Test {index}/{len(subjects)} ({strategy}): {subjectFile.name} ==========")

            if skipHopelessCases and giveUpFromLength is not None and length >= giveUpFromLength:
                result = skippedCase(subjectFile.name, strategy, length, "skippedAfterFailuresAtSmallerLength")
                generateOutputFile(result, outputDir)
                skippedCases += 1
                print("skipped (all subjects of a smaller length failed)\n")
                continue

            try:
                args = dict(args)
                args["engine"] = strategy

                result = triggerCase(subjectFile.name, args=args, timeout=timeout)
                print(generateOutputFile(result, outputDir))
                print({key: value for key, value in result.items() if key != "solutionPath"})

                failed = isFailure(result)
                failedCases += failed
                lengthResults.setdefault(length, []).append(failed)

                expected = sum(1 for _, other in subjects if len(other.get("initialSequence", "")) == length)
                if len(lengthResults[length]) == expected and all(lengthResults[length]):
                    giveUpFromLength = length + 1

            except Exception as e:
                print(f"Error executing {subjectFile.name}: {e}")
                failedCases += 1

            print()

    print("========== TEST SUMMARY ==========")
    print(f"Total tests: {totalCases}")
    print(f"Failed tests (no solution, timeout or error): {failedCases}")
    print(f"Skipped tests: {skippedCases}")
    print(f"Successful tests: {totalCases - failedCases - skippedCases}")

    return 1 if failedCases > 0 else 0

def buildEngine(force: bool = False) -> Path:
    """Compile build/main.exe when it is missing or older than main.cpp."""
    source = ROOT / "code" / "main.cpp"

    upToDate = DEFAULT_ENGINE.exists() and DEFAULT_ENGINE.stat().st_mtime >= source.stat().st_mtime
    if upToDate and not force:
        return DEFAULT_ENGINE

    DEFAULT_ENGINE.parent.mkdir(parents=True, exist_ok=True)
    command = ["g++", "-std=c++20", "-O2", str(source), "-o", str(DEFAULT_ENGINE)]
    print("Compiling engine:", " ".join(command))

    try:
        subprocess.run(command, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        if not DEFAULT_ENGINE.exists():
            raise RuntimeError(f"Could not compile the engine ({error}). See main.cpp.") from error
        print(f"Warning: compilation failed ({error}); using the existing binary.")

    return DEFAULT_ENGINE

def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Bit Flipper engine on the test subjects.")
    parser.add_argument("--subjects", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SEC)
    parser.add_argument("--algorithms", nargs="+", choices=["bfs", "greedy"], default=["greedy", "bfs"])
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--experiment", action="store_true")
    parser.add_argument("--pairs", type=int, default=10)
    parser.add_argument("--lengths", type=str, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--rebuild", action="store_true")
    options = parser.parse_args()

    buildEngine(force=options.rebuild)

    if options.config is not None:
        args = parseArgs(options.config)
        result = triggerCase(options.config.name, args=args, timeout=options.timeout)
        print(json.dumps(result, indent=4))
        return 1 if isFailure(result) else 0

    subjectsDir = options.subjects
    outputDir = options.output

    if options.experiment:
        import seeder
        subjectsDir = subjectsDir or EXPERIMENT_SUBJECTS_DIR
        outputDir = outputDir or EXPERIMENT_OUTPUT_DIR
        lengths = seeder.parseLengths(options.lengths) if options.lengths else seeder.DEFAULT_LENGTHS
        for oldFile in list(subjectsDir.glob("sequenceTest*.json")) + list(outputDir.glob("sequenceTest*_output.json")):
            oldFile.unlink()
        seeder.generateExperiment(lengths, options.pairs, "random", subjectsDir, options.seed)

    triggerAllCases(
        subjectsDir=subjectsDir or SUBJECTS_DIR,
        outputDir=outputDir or OUTPUT_DIR,
        strategies=options.algorithms,
        timeout=options.timeout,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
