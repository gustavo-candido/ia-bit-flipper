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
        lamb: float = 0,
        maxIterations: int = 500,
        epsConverge: float = 1e-6,
        epsDiverge: float = 1e6
    ) -> dict:
    x = toVector(initialSequence)
    y = toVector(targetSequence)
    trajectory = [x.copy()]
    losses = [loss(x, y)]
    objectives = [J(x, y, lamb)] if lamb != 0 else None
    status = "maxIterations"

    for _ in range(maxIterations):
        if lamb == 0:
            x = x - N * lossGradient(x, y)
        else:
            x = x - N * JGradient(x, y, lamb)

        if not np.all(np.isfinite(x)) or np.max(np.abs(x)) > epsDiverge:
            status = "diverged"
            break

        trajectory.append(x.copy())
        losses.append(loss(x, y))

        if lamb != 0:
            objectives.append(J(x, y, lamb))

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
        "objectives": np.array(objectives) if objectives is not None else None,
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

def flipWeights(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return (x - y) ** 2

def cost(z: np.ndarray) -> float:
    padded = np.concatenate(([0.0], z, [0.0]))
    return float(np.sum(np.diff(padded) ** 2))

def costGradient(z: np.ndarray) -> np.ndarray:
    differences = np.diff(np.concatenate(([0.0], z, [0.0])))
    return 2.0 * (differences[:-1] - differences[1:])

def J(x: np.ndarray, y: np.ndarray, lam: float) -> float:
    return loss(x, y) + lam * cost(flipWeights(x, y))

def JGradient(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    z = flipWeights(x, y)
    dzdx = 2.0 * (x - y)
    return lossGradient(x, y) + lam * dzdx * costGradient(z)

def main() -> int:
    initialSequence = '00000000'
    targetSequence = '01010101'

    gradientResult = gradientDescent(initialSequence=initialSequence, targetSequence=targetSequence, N=0.1)
    print("Gradient Result")
    print(gradientResult)
    print("TrajectoryToOperations")
    print(trajectoryToOperations(gradientResult.get("trajectory")))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())