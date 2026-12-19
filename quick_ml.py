"""CellVerse: a quick, local dataset-source classifier and active-learning demo.

This is a computational demonstration on existing normalized pseudobulk
expression records. It does not predict interventions, cancer diagnosis,
treatment outcomes, or an individual cell's behavior.
"""
from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
SEED = 42
MAX_FEATURES = 1000
CLASSES = ["K-562 source", "RPE-1 source"]
FILES = [
    "K562_essential_normalized_bulk_01.h5ad",
    "rpe1_normalized_bulk_01.h5ad",
]
LIMITATION = (
    "Labels are inferred from the two source filenames. Rows are existing "
    "pseudobulk expression records, not individual cells. The row-level "
    "split does not validate generalization to new experiments, cell lines, "
    "or patients. This is not a virtual-cell response or cancer prediction model."
)


def locate_file(root, filename):
    matches = list((root / "datasets").rglob(filename))
    if len(matches) != 1:
        raise SystemExit(f"Expected one {filename} in datasets; found {len(matches)}.")
    return matches[0]


def load_records(root):
    import anndata as ad

    paths = [locate_file(root, name) for name in FILES]
    data = []
    try:
        for path in paths:
            print(f"Reading {path.name} ...", flush=True)
            data.append(ad.read_h5ad(path, backed="r"))

        for a in data:
            if not a.var_names.is_unique:
                raise ValueError("Feature identifiers are not unique; inspect these files first.")

        shared = sorted(set(data[0].var_names) & set(data[1].var_names))
        if not shared:
            raise ValueError("No matching feature identifiers between the files.")

        # Random, reproducible feature subset; no outcome-driven selection.
        rng = np.random.default_rng(SEED)
        genes = sorted(rng.choice(shared, size=min(MAX_FEATURES, len(shared)), replace=False).tolist())
        arrays, labels = [], []
        for label, a in zip(CLASSES, data):
            positions = a.var_names.get_indexer(genes)
            matrix = np.empty((a.n_obs, len(genes)), dtype=np.float32)

            # Read in chunks to avoid loading the complete matrix at once.
            for start in range(0, a.n_obs, 256):
                end = min(start + 256, a.n_obs)
                block = a.X[start:end, :][:, positions]
                if issparse(block):
                    block = block.toarray()
                matrix[start:end] = np.asarray(block, dtype=np.float32)
            matrix[~np.isfinite(matrix)] = np.nan
            arrays.append(matrix)
            labels.extend([label] * a.n_obs)
            print(f"  {a.n_obs} records, {a.n_vars} original features.", flush=True)

        print(f"Common features: {len(shared)}; using {len(genes)}.", flush=True)
        return np.vstack(arrays), np.asarray(labels), genes, len(shared)
    finally:
        for a in data:
            a.file.close()


def new_model():
    # Existing data are normalized; no additional count normalization/log1p.
    # Imputation and scaling are fitted on training records only.
    return make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(max_iter=400, solver="liblinear", random_state=SEED),
    )


