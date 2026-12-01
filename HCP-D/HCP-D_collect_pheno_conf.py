import pandas as pd
import argparse
import os
import datalad.api as dl
import numpy as np

def isNaN(string):
    return string != string

def add_data(in_dir, in_file, col, sub_col, colname, coltype, data, comqother=None):
    input = in_dir + '/' + in_file
    dl.get(input, dataset=os.path.dirname(in_dir), source='inm7-storage', on_failure='stop')
    coltypes = {'src_subject_id': str, colname: coltype}
    colnames = ['Sub_Key', colname]

    df = pd.read_table(input, sep='\t', skiprows=[1])
    if (isinstance(col, str)):
        col = df.columns.get_loc(col)
    if comqother:
        comqother_col = df.columns.get_loc('comqother')

    if not comqother:
        data_curr = pd.read_table(input, sep='\t', header=0, skiprows=[1], usecols=[sub_col, col], dtype=coltypes, 
                                     names=colnames)
        data_curr = data_curr.dropna().reset_index(drop=True).drop_duplicates(subset='Sub_Key')
    else:
        coltypes['comqother'] = str
        colnames.append('comqother')
        data_curr = pd.read_table(input, sep='\t', header=0, skiprows=[1], usecols=[sub_col, col, comqother_col], dtype=coltypes, 
                                     names=colnames)
        data_curr = data_curr[data_curr['comqother']==comqother]
        data_curr = data_curr.drop(columns=['comqother'])
        
    data = data.merge(data_curr, how='left', on='Sub_Key')
    
    return data

parser = argparse.ArgumentParser(description="Extract psychometric and confounding variables for HCP-Development",
                                 formatter_class=lambda prog: argparse.ArgumentDefaultsHelpFormatter(prog, width=100))
parser.add_argument("--in_dir", type=str, help="Absolute path to input directory")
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

data = pd.read_csv(args.sub_list, header=None, names=['subjectkey'])
data["Sub_Key"] = data["subjectkey"].str.removesuffix("_V1_MR")

# Psychometric variables
colnames = []
psy = pd.read_csv(args.psy_csv)
colloq = pd.read_csv(args.colloq_csv)
for c in psy.columns:   # headers are the phenotype tsv names.
    i = 0
    while i<len(psy[c]):
        n1 = psy[c][i]
        n2 = colloq[c][i]
        if (not isNaN(n1)):
            print(n1,n2)
            if c=='bisbas01' or c=='upps01':
                data = add_data(args.in_dir, c+'.txt', n1, 4, n2, float, data, 'caregiver about child subject')
            else:
                data = add_data(args.in_dir, c+'.txt', n1, 4, n2, float, data)
            colnames.append(n2)
        i+=1

# Individual characteristics and confounding variables
ic_cols = ['interview_age', 'FD', 'DVARS', 'ICV', 'Euler']
conf_cols = ['interview_age', 'sex', 'FD', 'DVARS', 'ICV', 'Euler']

# Age
data = add_data(args.in_dir, 'ndar_subject01.txt', 6, 4, "interview_age", float, data)

# Sex
data = add_data(args.in_dir, 'ndar_subject01.txt', 7, 4, "sex", str, data)
new_data = pd.get_dummies(data["sex"]).astype(int)
for c in new_data.columns:
    data["sex_"+c] = new_data[c]
    ic_cols.append("sex_"+c)
data['sex'] = data['sex'].astype('category').cat.codes

# Site
data = add_data(args.in_dir, 'ndar_subject01.txt', 17, 4, "site", str, data)
new_data = pd.get_dummies(data["site"]).astype(int)
for c in new_data.columns:
    data["site_"+c] = new_data[c]
    ic_cols.append("site_"+c)
    conf_cols.append("site_"+c)

# Parental education
for educ_col, educ_name in zip([44, 61], ["prtnr_ed", "prnt_ed"]):
    data = add_data(args.in_dir, "socdem01.txt", educ_col, 4, educ_name, str, data)
    new_data = pd.get_dummies(data[educ_name]).astype(int)
    for c in new_data.columns:
        data[educ_name+"_"+c.replace(" ", "_").replace(",", "")] = new_data[c]
        ic_cols.append(educ_name+"_"+c.replace(" ", "_").replace(",", ""))

# FD, DVARS, ICV
for scan_f, scan_name in zip([args.FD_txt, args.DV_txt, args.ICV_txt], ["FD", "DVARS", "ICV"]):
    scan_data = pd.read_table(scan_f, header=None, names=[scan_name])
    data = pd.concat([data, scan_data], axis="columns")

# Euler characteristic
lh_euler = pd.read_table(args.euler_dir+"/lh_Euler.allsub.txt", header=None).squeeze()
rh_euler = pd.read_table(args.euler_dir+"/rh_Euler.allsub.txt", header=None).squeeze()
euler = (lh_euler + rh_euler) / 2
euler.name = "Euler"

# Center Euler characteristic by site
for site in data["site"].dropna().unique():
    site_ind = np.where(data["site"] == site)[0]
    euler[site_ind] = euler[site_ind] - euler[site_ind].median()
data = pd.concat([data, euler], axis="columns")

# Exclude subjects with invalid values
data = data.drop(data.loc[data["FD"]==0].index)
data = data.drop(data.loc[data["DVARS"]==0].index)
data = data.dropna(subset=colnames+conf_cols)

# Save target phenotypes and subject list
data[['subjectkey']+colnames].to_csv((args.out_dir + '/HCP-D_y.csv'), index=None)
data[['subjectkey']].to_csv(args.out_dir + '/sublist_allbehavior.csv', index=None, header=None)

# Save confounds and individual characteristics
data[['subjectkey']+conf_cols].to_csv((args.out_dir + '/HCP-D_conf.csv'), index=None)
data[['subjectkey']+ic_cols].to_csv((args.out_dir + '/HCP-D_ic.csv'), index=None)
