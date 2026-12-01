function multivariate_association(dataset, method, err_type, cbpp_dir, list_dir, data_dir, outdir)
    % Set-up
    ic = readtable(fullfile(list_dir, strcat(dataset, '_ic.csv')), ...
        'VariableNamingRule', 'preserve');
    T = readtable(fullfile(cbpp_dir, strcat('summary_err_', err_type, '_', method, '.csv')), ...
        'VariableNamingRule', 'preserve');
    for c = 1:size(T, 2)
        T = renamevars(T, strcat('class', {' '}, num2str(c)), strcat('err_class', num2str(c)));
    end

    % Euler, ICV, FD
    euler = ic.Euler;
    ICV = ic.ICV;
    FD = ic.FD;

    % (Parent) education, ethnicity/race, age, sex, household income
    if strcmp(dataset, 'HCP-D')
        subjects = cellfun(@(x){x(1:10)}, ic.subjectkey);
        sociodemo = readtable(fullfile(data_dir, 'socdem01.txt'));
        [~, ~, sociodemo_idx] = intersect(subjects, sociodemo.src_subject_id, 'stable');
        age = ic.interview_age;
        sex = ic.sex_F;

        race = sociodemo.race(sociodemo_idx);
        idx = cellfun(@isempty, race);
        race{idx} = 'Unknown or not reported';

        income = sociodemo.annual_fam_inc(sociodemo_idx);
        income(income == -999999) = nan;

        educ = 3 * ic.("prnt_ed_9TH_GRADE;") ...
            + 4 * (ic.("prnt_ed_10TH_GRADE;") + ic.("prnt_ed_12TH_GRADE_NO_DIPLOMA;")) ...
            + 5 * (ic.("prnt_ed_HIGH_SCHOOL_GRADUATE;") + ic.("prnt_ed_GED_OR_EQUIVALENT;")) ...
            + 6 * ic.("prnt_ed_SOME_COLLEGE_NO_DEGREE;") ...
            + 7 * (ic.("prnt_ed_ASSOCIATE_DEGREE:_ACADEMIC_PROGRAM;") ...
                + ic.("prnt_ed_ASSOCIATE_DEGREE:_OCCUPATIONAL_TECHNICAL_OR_VOCATIONAL_")) ...
            + 8 * ic.("prnt_ed_BACHELOR'S_DEGREE_(EXAMPLE:_BA_AB_BS_BBA);") ...
            + 9 * ic.("prnt_ed_MASTER'S_DEGREE_(EXAMPLE:_MA_MS_MEng_MEd_MBA);") ...
            + 10 * (ic.("prnt_ed_DOCTORAL_DEGREE_(EXAMPLE:PhD_EdD);") ...
                + ic.("prnt_ed_PROFESSIONAL_SCHOOL_DEGREE_(EXAMPLE:_MD_DDS_DVM_JD);"));

    elseif strcmp(dataset, 'HCP')
        sociodemo = readtable(fullfile(data_dir, 'restricted_hcpya.csv'));
        [~, ~, sociodemo_idx] = intersect(ic.Subject, sociodemo.Subject, 'stable');
        age = ic.Age_in_Yrs;
        sex = ic.Gender_F;
        income = sociodemo.SSAGA_Income(sociodemo_idx);
        race = sociodemo.Race(sociodemo_idx);

        educ_vars = {'Educ_11.0', 'Educ_12.0', 'Educ_13.0', 'Educ_14.0', 'Educ_15.0', ...
            'Educ_16.0', 'Educ_17.0'};
        T_educ = ic(:, educ_vars);
        educ_names = {'educ_11', 'educ_12', 'educ_13', 'educ_14', 'educ_15', 'educ_16', 'educ_17'};
        T_educ = renamevars(T_educ, T_educ.Properties.VariableNames, educ_names);

    elseif strcmp(dataset, 'ABCD')
        subjects = regexprep(ic.participant_id, 'sub-NDAR', 'NDAR_');
        age = ic.interview_age;
        sex = ic.sex_F;

        race = readtable(fullfile(data_dir, 'acspsw03.txt'));
        [~, ~, idx] = intersect(subjects, race.src_subject_id, 'stable');
        race = cellfun(@num2str, num2cell(race.race_ethnicity(idx)), 'UniformOutput', false);

        income = readtable(fullfile(data_dir, 'pdem02.txt'));
        [~, ~, idx] = intersect(subjects, income.src_subject_id, 'stable');
        income = income.demo_comb_income_v2(idx);
        income(income == 999) = nan;
        income(income == 777) = 0; % Refuse to answer

        educ = 1 * (ic.("prnt_ed_1.0") + ic.("prnt_ed_3.0") + ic.("prnt_ed_4.0") ...
            + ic.("prnt_ed_5.0")) ...
            + 2 * (ic.("prnt_ed_6.0") + ic.("prnt_ed_7.0") + ic.("prnt_ed_8.0")) ...
            + 3 * (ic.("prnt_ed_9.0") + ic.("prnt_ed_10.0") + ic.("prnt_ed_11.0") ...
            + ic.("prnt_ed_12.0")) ...
            + 4 * (ic.("prnt_ed_13.0") + ic.("prnt_ed_14.0")) ...
            + 5 * ic.("prnt_ed_15.0") ...
            + 6 * (ic.("prnt_ed_16.0") + ic.("prnt_ed_17.0")) ...
            + 7 * ic.("prnt_ed_18.0") + 8 * ic.("prnt_ed_19.0") ...
            + 9 * ic.("prnt_ed_20.0") + 10 * ic.("prnt_ed_21.0");
    end

    if strcmp(dataset, "HCP-D") || strcmp(dataset, "ABCD")
        T_educ = covar_table(educ, "educ");
    end
    if strcmp(dataset, 'HCP') || strcmp(dataset, 'ABCD')
        T_income = covar_table(income, 'income');
        T = horzcat(T, T_income);
    else
        T = addvars(T, income);
    end

    T = addvars(T, euler, ICV, FD, age, sex);
    T = horzcat(T, T_educ);
    T_race = covar_table(race, 'race');
    T = horzcat(T, T_race);

    T = T(~any(ismissing(T), 2), :);
    outfile = fullfile(outdir, strcat('glm_data_', method, '_', err_type, '.csv'));
    writetable(T, outfile);

    % call R script
    rScriptFilename = fullfile(fileparts(mfilename('fullpath')), 'glm_combine.r');
    outprefix = strcat(method, '_', err_type, '_err');
    command = sprintf('Rscript %s %s %s %s', rScriptFilename, outprefix, outfile, outdir);
    status = system(command);
    if status == 0
        disp('R script executed successfully.');
    else
        error('Error executing R script.');
    end

end

function T_covar = covar_table(covar, prefix)
    covar_cat = categorical(covar);
    covar_dummy = dummyvar(covar_cat);
    T_covar = array2table(covar_dummy(:, 1:end-1));
    oldnames = T_covar.Properties.VariableNames;
    newnames = categories(covar_cat);
    T_covar = renamevars(T_covar, oldnames, strcat(prefix, '_', newnames(1:end-1)));
end