def active_learning(X, y, training, validation):
    """Reveal already-known filename labels from a held-out training pool."""
    seed, pool = train_test_split(
        training, train_size=0.10, stratify=y[training], random_state=SEED
    )
    rng = np.random.default_rng(SEED)
    selected = seed.copy()
    random_selected = seed.copy()
    active_pool = pool.copy()
    random_pool = pool.copy()
    rows = []
    batch = min(40, len(pool) // 3)

    for round_no in range(4):
        active = new_model().fit(X[selected], y[selected])
        random_model = new_model().fit(X[random_selected], y[random_selected])
        rows.append({
            "round": round_no,
            "labeled_records": len(selected),
            "active_validation_balanced_accuracy": balanced_accuracy_score(
                y[validation], active.predict(X[validation])
            ),
            "random_validation_balanced_accuracy": balanced_accuracy_score(
                y[validation], random_model.predict(X[validation])
            ),
        })
        print(f"Active-learning demonstration: round {round_no}, {len(selected)} known labels.", flush=True)
        if round_no == 3 or batch == 0:
            break
        # Select uncertain *record indices* only; never recommend interventions.
        uncertainty = 1 - active.predict_proba(X[active_pool]).max(axis=1)
        chosen = np.argsort(-uncertainty)[:batch]
        selected = np.concatenate([selected, active_pool[chosen]])
        active_pool = np.delete(active_pool, chosen)
        random_chosen = rng.choice(len(random_pool), size=batch, replace=False)
        random_selected = np.concatenate([random_selected, random_pool[random_chosen]])
        random_pool = np.delete(random_pool, random_chosen)
    return rows


def run_model(root, X, y, genes, n_shared):
    models_dir, results_dir = root / "models", root / "results"
    models_dir.mkdir(exist_ok=True)
    results_dir.mkdir(exist_ok=True)
    indices = np.arange(len(y))
    development, test = train_test_split(
        indices, test_size=0.20, stratify=y, random_state=SEED
    )
    training, validation = train_test_split(
        development, test_size=0.25, stratify=y[development], random_state=SEED
    )
    print("Training baseline model ...", flush=True)
    model = new_model().fit(X[training], y[training])
    predicted = model.predict(X[test])
    probabilities = model.predict_proba(X[test])
    report = {
        "task": "Source-dataset classification (educational demonstration)",
        "limitation": LIMITATION,
        "records": int(len(y)),
        "source_counts": {label: int((y == label).sum()) for label in CLASSES},
        "shared_features": int(n_shared),
        "features_used": len(genes),
        "train_records": len(training),
        "validation_records": len(validation),
        "test_records": len(test),
        "test_accuracy": float(accuracy_score(y[test], predicted)),
        "test_balanced_accuracy": float(balanced_accuracy_score(y[test], predicted)),
        "test_macro_f1": float(f1_score(y[test], predicted, average="macro")),
        "confusion_labels": CLASSES,
        "confusion_matrix": confusion_matrix(y[test], predicted, labels=CLASSES).tolist(),
        "classification_report": classification_report(
            y[test], predicted, labels=CLASSES, output_dict=True, zero_division=0
        ),
    }
    joblib.dump({"pipeline": model, "feature_ids": genes, "task": report["task"], "limitation": LIMITATION},
                models_dir / "cellverse_source_model.joblib")

    report["active_learning"] = active_learning(X, y, training, validation)
    pd.DataFrame(report["active_learning"]).to_csv(results_dir / "active_learning.csv", index=False)
    with (results_dir / "metrics.json").open("w", encoding="utf-8") as out:
        json.dump(report, out, indent=2, ensure_ascii=False)

    examples = [
        {"record": f"Held-out record {i + 1}", "known_source": str(y[idx]),
         "predicted_source": str(predicted[i]),
         "model_scores": {str(label): float(p) for label, p in zip(model.classes_, probabilities[i])}}
        for i, idx in enumerate(test[:12])
    ]
    with (results_dir / "sample_predictions.json").open("w", encoding="utf-8") as out:
        json.dump(examples, out, indent=2)

    print("\n--- CELLVERSE ML DEMO RESULTS ---")
    print(f"Records: {len(y)}")
    print(f"Training / validation / test: {len(training)} / {len(validation)} / {len(test)}")
    print(f"Source-classification test accuracy: {report['test_accuracy']:.2%}")
    print(f"Balanced accuracy: {report['test_balanced_accuracy']:.2%}")
    print(f"Macro F1: {report['test_macro_f1']:.3f}")
    print("Saved: models/cellverse_source_model.joblib")
    print("Saved: results/metrics.json")
    print("Saved: results/active_learning.csv")
    print("Saved: results/sample_predictions.json")
    print("Limit:", LIMITATION)
    return report


if __name__ == "__main__":
    X, y, genes, n_shared = load_records(ROOT)
    run_model(ROOT, X, y, genes, n_shared)
