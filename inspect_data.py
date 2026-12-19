import anndata as ad
from pathlib import Path

files = list(Path("datasets").rglob("*.h5ad"))

if not files:
    raise SystemExit("No h5ad files found inside datasets folder.")

for file in files:

    print("\nLoading dataset:", file.name)

    data = ad.read_h5ad(file, backed="r")

    try:

        print("\nDATASET INFORMATION")
        print("-----------------------------")

        print("Dataset shape:", data.shape)

        print("Number of cells:", data.n_obs)

        print("Number of features:", data.n_vars)

        print("\nCELL METADATA COLUMNS:")

        print(data.obs.columns.tolist())

        print("\nFEATURE METADATA COLUMNS:")

        print(data.var.columns.tolist())

        print("\nFIRST 10 FEATURE NAMES:")

        print(data.var_names[:10].tolist())

        print("\nAVAILABLE LAYERS:")

        print(list(data.layers.keys()))

        print("\nADDITIONAL METADATA:")

        print(list(data.uns.keys()))

        print("\nAVAILABLE CELL REPRESENTATIONS:")

        print(list(data.obsm.keys()))

        print("\nRAW DATA PRESENT:")

        print(data.raw is not None)

        print("\nPOSSIBLE PREDICTION LABELS:")

        possible_columns = [
            "cell_type",
            "cell_line",
            "phase",
            "cell_cycle",
            "cell_cycle_phase",
            "label",
            "condition",
            "split"
        ]

        for column in possible_columns:

            if column in data.obs.columns:

                print("\nColumn:", column)

                print(data.obs[column].value_counts().head(10))

    finally:

        data.file.close()