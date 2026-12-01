from pathlib import Path
import argparse

from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import pandas as pd
import numpy as np


def find_key(data_dict: dict, targets: list):
    for key, items in data_dict.items():
        if not set(targets).isdisjoint(items):
            return key
    return None

parser = argparse.ArgumentParser(
    description="Cluster prediction errors based on correlation and compute summary error values",
    formatter_class=lambda prog: argparse.ArgumentDefaultsHelpFormatter(prog, width=100))
parser.add_argument("--dataset", type=str, help="dataset name")
parser.add_argument("--method", type=str, help="algorithm used for prediction (SVR or KRR)")
parser.add_argument("--colloq_txt", type=Path, help="absolute path to colloquial name list")
parser.add_argument("--err_dir", type=Path, help="absolute path to prediction error results")
parser.add_argument("--out_dir", type=Path, help="absolute path to output directory")
args = parser.parse_args()

# Read colloquial name list and prediction error results
colloq = pd.read_table(args.colloq_txt, header=None).squeeze()
corr = pd.read_csv(Path(args.err_dir, f"corr_PredErr_{args.method}.csv"))
err = pd.read_csv(Path(args.err_dir, f"PredErr_{args.method}.csv")).dropna()

# Clustering based on (absolute) correlation of prediction errors
corr_thr = corr.loc[np.abs(corr["Error correlation"]) >= 0.5]
clusters = {}
cluster_i = 1
for _, corr_row in corr_thr.iterrows():
    phenos = corr_row["Behavior pair"].split(", ")
    cluster = find_key(clusters, phenos)
    if cluster:
        clusters[cluster] = list(set(clusters[cluster] + phenos))
    else: # cluster == None, add a new cluster
        clusters[f"class {cluster_i}"] = phenos
        cluster_i += 1

# Merge clusters with overlapping phenotypes
cluster_final = list(clusters.keys())
for i in range(1, cluster_i-1):
    for j in range(i+1, cluster_i):
        class_i = clusters[f"class {i}"]
        class_j = clusters[f"class {j}"]
        if set(class_i).intersection(class_j):
            class_i = list(set(class_i + class_j))
            if f"class {j}" in cluster_final:
                cluster_final.remove(f"class {j}")
clusters_final = {key: clusters[key] for key in cluster_final}
clusters_pd = pd.DataFrame.from_dict(clusters_final, orient="index").T
clusters_pd.columns = [f"class {i+1}" for i in range(len(clusters_pd.columns))]
clusters_pd.to_csv(Path(args.out_dir, f"behavior_cls_{args.method}_above0.5.csv"))

# Compute summary error for each cluster
err_sign = {}
err_sign_var = {}
err_abs = {}
err_abs_var = {}
for cluster, series in clusters_pd.items():
    phenos_ind = colloq.loc[colloq.isin(series.dropna())].index
    err_cluster = err.iloc[:, phenos_ind]
    err_std = StandardScaler().fit_transform(err_cluster)

    # Top component of signed error
    pca = PCA(n_components=1)
    err_sign_pca = pca.fit_transform(err_std)
    err_sign[cluster] = err_sign_pca[:, 0]
    err_sign_var[cluster] = pca.explained_variance_ratio_
    print(f"Top component (signed) for {cluster} explained {err_sign_var[cluster]} variance")

    # Top component of absolute error
    pca = PCA(n_components=1)
    err_abs_pca = pca.fit_transform(np.abs(err_std))
    err_abs[cluster] = err_abs_pca[:, 0]
    err_abs_var[cluster] = pca.explained_variance_ratio_
    print(f"Top component (absolute) for {cluster} explained {err_abs_var[cluster]} variance")

# Save summary errors and explained variance
pd.DataFrame(err_sign).to_csv(Path(args.out_dir, f"summary_err_sign_{args.method}.csv"), index=False)
pd.DataFrame(err_sign_var).T.to_csv(Path(args.out_dir, f"pca_var_sign_{args.method}.csv"))
pd.DataFrame(err_abs).to_csv(Path(args.out_dir, f"summary_err_abs_{args.method}.csv"), index=False)
pd.DataFrame(err_abs_var).T.to_csv(Path(args.out_dir, f"pca_var_abs_{args.method}.csv"))
