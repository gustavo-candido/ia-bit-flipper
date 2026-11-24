# Description:
#   Part III of the project: continuous optimisation of the bit-flip problem with
#   Gradient Descent. A binary sequence is mapped to a vector x in [0, 1]^L
#   (the k-th bit becomes the continuous variable x_k, fuzzy-logic style) and the
#   target sequence is the vector y. The sequence of transformations is the
#   sequence of difference vectors between consecutive iterations.
#
#   Loss                 L(x) = sum_k (x_k - y_k)^2                     (eq. 1)
#   Gradient             dL/dx_k = 2 (x_k - y_k)
#   Transformation       z = f(grad L(x))   weight of the change of each bit
#   weights z            - "abs"    f(g) = |g| / 2     (not smooth at g = 0)
#                        - "square" f(g) = (g / 2)^2   (smooth)
#   Cost C(z)            penalises transformations that are not consecutive:
#                        differences between neighbouring weights, with z_0 = z_{L+1} = 0
#                        - "l2" C = sum (z_{k+1} - z_k)^2   (smooth)
#                        - "l1" C = sum |z_{k+1} - z_k|     (total variation, not smooth)
#   Objective            J(x) = L(x) + lambda * C(z(x))
#   Chain rule           dJ/dx_i = 2 (x_i - y_i)
#                                  + 2 lambda f'(g_i) [phi'(z_i - z_{i-1}) - phi'(z_{i+1} - z_i)]
#                        so the update of x_i depends on z_{i-1} and z_{i+1}, that is, on
#                        x_{i-1} and x_{i+1} (the cost of the adjacent transformations).
#
# Run:
#   python code/gradient.py                       one run with the default parameters
#                                                 (instance of the project description)
#   python code/gradient.py --initial 1000101 --target 1010100 --eta 0.2 --lambda 0.5
#   python code/gradient.py --experiments         all the experiments of items III-C and III-D;
#                                                 results are written to output/gradient/*.json
#   python code/gradient.py --check               numerical check of the analytic gradient
# Parameter descriptions:
#   --initial / --target  binary sequences (same length).
#   --eta                 learning rate.
#   --lambda              weight of the cost C(z) (0 = plain gradient descent, item III-C).
#   --z                   transformation weights: abs or square.
#   --cost                cost function: l2 or l1.
#   --iterations          maximum number of iterations.
#   --tolerance           stop when L(x) falls below this value.
# After running --experiments, execute plotter.py gradient to build the figures.

from __future__ import annotations
from pathlib import Path
import argparse
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "output" / "gradient"

PROJECT_INITIAL = "00001001000011001100111"
PROJECT_TARGET = "00000000000000000000000"

Z_MODES = ["abs", "square"]
COST_MODES = ["l2", "l1"]

DIVERGENCE_LIMIT = 1e6  # |x_k| above this value is considered a divergence


def toVector(sequence: str) -> np.ndarray:
    """Fuzzy mapping of the bits of a sequence to values x_k in [0, 1]."""
    return np.array([float(bit) for bit in sequence], dtype=float)


def toSequence(x: np.ndarray, threshold: float = 0.5) -> str:
    """Defuzzification: x_k >= threshold becomes bit 1."""
    return ''.join('1' if value >= threshold else '0' for value in x)


def loss(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.sum((x - y) ** 2))


