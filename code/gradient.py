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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

PROJECT_INITIAL = "00001001000011001100111"
PROJECT_TARGET = "00000000000000000000000"

def toSequence(x: np.ndarray, threshold: float = 0.5) -> str:
    return ''.join('1' if value >= threshold else '0' for value in x)

def optimalOperations(initialSequence: str, targetSequence: str) -> int:
    return len(contiguousRanges(toVector(initialSequence) != toVector(targetSequence)))

def summarizeRun(
        initialSequence: str,
        targetSequence: str,
        N: float,
        lamb: float = 0.0,
        maxIterations: int = 500,
        epsConverge: float = 1e-6,
    ) -> dict:
    result = gradientDescent(initialSequence, targetSequence, N, lamb, maxIterations, epsConverge)
    trajectory = result["trajectory"]
    operations = trajectoryToOperations(trajectory)
    objectives = result["objectives"]

    return {
        "N": N,
        "lamb": lamb,
        "status": result["status"],
        "iterations": result["iterations"],
        "finalLoss": float(result["losses"][-1]),
        "finalObjective": float(objectives[-1]) if objectives is not None else float(result["losses"][-1]),
        "reachedTarget": toSequence(trajectory[-1]) == targetSequence,
        "minValue": float(np.min(trajectory)),
        "maxValue": float(np.max(trajectory)),
        "leftValidRange": bool(np.min(trajectory) < -1e-12 or np.max(trajectory) > 1 + 1e-12),
        "discreteOperations": len(operations),
        "optimalOperations": optimalOperations(initialSequence, targetSequence),
        "operations": operations,
    }


# ---------------------------------------------------------------------------
# Functions that answer the questions of the project (Part III)
# ---------------------------------------------------------------------------

def lossEqualsHammingDistance(trials: int = 1000, length: int = 30, seed: int = 0) -> bool:
    rng = np.random.default_rng(seed)
    for _ in range(trials):
        a = rng.integers(0, 2, length).astype(float)
        b = rng.integers(0, 2, length).astype(float)
        if loss(a, b) != float(np.sum(a != b)):
            return False
    return True

def illustrateNegativeValues(etas: list[float], iterations: int = 8) -> dict:
    curves = {}
    for eta in etas:
        result = gradientDescent("1", "0", N=eta, maxIterations=iterations, epsConverge=0.0)
        values = result["trajectory"][:, 0]
        curves[eta] = {
            "factor": 1.0 - 2.0 * eta,
            "status": result["status"],
            "values": values.tolist(),
            "becomesNegative": bool(np.min(values) < 0),
        }
    return curves

def compareConsecutiveVsScattered() -> dict:
    patterns = {
        "one block      11110000": [1, 1, 1, 1, 0, 0, 0, 0],
        "two blocks     11001100": [1, 1, 0, 0, 1, 1, 0, 0],
        "scattered      10101010": [1, 0, 1, 0, 1, 0, 1, 0],
    }
    return {name: cost(np.array(z, dtype=float)) for name, z in patterns.items()}

def gradientContributions(x: np.ndarray, y: np.ndarray, lam: float, i: int) -> dict:
    z = flipWeights(x, y)
    left = z[i - 1] if i > 0 else 0.0
    right = z[i + 1] if i < len(z) - 1 else 0.0
    dzdx = 2.0 * (x[i] - y[i])
    own = lam * dzdx * 4.0 * z[i]
    neighbours = lam * dzdx * (-2.0) * (left + right)
    loss_part = 2.0 * (x[i] - y[i])
    return {
        "lossPart": loss_part,
        "costPartOwn": own,
        "costPartNeighbours": neighbours,
        "total": loss_part + own + neighbours,
        "matchesJGradient": bool(np.isclose(loss_part + own + neighbours, JGradient(x, y, lam)[i])),
    }

def neighbourCoupling(x: np.ndarray, y: np.ndarray, lam: float, i: int, delta: float = 0.1) -> dict:
    base = JGradient(x, y, lam)[i]
    changes = {}
    for name, j in (("left", i - 1), ("right", i + 1)):
        moved = x.copy()
        moved[j] += delta
        changes[name] = float(JGradient(moved, y, lam)[i] - base)
    return changes

def checkGradient(trials: int = 50, seed: int = 0) -> float:
    rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(trials):
        length = int(rng.integers(3, 12))
        y = rng.integers(0, 2, length).astype(float)
        x = rng.uniform(-0.3, 1.3, length)
        lam = float(rng.uniform(0.1, 2.0))
        step = 1e-6
        numeric = np.array([(J(x + e, y, lam) - J(x - e, y, lam)) / (2 * step) for e in np.eye(length) * step])
        worst = max(worst, float(np.max(np.abs(JGradient(x, y, lam) - numeric))))
    return worst

def lambdaSweep(initialSequence: str, targetSequence: str, N: float, lambdas: list[float]) -> list[dict]:
    return [summarizeRun(initialSequence, targetSequence, N, lamb, maxIterations=1000) for lamb in lambdas]

def largestStableEta(initialSequence: str, targetSequence: str, lamb: float) -> float:
    largest = 0.0
    for eta in np.arange(0.02, 1.2, 0.02):
        if summarizeRun(initialSequence, targetSequence, float(eta), lamb, maxIterations=1000)["status"] == "converged":
            largest = round(float(eta), 2)
    return largest


# ---------------------------------------------------------------------------
# results.txt
# ---------------------------------------------------------------------------

