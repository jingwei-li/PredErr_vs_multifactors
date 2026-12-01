function corr_PredErr_crossbehav(dataset, method, colloq_txt, cbpp_dir, outdir)
    % corr_PredErr_corssbehav(dataset, method, colloq_txt, cbpp_dir, outdir)

    script_dir = fileparts(mfilename('fullpath'));
    addpath(fullfile(fileparts(script_dir), 'external_packages'));

    colloq_names = table2array(readtable(colloq_txt, 'delimiter', ',', 'ReadVariableNames', false));
    convert_fun = @(x)regexprep(x, ' +', '_');
    filestems = convert_fun(colloq_names);
    convert_fun = @(x)regexprep(x, '/+', '-');
    filestems = convert_fun(filestems);
    nbhvr = length(filestems);

    for i = 1:nbhvr
        matname = fullfile(cbpp_dir, ...
            strcat('wbCBPP_', method, '_standard_', filestems{i}, '_SchMel4.mat'));
        load(matname);
        if strcmp(dataset, "HCP-D")
            err(:, i) = (yp - yt)';
        elseif strcmp(dataset, "HCP")
            err(:, i) = (mean(yp, 1, 'omitmissing') - mean(yt, 1, 'omitmissing'));
        elseif strcmp(dataset, "ABCD")
            err(:, i) = (mean(yp, 1, 'omitmissing') - mean(yt, 1, 'omitmissing'));
        end
    end

    pair = 1;
    for b1 = 1:(nbhvr-1)
        nan_idx1 = find(isnan(err(:, b1)));
        for b2 = (b1+1):nbhvr
            bhvr_pair(pair) = strcat(colloq_names{b1}, ", ", colloq_names{b2});
            nan_idx2 = find(isnan(err(:, b2)));
            idx = setdiff(1:size(err, 1), union(nan_idx1, nan_idx2));
            err_corr(pair) = corr(err(idx,b1), err(idx,b2), "Type", "Spearman");
            pair = pair+1;
        end
    end

    if(~exist(outdir, 'dir'))
        mkdir(outdir);
    end

    % Save signed prediction errors
    T = array2table(err);
    outerr = fullfile(outdir, strcat("PredErr_", method, ".csv"));
    writetable(T, outerr);

    % Save correlation between prediction errors
    T = table(bhvr_pair', err_corr', VariableNames=["Behavior pair", "Error correlation"]);
    outcorr = fullfile(outdir, strcat("corr_PredErr_", method, ".csv"));
    writetable(T, outcorr);

end
