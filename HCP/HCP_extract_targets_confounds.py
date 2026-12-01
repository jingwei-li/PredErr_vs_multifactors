import pandas as pd
import argparse
import numpy as np


parser = argparse.ArgumentParser(description="Extract psychometric and confounding variables for HCP-Development",
                                 formatter_class=lambda prog: argparse.ArgumentDefaultsHelpFormatter(prog, width=100))
parser.add_argument("--unres_csv", type=str, help="Absolute path to HCP unrestricted phenotype csv")
parser.add_argument("--res_csv", type=str, help="Absolute path to HCP restricted phenotype csv")
parser.add_argument("--sub_list", type=str, help="Absolute path to the subject list")
parser.add_argument("--psy_csv", type=str, help="A csv file with psychometric measures.")
parser.add_argument(
    '--colloq_csv', type=str, help='A csv file with colloquial names of the psychometric measures')
parser.add_argument("--ICV_txt", type=str, help="A text file of all subjects' ICV")
parser.add_argument("--FD_txt", type=str, help="A text file of all subjects' FD")
parser.add_argument("--DV_txt", type=str, help="A text file of all subjects' DVARS")
parser.add_argument("--euler_dir", help="Absolute path to Euler characteristic output directory")
parser.add_argument("--out_dir", dest="out_dir", type=str, 
                    help="Absolute path to the output directory")
args = parser.parse_args()

data = pd.read_csv(args.sub_list, header=None, names=['Subject'])

# Behavioral variables
psy = pd.read_csv(args.psy_csv, header=None).squeeze().to_list()
colloq = pd.read_csv(args.colloq_csv).squeeze().to_dict()
ic_cols = ["Age_in_Yrs", "FD", "DVARS", "ICV", "Euler"]
conf_cols = ["Age_in_Yrs", "Gender", "FD", "DVARS", "ICV", "Euler"]

# Unrestricted data and sex
data_unres = pd.read_csv(args.unres_csv, usecols=psy+["Gender", "Subject"], index_col="Subject")
data_unres = data_unres.rename(columns=colloq)

# Restricted data, age, and education
data_res = pd.read_csv(
    args.res_csv, usecols=["Subject", "Age_in_Yrs", "SSAGA_Educ"], index_col="Subject")
data = data.merge(data_unres, how="inner", on="Subject").merge(data_res, how="inner", on="Subject")

# Split sex
new_data = pd.get_dummies(data["Gender"]).astype(int)
for c in new_data.columns:
    data["Gender"+'_'+c] = new_data[c]
    ic_cols.append("Gender"+'_'+c)
data["Gender"] = data["Gender"].astype("category").cat.codes

# Split education
new_data = pd.get_dummies(data["SSAGA_Educ"]).astype(int)
for c in new_data.columns:
    data["Educ"+'_'+str(c)] = new_data[c]
    ic_cols.append("Educ"+'_'+str(c))

# FD, DVARS, ICV
for scan_f, scan_name in zip([args.FD_txt, args.DV_txt, args.ICV_txt], ["FD", "DVARS", "ICV"]):
    scan_data = pd.read_table(scan_f, header=None, names=[scan_name])
    data = pd.concat([data, scan_data], axis="columns")

# Euler characteristic
lh_euler = pd.read_table(args.euler_dir+"/lh_Euler.allsub.txt", header=None).squeeze()
rh_euler = pd.read_table(args.euler_dir+"/rh_Euler.allsub.txt", header=None).squeeze()
euler = (lh_euler + rh_euler) / 2
euler.name = "Euler"
data = pd.concat([data, euler], axis="columns")

# Exclude subjects with invalid values
data = data.drop(data.loc[data["FD"]==0].index)
data = data.drop(data.loc[data["DVARS"]==0].index)
data = data.dropna()

# Save outputs separately
colnames = [colname for colname in colloq.values()]
data[['Subject']+colnames].to_csv((args.out_dir + '/HCP_y.csv'), index=None)
data[['Subject']].to_csv(args.out_dir + '/sublist_allbehavior.csv', index=None, header=None)
data[['Subject']+conf_cols].to_csv((args.out_dir + '/HCP_conf.csv'), index=None)
data[['Subject']+ic_cols].to_csv((args.out_dir + '/HCP_ic.csv'), index=None)
