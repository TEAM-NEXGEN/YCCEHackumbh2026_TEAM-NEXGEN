import anndata as ad
import numpy as np
import re
from pathlib import Path

files = list(Path("datasets").rglob("*.h5ad"))

kfile = next(f for f in files if "k562" in f.name.lower())
rfile = next(f for f in files if "rpe1" in f.name.lower())

def load_file(file):
    return ad.read_h5ad(file)

k = load_file(kfile)
r = load_file(rfile)

genes = sorted(
    set(k.var_names).intersection(r.var_names)
)

def process(data):

    matrix = data[:, genes].X

    if hasattr(matrix, "toarray"):
        matrix = matrix.toarray()

    matrix = np.asarray(matrix, dtype=np.float32)

    if not np.isfinite(matrix).all():
        raise ValueError("Non-finite expression values found.")

    controls = []
    groups = {}

    for i, name in enumerate(data.obs_names):

        if "non-targeting" in name.lower():
            controls.append(i)
            continue

        ids = set(re.findall(r"ENSG\d+", name))

        if len(ids) == 1:
            target = next(iter(ids))
            groups.setdefault(target, []).append(i)

    if not controls:
        raise ValueError("No confirmed control labels found.")

    baseline = matrix[controls].mean(axis=0)

    profiles = {
        target: matrix[rows].mean(axis=0) - baseline
        for target, rows in groups.items()
    }

    return profiles

kp = process(k)
rp = process(r)

targets = sorted(set(kp).intersection(rp))

if len(targets) < 20:
    raise ValueError("Not enough matching perturbations.")

X = np.stack([kp[t] for t in targets])
Y = np.stack([rp[t] for t in targets])

rng = np.random.default_rng(42)
order = rng.permutation(len(targets))

split = int(len(targets) * 0.8)

train = order[:split]
test = order[split:]

xm = X[train].mean(axis=0)
ym = Y[train].mean(axis=0)

xc = X[train] - xm
yc = Y[train] - ym

slope = (
    (xc * yc).mean(axis=0)
    / ((xc * xc).mean(axis=0) + 0.1)
)

intercept = ym - slope * xm

prediction = X[test] * slope + intercept

rmse = np.sqrt(
    np.mean((prediction - Y[test]) ** 2)
)

mae = np.mean(
    np.abs(prediction - Y[test])
)

baseline_rmse = np.sqrt(
    np.mean(Y[test] ** 2)
)

mean_rmse = np.sqrt(
    np.mean((Y[test] - ym) ** 2)
)

np.savez(
    "crispri_transfer_model.npz",
    genes=np.array(genes),
    slope=slope,
    intercept=intercept,
    training_targets=np.array(targets)[train],
    testing_targets=np.array(targets)[test]
)

print("\nMODEL TRAINING COMPLETE")
print("Shared genes:", len(genes))
print("Matching perturbations:", len(targets))
print("Training perturbations:", len(train))
print("Testing perturbations:", len(test))
print("Model RMSE:", float(rmse))
print("Model MAE:", float(mae))
print("No-change baseline RMSE:", float(baseline_rmse))
print("Mean baseline RMSE:", float(mean_rmse))
print("Saved: crispri_transfer_model.npz")
