## Behavior prediction
### HCP Development

```bash
target_list=${proj_dir}/scripts/PredErr_vs_multifactors/HCP-D/lists/colloquial_list.txt
data_dir=${proj_dir}/results/HCP-D/lists
fc_dir=${proj_dir}/data/mfe_output/HCP-D
out_dir=${proj_dir}/results/HCP-D/cbpp/432sub_22behaviors
matlab914 -nojvm -singleCompThread \
    -batch "cbpp_allbehav('$target_list', '$data_dir', 'HCP-D', '$fc_dir', '$out_dir')"
```

### HCP Young Adult

```bash
target_list=${proj_dir}/scripts/PredErr_vs_multifactors/HCP/lists/colloquial_list.txt
data_dir=${proj_dir}/results/HCP/lists
fc_dir=${proj_dir}/data/mfe_output/HCP
out_dir=${proj_dir}/results/HCP/cbpp/784sub_51behaviors
matlab914 -nojvm -singleCompThread \
    -batch "cbpp_allbehav('$target_list', '$data_dir', 'HCP', '$fc_dir', '$out_dir')"
```

### ABCD

```bash
target_list=${proj_dir}/scripts/PredErr_vs_multifactors/ABCD/lists/colloquial_list.txt
data_dir=${proj_dir}/results/ABCD/lists
fc_dir=${proj_dir}/results/ABCD/rsfc_pearson
out_dir=${proj_dir}/results/ABCD/cbpp/4278sub_34behaviors
matlab914 -nojvm -singleCompThread \
    -batch "cbpp_allbehav('$target_list', '$data_dir', 'ABCD', '$fc_dir', '$out_dir')"
```

### Plot prediction accuracies

```bash
for method in SVR KRR; do
    python3 plot_accuracy.py --dataset HCP-D --method $method \
        --colloq_txt ${proj_dir}/scripts/PredErr_vs_multifactors/HCP-D/lists/colloquial_list.txt \
        --pred_dir ${proj_dir}/results/HCP-D/cbpp/432sub_22behaviors \
        --out_dir ${proj_dir}/results/HCP-D/cbpp/figures \
        --out_stem 22behavior_acc
    python3 plot_accuracy.py --dataset HCP --method $method \
        --colloq_txt ${proj_dir}/scripts/PredErr_vs_multifactors/HCP/lists/colloquial_list.txt \
        --pred_dir ${proj_dir}/results/HCP/cbpp/784sub_51behaviors \
        --out_dir ${proj_dir}/results/HCP/cbpp/figures \
        --out_stem 51behavior_acc
    python3 plot_accuracy.py --dataset ABCD --method $method \
        --colloq_txt ${proj_dir}/scripts/PredErr_vs_multifactors/ABCD/lists/colloquial_list.txt \
        --pred_dir ${proj_dir}/results/ABCD/cbpp/4278sub_34behaviors \
        --out_dir ${proj_dir}/results/ABCD/cbpp/figures \
        --out_stem 34behavior_acc
done
```

## Behavior clustering
First, correlations between prediction errors for each pair of behavioral measures are computed. Then the categories of behavioral measures are determined based on the correlations. For each category, a summary measure of prediction errors is
computed using PCA. Plotting of clustering outcomes is done in `plot_err_corr_link.ipynb`.

### Correlation of prediction errors
#### HCP Development

```bash
colloq_txt=${proj_dir}/scripts/PredErr_vs_multifactors/HCP-D/lists/colloquial_list.txt
pred_dir=${proj_dir}/results/HCP-D/cbpp/432sub_22behaviors
for method in SVR KRR; do
    matlab914 -nojvm -singleCompThread \
        -batch "corr_PredErr_crossbehav('HCP-D', '$method', '$colloq_txt', '$pred_dir', '$pred_dir')"
done
```

#### HCP Young Adult

```bash
colloq_txt=${proj_dir}/scripts/PredErr_vs_multifactors/HCP/lists/colloquial_list.txt
pred_dir=${proj_dir}/results/HCP/cbpp/784sub_51behaviors
for method in SVR KRR; do
    matlab914 -nojvm -singleCompThread \
        -batch "corr_PredErr_crossbehav('HCP', '$method', '$colloq_txt', '$pred_dir', '$pred_dir')"
done
```

#### ABCD

```bash
colloq_txt=${proj_dir}/scripts/PredErr_vs_multifactors/ABCD/lists/colloquial_list.txt
pred_dir=${proj_dir}/results/ABCD/cbpp/4278sub_34behaviors
for method in SVR KRR; do
    matlab914 -nojvm -singleCompThread \
        -batch "corr_PredErr_crossbehav('ABCD', '$method', '$colloq_txt', '$pred_dir', '$pred_dir')"
done
```

### Summary prediction error for each category

```bash
for method in SVR KRR; do
    python3 cluster_PredErr.py --dataset HCP-D --method $method \
        --colloq_txt ${proj_dir}/scripts/PredErr_vs_multifactors/HCP-D/lists/colloquial_list.txt \
        --err_dir ${proj_dir}/results/HCP-D/cbpp/432sub_22behaviors \
        --out_dir ${proj_dir}/results/HCP-D/cbpp/432sub_22behaviors
    python3 cluster_PredErr.py --dataset HCP --method $method \
        --colloq_txt ${proj_dir}/scripts/PredErr_vs_multifactors/HCP/lists/colloquial_list.txt \
        --err_dir ${proj_dir}/results/HCP/cbpp/784sub_51behaviors \
        --out_dir ${proj_dir}/results/HCP/cbpp/784sub_51behaviors
    python3 cluster_PredErr.py --dataset ABCD --method $method \
        --colloq_txt ${proj_dir}/scripts/PredErr_vs_multifactors/ABCD/lists/colloquial_list.txt \
        --err_dir ${proj_dir}/results/ABCD/cbpp/4278sub_34behaviors \
        --out_dir ${proj_dir}/results/ABCD/cbpp/4278sub_34behaviors
done
```
