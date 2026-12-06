import numpy as np

def toVector(sequence: str) -> np.ndarray:
    return np.array([float(bit) for bit in sequence], dtype=float)

def loss(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.sum((x - y) ** 2))

def lossGradient(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return 2.0 * (x - y)

def gradientDescent(
        initialSequence: str,
        targetSequence: str,
        N: float,
        maxIterations: int = 500,
        epsConverge: float = 1e-6,
        epsDiverge: float = 1e6
    ) -> dict:
    x = toVector(initialSequence)
    y = toVector(targetSequence)
    trajectory = [x.copy()]
    losses = [loss(x, y)]
    status = "maxIterations"

    for _ in range(maxIterations):
        x = x - N * lossGradient(x, y)

        if not np.all(np.isfinite(x)) or np.max(np.abs(x)) > epsDiverge:
            status = "diverged"
            break

        trajectory.append(x.copy())
        losses.append(loss(x, y))

        if losses[-1] < epsConverge:
            status = "converged"
            break

    trajectory = np.array(trajectory)

    return {
        "status": status,
        "iterations": len(trajectory) - 1,
        "trajectory": trajectory,
        "transformations": np.diff(trajectory, axis=0),
        "losses": np.array(losses),
        "objectives": np.array(losses),
    }

def contiguousRanges(mask: np.ndarray) -> list[tuple[int, int]]:
    ranges = []
    begin = None
    for index, value in enumerate(mask):
        if value and begin is None:
            begin = index
        elif not value and begin is not None:
            ranges.append((begin, index))
            begin = None
    if begin is not None:
        ranges.append((begin, len(mask)))
    return ranges


def trajectoryToOperations(trajectory: np.ndarray, threshold: float = 0.5) -> list[dict]:
    bits = np.array([[1 if value >= threshold else 0 for value in x] for x in trajectory])
    operations = []
    gradientIterations = len(bits)
    for step in range(1, gradientIterations):
        changed = bits[step] != bits[step - 1]
        for begin, end in contiguousRanges(changed):
            operations.append({"iteration": step, "begin": begin, "end": end})
    return operations

def main() -> int:
    initialSequence = '0000'
    targetSequence = '0111'

    gradientResult = gradientDescent(initialSequence=initialSequence, targetSequence=targetSequence, N=0.1)
    print("Gradient Result")
    print(gradientResult)
    print("TrajectoryToOperations")
    print(trajectoryToOperations(gradientResult.get("trajectory")))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())