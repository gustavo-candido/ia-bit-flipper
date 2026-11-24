# Description:
#   Helper script to generate test subjects (binary sequence pairs) for the
#   main algorithm. Generated subjects are stored as JSON files in the subjects/
#   directory. If the 'subjects' folder is empty, this script can be run first
#   to populate it.
# Run:
#   Simply execute the script. You will be prompted to provide the required
#   parameters.
# Parameter descriptions:
#   Nº of subjects to create - Number of test subjects to generate.
#   Seed strategy            - Sequence generation strategy:
#   0: random - Generates two random binary sequences.
#   1: worse  - Generates an all-zero initial sequence
#   and an alternating target sequence (101010...).
#   Minimum length           - Minimum sequence length.
#   Maximum length           - Maximum sequence length.

from pathlib import Path
import re
import json
import random

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS_DIR = ROOT / "subjects"

def createRandomSequence(length: int) -> str:
    return ''.join(random.choices('01', k=length))

def createWorseSequence(length: int) -> str:
    return ''.join('1' if i % 2 == 0 else '0' for i in range(length))

def getSubjectName() -> Path:
    SUBJECTS_DIR.mkdir(parents=True, exist_ok=True)

    pattern = re.compile(r"sequenceTest(\d+)\.json$")
    numbers = []

    for file in SUBJECTS_DIR.iterdir():
        match = pattern.match(file.name)
        if match:
            numbers.append(int(match.group(1)))

    next_number = max(numbers, default=0) + 1

    return SUBJECTS_DIR / f"sequenceTest{next_number}.json"

def generateSample(
        sequenceLength: int,
        strategy: str = "random"
    ) -> Path:

    if strategy == "random":
        initial_sequence = createRandomSequence(sequenceLength)
        target_sequence = createRandomSequence(sequenceLength)

    elif strategy == "worse":
        initial_sequence = "0" * sequenceLength
        target_sequence = createWorseSequence(sequenceLength)

    else:
        raise ValueError("strategy must be 'random' or 'worse'")

    data = {
        "initialSequence": initial_sequence,
        "targetSequence": target_sequence
    }

    filename = getSubjectName()

    print (filename)

    with filename.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    return filename


def main() -> int:
    n = int(input("Nº of subjects to create: "))

    strategy = input("Seed strategy:\n- '0': random\n- '1': worse\n")

    if strategy == "0":
        strategy = "random"

    elif strategy == "1":
            strategy = "worse"

    minLength = int(input("Minimum length: "))
    maxLength = int(input("Maximum lenght: "))

    for _ in range(n):
        generateSample(
            sequenceLength=random.randint(minLength, maxLength),
            strategy=strategy
        )

if __name__ == "__main__":
    raise SystemExit(main())
