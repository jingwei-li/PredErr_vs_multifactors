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


parser = argparse.ArgumentParser(
    description="Get the final subject list with phenotypes and cross-vaidation indices")
parser.add_argument("--pheno_dir", help="Asbolute path to phenotype directory")
parser.add_argument("--colloq_csv", help="Absolute path to the colloquial names csv")
parser.add_argument("--sublist_txt", help="Absoulte path to a starting subject list")
parser.add_argument("--out_dir", help="Absolute path to output directory")
args = parser.parse_args()

sublist = pd.read_table(args.sublist_txt, header=None).squeeze()
subjectkey = "NDAR_" + sublist.str.split("NDAR").str[1]
sub_info = pd.DataFrame(
    {"participant_id": sublist, "subjectkey": subjectkey}).set_index("subjectkey")
colloq = pd.read_csv(args.colloq_csv).squeeze().to_dict()
pheno_cols = list(colloq.values())

# Cognition
tbss_cols = [
    "nihtbx_flanker_uncorrected", "nihtbx_list_uncorrected", "nihtbx_cardsort_uncorrected",
    "nihtbx_reading_uncorrected", "nihtbx_pattern_uncorrected", "nihtbx_picture_uncorrected",
    "nihtbx_picvocab_uncorrected", "nihtbx_fluidcomp_uncorrected", "nihtbx_cryst_uncorrected",
    "nihtbx_totalcomp_uncorrected"]
tbss = read_data(Path(args.pheno_dir, "abcd_tbss01.txt"), tbss_cols, subjectkey)
ps_cols = ["pea_ravlt_sd_trial_vi_tc", "pea_ravlt_ld_trial_vii_tc", "pea_wiscv_trs"]
ps = read_data(Path(args.pheno_dir, "abcd_ps01.txt"), ps_cols, subjectkey)
lmt_cols = ["lmt_scr_perc_correct", "lmt_scr_rt_correct"]
lmt = read_data(Path(args.pheno_dir, "lmtp201.txt"), lmt_cols, subjectkey)

# Mental health
cbcl_cols = [
    "cbcl_scr_syn_anxdep_r", "cbcl_scr_syn_withdep_r", "cbcl_scr_syn_somatic_r",
    "cbcl_scr_syn_social_r", "cbcl_scr_syn_thought_r", "cbcl_scr_syn_attention_r",
    "cbcl_scr_syn_rulebreak_r", "cbcl_scr_syn_aggressive_r"]
cbcl = read_data(Path(args.pheno_dir, "abcd_cbcls01.txt"), cbcl_cols, subjectkey)
mhp = read_data(Path(args.pheno_dir, "abcd_mhp02.txt"), ["pgbi_p_ss_score"], subjectkey)
mhy_cols = [
    "pps_y_ss_number", "pps_y_ss_severity_score", "upps_y_ss_negative_urgency",
    "upps_y_ss_positive_urgency", "upps_y_ss_lack_of_planning", "upps_y_ss_lack_of_perseverance",
    "upps_y_ss_sensation_seeking", "bis_y_ss_bis_sum", "bis_y_ss_bas_rr", "bis_y_ss_bas_drive",
    "bis_y_ss_bas_fs"]
mhy = read_data(Path(args.pheno_dir, 'abcd_mhy02.txt'), mhy_cols, subjectkey)

# Sociodemographic covariates: age, sex, parental education (only to determine missing data)
lt_cols = ["interview_age", "sex", "site_id_l"]
lt = read_data(Path(args.pheno_dir, "abcd_lt01.txt"), lt_cols, subjectkey, ["sex", "site_id_l"])
pdem_cols = ["demo_prnt_ed_v2", "demo_prtnr_ed_v2"]
pdem = read_data(Path(args.pheno_dir, "pdem02.txt"), pdem_cols, subjectkey)
pdem = pdem.loc[(pdem["demo_prnt_ed_v2"] <= 21) & (pdem["demo_prtnr_ed_v2"] <= 21)]

# Subjects with all phenotype data available
data_all = [sub_info, tbss, ps, lmt, cbcl, mhp, mhy, lt, pdem]
sub_data = pd.concat(data_all, axis="columns").dropna()
sub_data = sub_data.rename(columns=colloq)
sublist_all = ("sub-NDAR" + sub_data.index.str.split("NDAR_").str[1]).to_list()

# Save targets (Y)
sub_data[["participant_id"]+pheno_cols].to_csv(Path(args.out_dir, "ABCD_y.csv"), index=None)

# Subject list with all behavioral measures
sub_data[["participant_id"]].to_csv(
    Path(args.out_dir, "sublist_allbehavior.csv"), index=None, header=None)
