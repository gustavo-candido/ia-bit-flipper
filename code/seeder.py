# Description:
#   Helper script to generate test subjects (binary sequence pairs) for the
#   main algorithm. Generated subjects are stored as JSON files in the subjects/
#   directory. If the 'subjects' folder is empty, this script can be run first
#   to populate it.
# Run:
#   Interactive (as before): execute the script without arguments. You will be
#   prompted to provide the required parameters.
#   Experiment (non interactive): generate N random pairs for every length L of
#   a list, used to build the performance study of the project (item II-E):
#     python code/seeder.py --experiment --pairs 10 --lengths 2,4,8,16,32
#   Without --lengths the lengths are 2, 4, ..., 24, 32, 64, ..., 4096.
# Parameter descriptions:
#   Nº of subjects to create - Number of test subjects to generate.
#   Seed strategy            - Sequence generation strategy:
#   0: random - Generates two random binary sequences.
#   1: worse  - Generates an all-zero initial sequence
#   and an alternating target sequence (101010...).
#   Minimum length           - Minimum sequence length.
#   Maximum length           - Maximum sequence length.
# Command line only:
#   --pairs N      number of (initial, target) pairs per length.
#   --lengths L    comma separated list of lengths.
#   --strategy S   random (default) or worse.
#   --seed X       seed of the random generator (reproducible experiments).
#   --dir PATH     output directory (default: subjects/experiment).

from pathlib import Path
import argparse
import re
import json
import random

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS_DIR = ROOT / "subjects"
EXPERIMENT_SUBJECTS_DIR = SUBJECTS_DIR / "experiment"
# 2, 4, ..., 24 (dense where BFS can still finish) and then the powers of two up to 4096
DEFAULT_LENGTHS = list(range(2, 25, 2)) + [2 ** k for k in range(5, 13)]

def createRandomSequence(length: int) -> str:
    return ''.join(random.choices('01', k=length))

def createWorseSequence(length: int) -> str:
    return ''.join('1' if i % 2 == 0 else '0' for i in range(length))

def getSubjectName(subjectsDir: Path = SUBJECTS_DIR) -> Path:
    subjectsDir.mkdir(parents=True, exist_ok=True)

    pattern = re.compile(r"sequenceTest(\d+)\.json$")
    numbers = []

    for file in subjectsDir.iterdir():
        match = pattern.match(file.name)
        if match:
            numbers.append(int(match.group(1)))

    next_number = max(numbers, default=0) + 1

    return subjectsDir / f"sequenceTest{next_number}.json"

def createSubject(
        initial_sequence: str,
        target_sequence: str,
        subjectsDir: Path = SUBJECTS_DIR
    ) -> Path:

    if len(initial_sequence) != len(target_sequence):
        raise ValueError("initial and target sequences must have the same length")

    data = {
        "initialSequence": initial_sequence,
        "targetSequence": target_sequence
    }

    filename = getSubjectName(subjectsDir)

    with filename.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    return filename

def generateSample(
        sequenceLength: int,
        strategy: str = "random",
        subjectsDir: Path = SUBJECTS_DIR,
        verbose: bool = True
    ) -> Path:

    if strategy == "random":
        initial_sequence = createRandomSequence(sequenceLength)
        target_sequence = createRandomSequence(sequenceLength)

    elif strategy == "worse":
        initial_sequence = "0" * sequenceLength
        target_sequence = createWorseSequence(sequenceLength)

    else:
        raise ValueError("strategy must be 'random' or 'worse'")

    filename = createSubject(initial_sequence, target_sequence, subjectsDir)

    if verbose:
        print (filename)

    return filename

def generateExperiment(
        lengths: list[int] = DEFAULT_LENGTHS,
        pairsPerLength: int = 10,
        strategy: str = "random",
        subjectsDir: Path = EXPERIMENT_SUBJECTS_DIR,
        seed: int | None = None
    ) -> list[Path]:
    """Create `pairsPerLength` subjects for every length (in increasing order,
    so subject numbers grow with L)."""
    if seed is not None:
        random.seed(seed)

    if strategy == "worse":
        pairsPerLength = 1  # the "worse" pair is deterministic: copies are useless

    files = []
    for length in sorted(lengths):
        for _ in range(pairsPerLength):
            files.append(generateSample(length, strategy, subjectsDir, verbose=False))

    print(f"{len(files)} subjects written to {subjectsDir}")
    return files

def parseLengths(text: str) -> list[int]:
    return [int(token) for token in text.split(",") if token.strip()]

def askStrategy() -> str:
    while True:
        answer = input("Seed strategy:\n- '0': random\n- '1': worse\n").strip()
        if answer in ("0", "random"):
            return "random"
        if answer in ("1", "worse"):
            return "worse"
        print("Please answer 0 or 1.")

def interactiveMain() -> int:
    n = int(input("Nº of subjects to create: "))

    strategy = askStrategy()

    minLength = int(input("Minimum length: "))
    maxLength = int(input("Maximum length: "))

    for _ in range(n):
        generateSample(
            sequenceLength=random.randint(minLength, maxLength),
            strategy=strategy
        )

    return 0

def main() -> int:
    parser = argparse.ArgumentParser(description="Generate test subjects.")
    parser.add_argument("--experiment", action="store_true")
    parser.add_argument("--pairs", type=int, default=10)
    parser.add_argument("--lengths", type=parseLengths, default=DEFAULT_LENGTHS)
    parser.add_argument("--strategy", choices=["random", "worse"], default="random")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--dir", type=Path, default=EXPERIMENT_SUBJECTS_DIR)
    args = parser.parse_args()

    if not args.experiment:
        return interactiveMain()

    generateExperiment(args.lengths, args.pairs, args.strategy, args.dir, args.seed)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