def lossGradient(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return 2.0 * (x - y)


def transformWeights(gradient: np.ndarray, zMode: str = "abs") -> np.ndarray:
    """z = f(grad L): weight (or probability) of the transformation of each bit."""
    if zMode == "abs":
        return np.abs(gradient) / 2.0
    if zMode == "square":
        return (gradient / 2.0) ** 2
    raise ValueError(f"zMode must be one of {Z_MODES}")


def transformWeightsDerivative(gradient: np.ndarray, zMode: str = "abs") -> np.ndarray:
    """f'(g). For zMode='abs' the sub-gradient 0 is used at g = 0."""
    if zMode == "abs":
        return np.sign(gradient) / 2.0
    if zMode == "square":
        return gradient / 2.0
    raise ValueError(f"zMode must be one of {Z_MODES}")


def _phi(differences: np.ndarray, costMode: str) -> np.ndarray:
    if costMode == "l2":
        return differences ** 2
    if costMode == "l1":
        return np.abs(differences)
    raise ValueError(f"costMode must be one of {COST_MODES}")


def _phiDerivative(differences: np.ndarray, costMode: str) -> np.ndarray:
    if costMode == "l2":
        return 2.0 * differences
    if costMode == "l1":
        return np.sign(differences)
    raise ValueError(f"costMode must be one of {COST_MODES}")


def cost(z: np.ndarray, costMode: str = "l2") -> float:
    """C(z): penalty of the changes between neighbouring weights (zero padded).
    If z is binary, the l1 version is 2 x (number of blocks of consecutive ones),
    that is, twice the cost of the optimal sequence of range flips."""
    padded = np.concatenate(([0.0], z, [0.0]))
    return float(np.sum(_phi(np.diff(padded), costMode)))


def costGradient(z: np.ndarray, costMode: str = "l2") -> np.ndarray:
    """dC/dz_i = phi'(z_i - z_{i-1}) - phi'(z_{i+1} - z_i)."""
    padded = np.concatenate(([0.0], z, [0.0]))
    derivative = _phiDerivative(np.diff(padded), costMode)
    return derivative[:-1] - derivative[1:]


def objective(x: np.ndarray, y: np.ndarray, lam: float, zMode: str = "abs", costMode: str = "l2") -> float:
    """J(x) = L(x) + lambda C(z(x))."""
    z = transformWeights(lossGradient(x, y), zMode)
    return loss(x, y) + lam * cost(z, costMode)


def objectiveGradient(x: np.ndarray, y: np.ndarray, lam: float, zMode: str = "abs", costMode: str = "l2") -> np.ndarray:
    """grad J(x) = grad L(x) + lambda (dz/dx)^T grad_z C(z) (chain rule).

    z_k = f(g_k) and g_k = 2 (x_k - y_k), so dz_k/dx_k = 2 f'(g_k) and the other
    derivatives dz_k/dx_i (i != k) are zero. grad_z C(z) at position i depends on
    z_{i-1} and z_{i+1}, which is how the neighbouring transformations reach x_i."""
    gradient = lossGradient(x, y)
    if lam == 0:
        return gradient

    z = transformWeights(gradient, zMode)
    dzdx = 2.0 * transformWeightsDerivative(gradient, zMode)
    return gradient + lam * dzdx * costGradient(z, costMode)


def gradientDescent(
        x0: np.ndarray,
        y: np.ndarray,
        eta: float,
        lam: float = 0.0,
        zMode: str = "abs",
        costMode: str = "l2",
        maxIterations: int = 500,
        tolerance: float = 1e-10
    ) -> dict:
    """x_i <- x_i - eta dJ/dx_i. With lam = 0 this is the plain update of item III-C.

    Returns the trajectory (iterations + 1 vectors), the transformations (the
    difference vectors between consecutive iterations, one per iteration), the
    history of L and J and how the run ended: 'converged', 'maxIterations' or
    'diverged'."""
    x = x0.astype(float).copy()
    trajectory = [x.copy()]
    losses = [loss(x, y)]
    objectives = [objective(x, y, lam, zMode, costMode)]
    status = "maxIterations"

    for _ in range(maxIterations):
        x = x - eta * objectiveGradient(x, y, lam, zMode, costMode)

        if not np.all(np.isfinite(x)) or np.max(np.abs(x)) > DIVERGENCE_LIMIT:
            status = "diverged"
            break

        trajectory.append(x.copy())
        losses.append(loss(x, y))
        objectives.append(objective(x, y, lam, zMode, costMode))

        if losses[-1] < tolerance:
            status = "converged"
            break

    trajectory = np.array(trajectory)

    return {
        "status": status,
        "iterations": len(trajectory) - 1,
        "trajectory": trajectory,
        "transformations": np.diff(trajectory, axis=0),
        "losses": np.array(losses),
        "objectives": np.array(objectives),
    }


def contiguousRanges(mask: np.ndarray) -> list[tuple[int, int]]:
    """Maximal runs of True in a boolean vector, as half-open ranges [begin, end)."""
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
    """Discretises the trajectory: at every iteration the vector is rounded to a
    bit sequence and each maximal run of bits that changed is one range flip of
    cost 1 (flip of 1 bit or of n consecutive bits). The number of operations
    is directly comparable with the BFS / Greedy cost."""
    bits = np.array([[1 if value >= threshold else 0 for value in x] for x in trajectory])
    operations = []
    for step in range(1, len(bits)):
        changed = bits[step] != bits[step - 1]
        for begin, end in contiguousRanges(changed):
            operations.append({"iteration": step, "begin": begin, "end": end})
    return operations


def supportBlocks(transformation: np.ndarray, relativeThreshold: float = 0.01) -> int:
    """Number of runs of consecutive bits that are actually being changed by one
    iteration (|delta_k| above 1% of the largest change)."""
    largest = np.max(np.abs(transformation))
    if largest == 0:
        return 0
    return len(contiguousRanges(np.abs(transformation) > relativeThreshold * largest))


def optimalCost(initialSequence: str, targetSequence: str) -> int:
    """Optimal number of range flips (BFS cost) = number of blocks of mismatches."""
    return len(contiguousRanges(toVector(initialSequence) != toVector(targetSequence)))


def summarizeRun(
        initialSequence: str,
        targetSequence: str,
        eta: float,
        lam: float,
        zMode: str,
        costMode: str,
        maxIterations: int = 500,
        tolerance: float = 1e-10,
        keepTrajectory: bool = False
    ) -> dict:
    """Runs the gradient descent and returns a JSON-friendly summary."""
    x0 = toVector(initialSequence)
    y = toVector(targetSequence)
    result = gradientDescent(x0, y, eta, lam, zMode, costMode, maxIterations, tolerance)

    trajectory = result["trajectory"]
    operations = trajectoryToOperations(trajectory)
    finalSequence = toSequence(trajectory[-1])
    active = [supportBlocks(delta) for delta in result["transformations"]]

    summary = {
        "initialSequence": initialSequence,
        "targetSequence": targetSequence,
        "sequenceLength": len(initialSequence),
        "eta": eta,
        "lambda": lam,
        "zMode": zMode,
        "costMode": costMode,
        "status": result["status"],
        "iterations": result["iterations"],
        "finalLoss": float(result["losses"][-1]),
        "finalObjective": float(result["objectives"][-1]),
        "reachedTarget": finalSequence == targetSequence,
        "finalSequence": finalSequence,
        "minValue": float(np.min(trajectory)),
        "maxValue": float(np.max(trajectory)),
        "leftValidRange": bool(np.min(trajectory) < -1e-12 or np.max(trajectory) > 1 + 1e-12),
        "discreteOperations": len(operations),
        "optimalOperations": optimalCost(initialSequence, targetSequence),
        "meanSupportBlocks": float(np.mean(active)) if active else 0.0,
        "operations": operations,
        "losses": result["losses"].tolist(),
        "objectives": result["objectives"].tolist(),
    }

    if keepTrajectory:
        summary["trajectory"] = np.round(trajectory, 6).tolist()
        summary["transformations"] = np.round(result["transformations"], 6).tolist()

    return summary


def illustrateNegativeValues(
        etas: list[float],
        x0: float = 1.0,
        y: float = 0.0,
        iterations: int = 12
    ) -> dict:
    """Item III-C: for a single bit, x <- x - eta * 2 (x - y) = (1 - 2 eta) x + 2 eta y, so the
    error e = x - y is multiplied by (1 - 2 eta) at every iteration. For eta > 1/2 the factor is
    negative: starting at x = 1 with target y = 0, the first iterate is 1 - 2 eta < 0 and the
    iterates oscillate around y (|1 - 2 eta| < 1 for eta < 1, i.e. damped, and divergent for eta > 1)."""
    curves = {}
    for eta in etas:
        values = [x0]
        for _ in range(iterations):
            values.append(values[-1] - eta * 2.0 * (values[-1] - y))
        curves[str(eta)] = {
            "eta": eta,
            "factor": 1.0 - 2.0 * eta,
            "values": values,
            "becomesNegative": bool(min(values) < 0),
        }
    return curves


def checkGradient(trials: int = 20, seed: int = 0) -> bool:
    """Compares the analytic gradient of J with central finite differences and checks
    that, for lambda > 0, dJ/dx_i depends on x_{i-1} and x_{i+1} (and not for lambda = 0)."""
    rng = np.random.default_rng(seed)
    allGood = True

    for zMode in Z_MODES:
        for costMode in COST_MODES:
            worst = 0.0
            for _ in range(trials):
                length = int(rng.integers(3, 12))
                y = rng.integers(0, 2, length).astype(float)
                x = rng.uniform(-0.3, 1.3, length)
                lam = float(rng.uniform(0.1, 2.0))
                analytic = objectiveGradient(x, y, lam, zMode, costMode)
                numeric = np.zeros(length)
                step = 1e-6
                for i in range(length):
                    plus, minus = x.copy(), x.copy()
                    plus[i] += step
                    minus[i] -= step
                    numeric[i] = (objective(plus, y, lam, zMode, costMode) - objective(minus, y, lam, zMode, costMode)) / (2 * step)
                worst = max(worst, float(np.max(np.abs(analytic - numeric))))
            good = worst < 1e-4
            allGood = allGood and good
            print(f"gradient check z={zMode:6s} cost={costMode}: max |analytic - numeric| = {worst:.2e} {'OK' if good else 'FAIL'}")

    # coupling between neighbours (item III-C-iii)
    y = np.zeros(5)
    x = np.array([0.2, 0.9, 0.6, 0.4, 0.7])
    for lam in (0.0, 1.0):
        perturbed = x.copy()
        perturbed[3] += 0.1  # change x_3 and look at the gradient component of x_2
        change = objectiveGradient(perturbed, y, lam, "square", "l2")[2] - objectiveGradient(x, y, lam, "square", "l2")[2]
        print(f"coupling: lambda={lam}: change of dJ/dx_2 when x_3 changes by 0.1 = {change:+.4f}")
        allGood = allGood and ((abs(change) < 1e-12) == (lam == 0.0))

    return allGood


def saveJson(name: str, data: dict | list) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = OUTPUT_DIR / f"{name}.json"
    with filename.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    return filename


def runExperiments(seed: int = 42) -> None:
    """All the experiments of items III-C and III-D, saved in output/gradient/."""
    rng = np.random.default_rng(seed)
    randomInitial = ''.join(rng.choice(['0', '1'], 64))
    randomTarget = ''.join(rng.choice(['0', '1'], 64))

    instances = {
        "project": (PROJECT_INITIAL, PROJECT_TARGET),
        "random64": (randomInitial, randomTarget),
    }

    # III-C: single bit illustration of the oscillation / negative values
    etas = [0.1, 0.3, 0.5, 0.75, 0.9, 1.0, 1.05]
    print(saveJson("negative_values", illustrateNegativeValues(etas)))

    # III-C: learning rate sweep on the project instance (no cost)
    etaSweep = [summarizeRun(*instances["project"], eta, 0.0, "abs", "l2", maxIterations=200)
                for eta in [0.05, 0.1, 0.25, 0.45, 0.5, 0.55, 0.75, 0.95, 1.0, 1.05]]
    print(saveJson("eta_sweep", etaSweep))

    # III-D: lambda sweep for every combination of z / C, on both instances
    lambdas = [0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
    for instanceName, (initial, target) in instances.items():
        sweep = []
        for zMode in Z_MODES:
            for costMode in COST_MODES:
                for lam in lambdas:
                    sweep.append(summarizeRun(initial, target, 0.1, lam, zMode, costMode,
                                              maxIterations=1000, keepTrajectory=(instanceName == "project" and lam in (0.0, 1.0))))
        print(saveJson(f"lambda_sweep_{instanceName}", sweep))

    # III-D: stability: for the same lambda, the largest eta that still converges
    stability = []
    for zMode in Z_MODES:
        for costMode in COST_MODES:
            for lam in [0.0, 0.5, 1.0, 2.0]:
                largest = 0.0
                for eta in np.arange(0.02, 1.2, 0.02):
                    run = summarizeRun(*instances["project"], float(eta), lam, zMode, costMode, maxIterations=1000)
                    if run["status"] == "converged":
                        largest = float(eta)
                stability.append({"zMode": zMode, "costMode": costMode, "lambda": lam, "largestConvergentEta": round(largest, 2)})
    print(saveJson("stability", stability))


def main() -> int:
    parser = argparse.ArgumentParser(description="Gradient descent for the bit-flip problem.")
    parser.add_argument("--initial", default=PROJECT_INITIAL)
    parser.add_argument("--target", default=PROJECT_TARGET)
    parser.add_argument("--eta", type=float, default=0.1)
    parser.add_argument("--lambda", dest="lam", type=float, default=0.0)
    parser.add_argument("--z", dest="zMode", choices=Z_MODES, default="abs")
    parser.add_argument("--cost", dest="costMode", choices=COST_MODES, default="l2")
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--tolerance", type=float, default=1e-10)
    parser.add_argument("--experiments", action="store_true")
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()

    if options.check:
        return 0 if checkGradient() else 1

    if options.experiments:
        runExperiments()
        return 0

    if len(options.initial) != len(options.target):
        parser.error("initial and target sequences must have the same length")

    summary = summarizeRun(
        options.initial, options.target, options.eta, options.lam,
        options.zMode, options.costMode, options.iterations, options.tolerance)

    shown = {key: value for key, value in summary.items() if key not in ("losses", "objectives", "operations")}
    print(json.dumps(shown, indent=2))
    print("operations (iteration, range [begin, end)):", [(op["iteration"], op["begin"], op["end"]) for op in summary["operations"]])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
