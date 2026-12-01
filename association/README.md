## Association analysis

### Multivariate association (prediction error vs. covariates)

#### HCP Development
```bash
pred_dir=${proj_dir}/results/HCP-D/cbpp/432sub_22behaviors
list_dir=${proj_dir}/results/HCP-D/lists
data_dir=${proj_dir}/data/datasets_repo/original/hcp/hcp_development/phenotype
outdir=${proj_dir}/results/HCP-D/multivariate_association
for method in SVR KRR; do
    for err_type in sign abs; do
        matlab914 -singleCompThread -batch \
            "multivariate_association('HCP-D', '$method', '$err_type', '$pred_dir', '$list_dir', '$data_dir', '$outdir')"
    done
done
```

#### HCP Young Adult

```bash
pred_dir=${proj_dir}/results/HCP/cbpp/784sub_51behaviors
list_dir=${proj_dir}/results/HCP/lists
data_dir=${proj_dir}/data
outdir=${proj_dir}/results/HCP/multivariate_association
for method in SVR KRR; do
    for err_type in sign abs; do
        matlab914 -singleCompThread -batch \
            "multivariate_association('HCP', '$method', '$err_type', '$pred_dir', '$list_dir', '$data_dir', '$outdir')"
    done
done
```

#### ABCD

```bash
pred_dir=${proj_dir}/results/ABCD/cbpp/4278sub_34behaviors
list_dir=${proj_dir}/results/ABCD/lists
data_dir=${proj_dir}/data/datasets_repo/original/abcd/phenotype/phenotype
outdir=${proj_dir}/results/ABCD/multivariate_association
for method in SVR KRR; do
    for err_type in sign abs; do
        matlab914 -singleCompThread -batch \
            "multivariate_association('ABCD', '$method', '$err_type', '$pred_dir', '$list_dir', '$data_dir', '$outdir')"
    done
done
```

#### Plotting bar plot for pseudo R2 of full models

```bash
python3 plot_glm_full_r2.py --out_dir ${proj_dir}/results --out_stem glm_full_goodness
```

Finally, see `plot_glm_parcats.ipynb` and `univariate_association.ipynb` for the plotting of other figures.

### Covariate association
#### HCP Development

```bash
list_dir=${proj_dir}/results/HCP-D/lists
data_dir=${proj_dir}/data/datasets_repo/original/hcp/hcp_development/phenotype
outdir=${proj_dir}/results/HCP-D/covariate_association
matlab914 -singleCompThread -batch \
    "covariate_association('HCP-D', '$list_dir', '$data_dir', '$outdir')"
```

#### HCP Young Adult

```bash
list_dir=${proj_dir}/results/HCP/lists
data_dir=${proj_dir}/data
outdir=${proj_dir}/results/HCP/covariate_association
matlab914 -singleCompThread -batch \
    "covariate_association('HCP', '$list_dir', '$data_dir', '$outdir')"
```

#### ABCD

```bash
list_dir=${proj_dir}/results/ABCD/lists
data_dir=${proj_dir}/data/datasets_repo/original/abcd/phenotype/phenotype
outdir=${proj_dir}/results/ABCD/covariate_association
matlab914 -singleCompThread -batch \
    "covariate_association('ABCD', '$list_dir', '$data_dir', '$outdir')"
```

See `plot_cov_assoc_heat.ipynb` for the plotting of the heatmap of covariate association.
