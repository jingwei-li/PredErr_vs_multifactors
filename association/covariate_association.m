function covariate_association(dataset, list_dir, data_dir, outdir)
    % Set-up
    ic = readtable(fullfile(list_dir, strcat(dataset, "_ic.csv")), ...
        "VariableNamingRule", "preserve");
    if strcmp(dataset, "HCP-D")
        subjects = cellfun(@(x){x(1:10)}, ic.subjectkey);
        sociodemo = readtable(fullfile(data_dir, "socdem01.txt"));
        [~, ~, sociodemo_idx] = intersect(subjects, sociodemo.src_subject_id, 'stable');
    elseif strcmp(dataset, "HCP")
        subjects = ic.Subject;
        sociodemo = readtable(fullfile(data_dir, "restricted_hcpya.csv"));
        [~, ~, sociodemo_idx] = intersect(subjects, sociodemo.Subject, 'stable');
    elseif strcmp(dataset, "ABCD")
        subjects = regexprep(ic.participant_id, "sub-NDAR", "NDAR_");
    end

    % Euler, ICV, FD
    euler = ic.Euler;
    ICV = ic.ICV;
    FD = ic.FD;

    % Site, (parent) education, ethnicity/race, age, sex, household income
    if strcmp(dataset, "HCP-D")
        site = ic.site_Harvard + 2 * ic.site_UCLA + 3 * ic.site_UMinn + 4 * ic.site_WashU;
        site = arrayfun(@num2str, site, "UniformOutput", 0);

        race = sociodemo.race(sociodemo_idx);
        idx = cellfun(@isempty, race);
        race{idx} = 'Unknown or not reported';

        age = ic.interview_age;
        sex = ic.sex_F;

        income = sociodemo.annual_fam_inc(sociodemo_idx);
        income(income == -999999) = nan;

        educ_num = 3 * ic.("prnt_ed_9TH_GRADE;") ...
            + 4 * (ic.("prnt_ed_10TH_GRADE;") + ic.("prnt_ed_12TH_GRADE_NO_DIPLOMA;")) ...
            + 5 * (ic.("prnt_ed_HIGH_SCHOOL_GRADUATE;") + ic.("prnt_ed_GED_OR_EQUIVALENT;")) ...
            + 6 * ic.("prnt_ed_SOME_COLLEGE_NO_DEGREE;") ...
            + 7 * (ic.("prnt_ed_ASSOCIATE_DEGREE:_ACADEMIC_PROGRAM;") ...
                + ic.("prnt_ed_ASSOCIATE_DEGREE:_OCCUPATIONAL_TECHNICAL_OR_VOCATIONAL_")) ...
            + 8 * ic.("prnt_ed_BACHELOR'S_DEGREE_(EXAMPLE:_BA_AB_BS_BBA);") ...
            + 9 * ic.("prnt_ed_MASTER'S_DEGREE_(EXAMPLE:_MA_MS_MEng_MEd_MBA);") ...
            + 10 * (ic.("prnt_ed_DOCTORAL_DEGREE_(EXAMPLE:PhD_EdD);") ...
                + ic.("prnt_ed_PROFESSIONAL_SCHOOL_DEGREE_(EXAMPLE:_MD_DDS_DVM_JD);"));

    elseif strcmp(dataset, "HCP")
        site = sociodemo.Family_ID(sociodemo_idx); % family id for cross-validation
        race = sociodemo.Race(sociodemo_idx);
        age = ic.Age_in_Yrs;
        sex = ic.Gender_F;
        income = sociodemo.SSAGA_Income(sociodemo_idx);

        educ_num = ic.("Educ_11.0") + 2 * ic.("Educ_12.0") + 3 * ic.("Educ_13.0") ...
            + 4 * ic.("Educ_14.0") + 5 * ic.("Educ_15.0") + 6 * ic.("Educ_16.0") ...
            + 7 * ic.("Educ_17.0");

    elseif strcmp(dataset, "ABCD")
        site = ic.site_id_l;
        age = ic.interview_age;
        sex = ic.sex_F;

        race = readtable(fullfile(data_dir, "acspsw03.txt"));
        [~, ~, idx] = intersect(subjects, race.src_subject_id, 'stable');
        race = cellfun(@num2str, num2cell(race.race_ethnicity(idx)), 'UniformOutput', false);

        income = readtable(fullfile(data_dir, "pdem02.txt"));
        [~, ~, idx] = intersect(subjects, income.src_subject_id, 'stable');
        income = income.demo_comb_income_v2(idx);
        income(income == 999) = nan;
        income(income == 777) = 0; % Refuse to answer

        educ_num = 1 * (ic.("prnt_ed_1.0") + ic.("prnt_ed_3.0") + ic.("prnt_ed_4.0") ...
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

    
    % Correlation between continuous variables
    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        continuous.corr = ones(4,4);
        continuous.names = {'Euler', 'ICV', 'FD', 'Age'};
    elseif strcmp(dataset, "HCP-D")
        continuous.corr = ones(5,5);
        continuous.names = {'Euler', 'ICV', 'FD', 'Age', 'income'};
    end

    idx = isnan(euler) | isnan(ICV);
    continuous.corr(1,2) = corr(euler(~idx), ICV(~idx));
    continuous.corr(2,1) = continuous.corr(1,2);

    idx = isnan(euler) | isnan(FD);
    continuous.corr(1,3) = corr(euler(~idx), FD(~idx));
    continuous.corr(3,1) = continuous.corr(1,3);

    idx = isnan(euler) | isnan(age);
    continuous.corr(1,4) = corr(euler(~idx), age(~idx));
    continuous.corr(4,1) = continuous.corr(1,4);

    if strcmp(dataset, "HCP-D")
        idx = isnan(euler) | isnan(income);
        continuous.corr(1, 5) = corr(euler(~idx), income(~idx));
        continuous.corr(5, 1) = continuous.corr(1, 5);
    end

    idx = isnan(ICV) | isnan(FD);
    continuous.corr(2,3) = corr(ICV(~idx), FD(~idx));
    continuous.corr(3,2) = continuous.corr(2,3);

    idx = isnan(ICV) | isnan(age);
    continuous.corr(2,4) = corr(ICV(~idx), age(~idx));
    continuous.corr(4,2) = continuous.corr(2,4);

    if strcmp(dataset, "HCP-D")
        idx = isnan(ICV) | isnan(income);
        continuous.corr(2, 5) = corr(ICV(~idx), income(~idx));
        continuous.corr(5, 2) = continuous.corr(2, 5);
    end

    idx = isnan(FD) | isnan(age);
    continuous.corr(3,4) = corr(FD(~idx), age(~idx));
    continuous.corr(4,3) = continuous.corr(3,4);

    if strcmp(dataset, "HCP-D")
        idx = isnan(FD) | isnan(income);
        continuous.corr(3, 5) = corr(FD(~idx), income(~idx));
        continuous.corr(5, 3) = continuous.corr(3, 5);

        idx = isnan(age) | isnan(income);
        continuous.corr(4, 5) = corr(age(~idx), income(~idx));
        continuous.corr(5, 4) = continuous.corr(4, 5);
    end

    % Cramer's V between categorical variables
    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        categoric.CramerV = ones(4,4);
        categoric.names = {'Education', 'Ethnicity', 'Sex', 'Income'};
    elseif strcmp(dataset, "HCP-D")
        categoric.CramerV = ones(3,3);
        categoric.names = {'Education', 'Ethnicity', 'Sex'};
    end

    categoric.CramerV(1,2) = CramerV(outdir, cellstr(num2str(educ_num)), race);
    categoric.CramerV(2,1) = categoric.CramerV(1,2);

    categoric.CramerV(1,3) = CramerV(outdir, cellstr(num2str(educ_num)), cellstr(num2str(sex)));
    categoric.CramerV(3,1) = categoric.CramerV(1,3);

    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        categoric.CramerV(1,4) = CramerV(outdir, cellstr(num2str(educ_num)), cellstr(num2str(income)));
        categoric.CramerV(4,1) = categoric.CramerV(1,4);
    end

    categoric.CramerV(2,3) = CramerV(outdir, race, cellstr(num2str(sex)));
    categoric.CramerV(3,2) = categoric.CramerV(2,3);

    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        categoric.CramerV(2,4) = CramerV(outdir, race, cellstr(num2str(income)));
        categoric.CramerV(4,2) = categoric.CramerV(2,4);
        categoric.CramerV(3,4) = CramerV(outdir, cellstr(num2str(sex)), cellstr(num2str(income)));
        categoric.CramerV(4,3) = categoric.CramerV(3,4);
    end

    % Logistic regression between a continuous variable and a categorical variable
    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        cont_cate.acc = nan(4,4);
        cont_cate.names1 = {'Euler', 'ICV', 'FD', 'Age'};
        cont_cate.names2 = {'Education', 'Ethnicity', 'Sex', 'Income'};
    elseif strcmp(dataset, "HCP-D")
        cont_cate.acc = nan(5,3);
        cont_cate.names1 = {'Euler', 'ICV', 'FD', 'Age', 'Income'};
        cont_cate.names2 = {'Education', 'Ethnicity', 'Sex'};
    end

    % use Euler characteristic to predict (education, ethnicity, sex, family income)
    idx = isnan(euler) | isnan(educ_num) | cellfun(@isempty, site);
    cont_cate.acc(1,1) = LogisticReg(outdir, euler(~idx), cellstr(num2str(educ_num(~idx))), site(~idx));

    idx = isnan(euler) | cellfun(@isempty, race) | cellfun(@isempty, site);
    cont_cate.acc(1,2) = LogisticReg(outdir, euler(~idx), race(~idx), site(~idx));

    idx = isnan(euler) | isnan(sex) | cellfun(@isempty, site);
    cont_cate.acc(1,3) = LogisticReg(outdir, euler(~idx), cellstr(num2str(sex(~idx))), site(~idx));

    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        idx = isnan(euler) | isnan(income) | cellfun(@isempty, site);
        cont_cate.acc(1,4) = LogisticReg(outdir, euler(~idx), cellstr(num2str(income(~idx))), site(~idx));
    end

    % use ICV to predict (education, ethnicity, sex, family income)
    idx = isnan(ICV) | isnan(educ_num) | cellfun(@isempty, site);
    cont_cate.acc(2,1) = LogisticReg(outdir, ICV(~idx), cellstr(num2str(educ_num(~idx))), site(~idx));

    idx = isnan(ICV) | cellfun(@isempty, race) | cellfun(@isempty, site);
    cont_cate.acc(2,2) = LogisticReg(outdir, ICV(~idx), race(~idx), site(~idx));

    idx = isnan(ICV) | isnan(sex)  | cellfun(@isempty, site);
    cont_cate.acc(2,3) = LogisticReg(outdir, ICV(~idx), cellstr(num2str(sex(~idx))), site(~idx));

    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        idx = isnan(ICV) | isnan(income) | cellfun(@isempty, site);
        cont_cate.acc(2,4) = LogisticReg(outdir, ICV(~idx), cellstr(num2str(income(~idx))), site(~idx));
    end

    % use FD to predict (education, ethnicity, sex, family income)
    idx = isnan(FD) | isnan(educ_num) | cellfun(@isempty, site);
    cont_cate.acc(3,1) = LogisticReg(outdir, FD(~idx), cellstr(num2str(educ_num(~idx))), site(~idx));

    idx = isnan(FD) | cellfun(@isempty, race) | cellfun(@isempty, site);
    cont_cate.acc(3,2) = LogisticReg(outdir, FD(~idx), race(~idx), site(~idx));

    idx = isnan(FD) | isnan(sex)  | cellfun(@isempty, site);
    cont_cate.acc(3,3) = LogisticReg(outdir, FD(~idx), cellstr(num2str(sex(~idx))), site(~idx));

    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        idx = isnan(FD) | isnan(income) | cellfun(@isempty, site);
        cont_cate.acc(3,4) = LogisticReg(outdir, FD(~idx), cellstr(num2str(income(~idx))), site(~idx));
    end

    % use age to predict (education, ethnicity, sex, family income)
    idx = isnan(age) | isnan(educ_num) | cellfun(@isempty, site);
    cont_cate.acc(4,1) = LogisticReg(outdir, age(~idx), cellstr(num2str(educ_num(~idx))), site(~idx));

    idx = isnan(age) | cellfun(@isempty, race) | cellfun(@isempty, site);
    cont_cate.acc(4,2) = LogisticReg(outdir, age(~idx), race(~idx), site(~idx));

    idx = isnan(age) | isnan(sex)  | cellfun(@isempty, site);
    cont_cate.acc(4,3) = LogisticReg(outdir, age(~idx), cellstr(num2str(sex(~idx))), site(~idx));

    if strcmp(dataset, "HCP") || strcmp(dataset, "ABCD")
        idx = isnan(age) | isnan(income) | cellfun(@isempty, site);
        cont_cate.acc(4,4) = LogisticReg(outdir, age(~idx), cellstr(num2str(income(~idx))), site(~idx));
    end

    % use income to predict (education, ethnicity, sex)
    if strcmp(dataset, "HCP-D")
        idx = isnan(income) | isnan(educ_num) | cellfun(@isempty, site);
        cont_cate.acc(5,1) = LogisticReg(outdir, income(~idx), cellstr(num2str(educ_num(~idx))), site(~idx));

        idx = isnan(income) | cellfun(@isempty, race) | cellfun(@isempty, site);
        cont_cate.acc(5,2) = LogisticReg(outdir, income(~idx), race(~idx), site(~idx));

        idx = isnan(income) | isnan(sex)  | cellfun(@isempty, site);
        cont_cate.acc(5,3) = LogisticReg(outdir, income(~idx), cellstr(num2str(sex(~idx))), site(~idx));
    end

    save(fullfile(outdir, 'covar_assoc.mat'), 'continuous', 'categoric', 'cont_cate');

end