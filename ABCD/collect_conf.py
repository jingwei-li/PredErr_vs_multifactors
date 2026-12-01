from pathlib import Path
import argparse

from scipy.io import loadmat
import datalad.api as dl
import numpy as np
import pandas as pd


def read_data(data_file: Path, usecols: list, subjects: list, str_col: list = []) -> pd.DataFrame:
    dtypes = {"subjectkey": str}
    dtypes.update({col: float for col in usecols})
    dtypes.update({col: str for col in str_col})
    data = pd.read_table(
        data_file, usecols=usecols+["subjectkey"], dtype=dtypes, index_col="subjectkey",
        skiprows=[1])
    data = data.groupby(data.index).first()
    data = data.loc[data.index.isin(subjects)]
    return data


def read_icv(fs_stats_file: Path, fs_dir: Path) -> float:
    dl.get(fs_stats_file, dataset=fs_dir)
    with open(fs_stats_file, "r") as f:
        for line in f.read().splitlines():
            if "Estimated Total Intracranial Volume" in line:
                icv = float(line.split(", ")[3])
    dl.drop(fs_stats_file, dataset=fs_dir, reckless="kill")
    return icv


def read_motion(
        func_dir: Path, sub_dir: Path, subject: str, ses: str, runs: list) -> tuple[float, ...]:
    fd_runs = np.zeros(len(runs))
    dvars_runs = np.zeros(len(runs))
    for run_i, run in enumerate(runs):
        mt_file = Path(func_dir, f"{subject}_{ses}_task-rest_{run}_desc-confounds_timeseries.tsv")
        dl.get(mt_file, dataset=sub_dir)
        motion = pd.read_table(mt_file)
        if "non_steady_state_outlier00" in motion.columns:
            frame_start = int(motion["non_steady_state_outlier00"].sum())
        else:
            frame_start = 0
        fd_runs[run_i] = np.mean(motion["rmsd"].iloc[frame_start:])
        dvars_runs[run_i] = np.mean(motion["dvars"].iloc[frame_start:])
        dl.drop(mt_file, dataset=sub_dir, reckless="kill")
    return fd_runs.mean(), dvars_runs.mean()


parser = argparse.ArgumentParser(
    description="Get the final subject list with phenotypes and cross-vaidation indices")
parser.add_argument("--pheno_dir", help="Asbolute path to phenotype directory")
parser.add_argument("--sublist", help="Absoulte path to subject list")
parser.add_argument("--out_dir", help="Absolute path to output directory")
parser.add_argument("--euler_dir", help="Absolute path to Euler characteristic output directory")
parser.add_argument("--fs_dir", help="Absolute path to freesurfer dataset")
parser.add_argument("--fp_dir", help="Absolute path to fmriprep dataset")
parser.add_argument("--censor_mat", help="Absolute path to the censoring output .mat file")
args = parser.parse_args()

sublist = pd.read_csv(args.sublist, header=None).squeeze()
subjectkey = "NDAR_" + sublist.str.split("NDAR").str[1]
sub_info = pd.DataFrame(
    {"participant_id": sublist, "subjectkey": subjectkey}).set_index("subjectkey")

# Sociodemographic covariates: age, sex, parental education
lt_cols = ["interview_age", "sex", "site_id_l"]
lt = read_data(Path(args.pheno_dir, "abcd_lt01.txt"), lt_cols, subjectkey, ["sex", "site_id_l"])
pdem_cols = ["demo_prnt_ed_v2", "demo_prtnr_ed_v2"]
pdem = read_data(Path(args.pheno_dir, "pdem02.txt"), pdem_cols, subjectkey)
pdem = pdem.loc[(pdem["demo_prnt_ed_v2"] <= 21) & (pdem["demo_prtnr_ed_v2"] <= 21)]

# All phenotype data
pheno_data = pd.concat([sub_info, lt, pdem], axis="columns").dropna()

# Individual characteristics and confound columns
ic_cols = ["interview_age", "site_id_l", "ICV", "FD", "DVARS", "Euler"]
conf_cols = ic_cols + ["sex"]

# Separate sex columns
new_data = pd.get_dummies(pheno_data["sex"]).astype(int)
for c in new_data.columns:
    pheno_data["sex"+'_'+c] = new_data[c]
    ic_cols.append("sex"+'_'+c)
pheno_data["sex"] = pheno_data["sex"].astype("category").cat.codes

# Separate parental education columns
new_data = pd.get_dummies(pheno_data["demo_prnt_ed_v2"]).astype(int)
for c in new_data.columns:
    pheno_data["prnt_ed"+'_'+str(c)] = new_data[c]
    ic_cols.append("prnt_ed"+'_'+str(c))
new_data = pd.get_dummies(pheno_data["demo_prtnr_ed_v2"]).astype(int)
for c in new_data.columns:
    pheno_data["prtnr_ed"+'_'+str(c)] = new_data[c]
    ic_cols.append("prtnr_ed"+'_'+str(c))

# Euler characteristic for all subjects
lh_euler = pd.read_table(Path(args.euler_dir, "lh_Euler.allsub.txt"), header=None).squeeze()
rh_euler = pd.read_table(Path(args.euler_dir, "rh_Euler.allsub.txt"), header=None).squeeze()
euler = (lh_euler + rh_euler) / 2

# Center Euler characteristic by site
for site in lt["site_id_l"].dropna().unique():
    site_ind = np.where(lt["site_id_l"] == site)[0]
    euler[site_ind] = euler[site_ind] - euler[site_ind].median()

# Imaging covariates: ICV, FD, DVARS, Euler
imag = {"ICV": {}, "FD": {}, "DVARS": {}, "Euler": {}}
censor = loadmat(args.censor_mat)
for subject_i, subject in sublist.items():
    print(subject_i, subject)

    # ICV
    fs_stats_file = Path(args.fs_dir, subject, "stats", "aseg.stats")
    imag["ICV"][subject] = read_icv(fs_stats_file, Path(args.fs_dir, subject))

    # FD & DVARS
    func_dir = Path(args.fp_dir, subject, "ses-baselineYear1Arm1", "func")
    subject_i = np.where(censor["subjects_all"][:, 0] == subject)
    runs = np.concatenate(censor["pass_runs"][:, subject_i][0][0][0][0]).tolist()
    imag["FD"][subject], imag["DVARS"][subject] = read_motion(
        func_dir, Path(args.fp_dir, subject), subject, "ses-baselineYear1Arm1", runs)

    # Euler
    imag["Euler"][subject] = euler[subject_i]
imag_data = pd.DataFrame(imag)
subjectkey = "NDAR_" + imag_data.index.str.split("NDAR").str[1]
imag_data = imag_data.set_index(subjectkey)

# All data
pheno_data = pd.concat([pheno_data, imag_data], axis="columns").dropna()

# Confounds for prediction
pheno_data[["participant_id"]+conf_cols].to_csv(Path(args.out_dir, "ABCD_conf.csv"), index=None)

# Individual characteristics
pheno_data[["participant_id"]+ic_cols].to_csv(Path(args.out_dir, "ABCD_ic.csv"), index=None)