def writeResults(path: str = "results.txt", seed: int = 42) -> str:
    rng = np.random.default_rng(seed)
    randomInitial = ''.join(rng.choice(['0', '1'], 64))
    randomTarget = ''.join(rng.choice(['0', '1'], 64))
    lines = []
    out = lines.append

    out("RESULTS - GRADIENT DESCENT (project, Part III)")
    out("=" * 60)
    out(f"Instance 'project': {PROJECT_INITIAL} -> {PROJECT_TARGET} (L=23, optimal cost {optimalOperations(PROJECT_INITIAL, PROJECT_TARGET)})")
    out(f"Instance 'random64': seed {seed}, L=64, optimal cost {optimalOperations(randomInitial, randomTarget)}")
    out("Convergence: loss < 1e-6. Discrete operations: iterates rounded at 0.5, each run of changed bits = 1 range flip.")

    out("\nIII-B  L(x) and the search for transformations")
    out("-" * 60)
    out(f"L(x) equals the Hamming distance for binary vectors (1000 random pairs checked): {lossEqualsHammingDistance()}")
    out("The greedy heuristic is therefore L(x) itself: a sequence of flips that reaches the target is a path along")
    out("which L decreases down to 0, and x = y is the only point with L = 0.")

    out("\nIII-C  Gradient descent without cost (lambda = 0)")
    out("-" * 60)
    small = gradientDescent("1000101", "1010100", N=0.25)
    out("Example 1000101 -> 1010100, N = 0.25: first transformations (difference vectors):")
    for step, delta in enumerate(small["transformations"][:3], start=1):
        out(f"  iteration {step}: {np.round(delta, 4).tolist()}")
    out(f"  status={small['status']}, iterations={small['iterations']}, operations={trajectoryToOperations(small['trajectory'])}")

    out("\nOne bit, start x=1, target y=0 (error multiplied by 1-2N each iteration):")
    out(f"{'N':>6} {'1-2N':>7} {'negative?':>10}  values (iterations 0..6)")
    for eta, curve in illustrateNegativeValues([0.1, 0.3, 0.5, 0.75, 0.9, 1.0, 1.05]).items():
        out(f"{eta:>6} {curve['factor']:>7.2f} {str(curve['becomesNegative']):>10}  {np.round(curve['values'][:7], 3).tolist()}")

    out("\nLearning-rate sweep on the project instance:")
    out(f"{'N':>6} {'status':>13} {'iter':>5} {'min x':>9} {'max x':>9} {'left [0,1]':>11} {'ops':>4}")
    for eta in [0.05, 0.1, 0.25, 0.45, 0.5, 0.55, 0.75, 0.95, 1.0, 1.05]:
        r = summarizeRun(PROJECT_INITIAL, PROJECT_TARGET, eta, 0.0, maxIterations=200)
        out(f"{eta:>6} {r['status']:>13} {r['iterations']:>5} {r['minValue']:>9.3f} {r['maxValue']:>9.3f} {str(r['leftValidRange']):>11} {r['discreteOperations']:>4}")

    out("\nIII-D i, ii  Weights z and cost C(z)")
    out("-" * 60)
    out("z_k = (dL/dx_k / 2)^2 = (x_k - y_k)^2 (smooth function of the gradient); C(z) = sum (z_{k+1} - z_k)^2, z_0 = z_{L+1} = 0.")
    out("C of the same number of active bits, consecutive vs scattered:")
    for name, value in compareConsecutiveVsScattered().items():
        out(f"  {name}: C = {value:g}")

    out("\nIII-D iii  Contribution of the adjacent transformations")
    out("-" * 60)
    x = np.array([0.2, 0.9, 0.6, 0.4, 0.7])
    y = np.zeros(5)
    out(f"x = {x.tolist()}, y = {y.tolist()}, lambda = 1, bit i = 2")
    for key, value in gradientContributions(x, y, 1.0, 2).items():
        out(f"  {key}: {value if isinstance(value, bool) else round(value, 4)}")
    for lam in (0.0, 1.0):
        change = neighbourCoupling(x, y, lam, 2)
        out(f"  lambda={lam}: change of dJ/dx_2 if x_1 moves +0.1: {change['left']:+.4f}; if x_3 moves +0.1: {change['right']:+.4f}")
    out(f"Gradient check (analytic vs finite differences), max error: {checkGradient():.2e}")

    out("\nIII-D iv  Minimisation of J for several lambda (N = 0.1)")
    out("-" * 60)
    lambdas = [0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
    for name, (initial, target) in {"project": (PROJECT_INITIAL, PROJECT_TARGET), "random64": (randomInitial, randomTarget)}.items():
        out(f"\nInstance {name}:")
        out(f"{'lambda':>7} {'status':>13} {'iter':>5} {'final L':>10} {'final J':>10} {'left [0,1]':>11} {'ops/optimal':>12}")
        for r in lambdaSweep(initial, target, 0.1, lambdas):
            out(f"{r['lamb']:>7} {r['status']:>13} {r['iterations']:>5} {r['finalLoss']:>10.2e} {r['finalObjective']:>10.2e} "
                f"{str(r['leftValidRange']):>11} {str(r['discreteOperations']) + '/' + str(r['optimalOperations']):>12}")

    out("\nLargest N (step 0.02) that still converges, project instance:")
    for lam in (0.0, 0.5, 1.0, 2.0):
        out(f"  lambda = {lam}: N <= {largestStableEta(PROJECT_INITIAL, PROJECT_TARGET, lam)}")

    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    return path

def main() -> int:
    print(writeResults("results.txt"))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())