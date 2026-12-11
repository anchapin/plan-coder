<think>
We need craft ~2 pages markdown, methodology only, no experiments/results/empirical eval. Need explain methods intuitively. Need avoid mentioning results. Could frame paper asks validation method. Include dataset, sample, predictors, protocols, models, preprocessing, metrics, uncertainty, ablations/calibration perhaps methodology exploratory. Focus methodology. Need not include numerical performance, but dataset counts maybe methodology, not results. Explain building-held-out vs record-wise. Mention PMV comparator method, permutation importance, calibration sensitivity, reproducibility. Exclude results and claims. Title and sections. Need perhaps note purpose. Ensure not accidentally discuss results. Around 1200-1600 words? 2 pages ~1000-1400. Let's draft ~1400. "What study does" no results. Include key methodological contribution estimand correction. No experiments/results language. Mention future use checks perhaps methodology. But paper focuses methodology, can translate into checklist.

Need be clear technical blog audience. Markdown.

Let's formulate:
- core question
- prediction target and data assembly
- validation geometry
- models/preprocessing
- measuring errors
- stress tests
- calibration method
- reproducible pipeline
- implications.

Don't include performance numbers beyond sample counts and protocol counts. That's methodology. No empirical findings. Avoid claims like group leakage caused X. Can explain risk.

Need distinguish data split and region. Mention inferred IDs excluded. Missing data. Categorical.

Nested CV details. Models fixed settings perhaps enough, not all hyperparams? Methodology only, explain.

Metrics: MAE primary, etc, building macro. Bootstrap 5000 building clusters. This includes confidence methods but not results.

Ablation context. PMV match. Permutation importance details.

Calibration sensitivity methodology (labels 1,5,10,20, residual offset, no retrain; buildings >=50). Regional offset separately. Note exploratory.

Reproducibility software and AI translation maybe not necessary, but mention scripts/environment.

Finally reader takeaway and limits of methodology. No results. Approximately 2 pages.

Need title maybe "How should we validate..." Good.
</think>
# How Should We Validate a Thermal-Sensation Model for a New Building?

Machine-learning models for indoor thermal comfort are often evaluated by randomly dividing individual survey responses into training and test sets. That approach can look convincing, but it may not match the way such models are used in practice.

A designer usually wants to predict comfort in a building that was absent from the training data. A facility manager may want to know whether a model can continue working in a different climate or building type. Neither question is equivalent to predicting another survey response from buildings the model has already seen.

The central methodological contribution of this paper is therefore a distinction between three validation targets:

1. **Interpolation within known buildings:** Can the model predict additional responses from building populations already represented in the training data?
2. **Transfer to an unseen building:** Can it predict comfort in a new building drawn from broadly similar regions?
3. **Transfer to an unseen region:** Can it work across a major geographic, climatic, or study-source shift?

The study develops a workflow for making that distinction explicit, while keeping preprocessing and model selection separate from the data being evaluated.

## The prediction task

The target is the ASHRAE seven-point **thermal sensation vote**, ranging from −3 for “cold” to +3 for “hot.” It is modeled as a continuous score so that the distance between predictions can be compared directly with the magnitude of an error.

The data come from version 2.1 of the ASHRAE Global Thermal Comfort Database II, which combines environmental measurements, occupant characteristics, building metadata, and subjective comfort votes. The primary, leakage-auditable sample contains 49,231 responses from 554 buildings after applying quality checks and excluding records whose building identities are inferred rather than known.

This identity requirement is important. If two inferred records actually come from the same building, they cannot be guaranteed to remain in the same validation fold. Grouping would therefore be incomplete.

### Predictors

The physical input set consists of:

- Indoor air temperature
- Relative humidity
- Air speed
- Metabolic rate
- Clothing insulation
- Outdoor temperature

A second version adds five contextual descriptors:

- Season
- World region
- Köppen–Geiger climate class
- Building type
- Cooling strategy

Building identifiers and subject identifiers are excluded from the predictor set. Excluding an identifier does not, by itself, prevent leakage: a model may still recognize a building indirectly through correlated measurements, operating conditions, or survey patterns.

Radiant temperature is treated separately because the database release does not consistently reveal whether each value was directly measured or derived from operative and air temperature.

## The importance of validation geometry

Two five-fold protocols are applied to the same data and random seed.

### Record-wise cross-validation

Individual responses are assigned randomly to folds. Responses from the same room and building can consequently appear in both training and testing.

This protocol estimates performance for additional observations drawn from building populations already represented in the data. It is useful when the intended application is interpolation within those populations.

### Building-held-out validation

A grouped split assigns every response from a building to the same fold. A model may train on buildings A and B and be tested on entirely unseen buildings C and D.

This better represents a deployment scenario in which the model encounters a new building. All records from that target building remain excluded from training, imputation, encoding, and model selection.

### Region-held-out validation

The strongest transfer test trains on three represented world regions and evaluates on the fourth. No records from the target region contribute to training.

This is not merely a harder version of building-held-out validation. A regional holdout combines changes in climate, architecture, operation, occupant populations, and data-collection sources. It therefore measures transfer under a broad domain shift, although it cannot isolate which of those mechanisms caused the change.

## Fold-safe preprocessing and modeling

Every preprocessing operation is fitted separately inside each training fold.

### Missing values

Numeric missing values are replaced with medians calculated from the training fold only. Training-fold imputation avoids allowing the held-out records to influence even the replacement values.

Missingness is otherwise retained because it is part of the field data’s structure. This approach does not reconstruct unobserved physical conditions; it only provides a fold-safe statistical treatment of absent measurements.

### Categorical variables

Ridge regression uses one-hot encoding. Categories observed fewer than 20 times are grouped into a common category.

Tree models use ordinal encoding with an explicit unknown value. If a category does not occur in a training fold, it is encoded as unknown rather than learning a new encoding from test records.

### Candidate models

The workflow includes models with different levels of flexibility:

- A mean dummy regressor, representing the no-skill baseline
- Ridge regression, representing a regularized linear model
- Extremely randomized trees, representing a high-variance nonlinear ensemble
- Histogram gradient boosting, representing a regularized additive tree ensemble

The main comparison initially fixes all model settings in advance. This separates the effect of the validation protocol from the effect of retuning.

A second analysis nests model selection inside every outer fold. For record-wise outer folds, the inner split is ordinary K-fold; for building-held-out outer folds, it is grouped K-fold. Candidate leaf sizes are evaluated inside each inner split, and the outer test fold remains untouched until final evaluation.

This nested structure prevents the test buildings from influencing hyperparameter selection. It also helps determine whether a model ranking is robust or merely reflects one convenient set of fixed parameters.

## Measuring the right kind of error

The primary metric is **mean absolute error**, or MAE, measured directly in thermal-sensation units. Secondary measures include RMSE, \(R^2\), and the proportion of predictions within one sensation category.

The paper also distinguishes two averaging strategies.

### Record-weighted error

Every response contributes equally. Buildings with many survey records therefore have greater influence.

This answers a question about performance across the sampled volume of responses.

### Building-macro error

MAE is first calculated separately for each building and then averaged with equal weight per building.

This gives a one-record building the same influence as a building with hundreds or thousands of records. It answers a different question: how does the model perform across the portfolio of sampled buildings?

Neither metric is universally correct. The appropriate choice depends on the decision:

- A portfolio-level service estimate may favor record-weighted metrics.
- A requirement that every building type or facility work reasonably well may favor building-macro metrics.
- Both should be accompanied by coverage tables showing how records, buildings, regions, and publication sources are distributed.

### Uncertainty from grouped resampling

Paired predictions are compared using a bootstrap that resamples buildings with replacement. When a building is selected, all of its records are retained. Repeating this procedure 5,000 times produces percentile-based 95% intervals.

Resampling buildings rather than individual responses preserves the dependence among observations from the same facility. The intervals characterize sampling variation within this dataset; they do not capture uncertainty from entirely new survey campaigns or buildings.

## Diagnostic analyses

Several methodological checks help identify what a model relies on and how fragile those dependencies may be.

### Physical-only versus context-aware models

The same tree model is evaluated in two forms:

1. Six physical predictors only
2. Physical predictors plus season, region, climate, building type, and cooling strategy

This is an ablation: it asks whether contextual labels add information beyond spot measurements. It does not guarantee that those labels will transfer outside the represented pool.

### A matched PMV comparison

The database provides a PMV value for only part of the sample. The comparison therefore uses the same PMV-available records for:

- Database-provided PMV
- HGB trained on all eligible outer-training records
- HGB trained only on PMV-available outer-training records

The second HGB variant controls one important asymmetry: the comparator and machine-learning model are trained on the same population of records for which PMV is available.

This remains a retrospective model comparison, not a test of architectural design, energy consumption, or closed-loop HVAC performance.

### Permutation importance

Within each building-held-out fold, the study permutes one feature at a time and measures the resulting increase in MAE. Categories missing from training are encoded as unknown, and the procedure is averaged across folds.

Permutation importance answers a narrow question: **What did this fitted model rely on under these validation folds?** It does not establish physical causality or guarantee that the relationship will persist in a new region. Feature importance is therefore interpreted alongside transfer tests rather than in isolation.

## Exploratory calibration methods

The study examines two forms of local adjustment without treating either as a definitive adaptation procedure.

### Regional residual offset

A physical-only model trained outside a target region is applied to that region. For each of 20 seeded repetitions, 20% of the region’s buildings provide survey responses from which a residual offset is calculated. The offset is then applied to predictions for the remaining buildings.

The remaining buildings provide an independent evaluation set for that repetition. Because feedback is shared across buildings in the region, this procedure estimates a regional correction rather than adaptation to a particular target building.

### Same-building label budget

For buildings with at least 50 responses, fixed out-of-fold predictions provide an unseen-building baseline. In each repetition, 1, 5, 10, or 20 labeled responses are selected from each building. The model is not retrained; instead, the mean or median residual between observed and predicted votes is added to the remaining predictions.

The evaluation records are paired across label budgets, and building-level resampling is used to quantify uncertainty.

This is deliberately labeled an exploratory sensitivity analysis. Random survey responses from the same building are neither chronological nor person-separated, so the procedure does not establish a prospective commissioning requirement or a universal number of required local labels.

## Turning validation into an engineering workflow

The methodology leads to a practical sequence for anyone evaluating a thermal-sensation model:

1. **Define the intended decision.** State whether the model will inform design, commissioning, occupancy feedback, or operation.
2. **Define the target population.** Specify the building types, climates, regions, occupancy patterns, and control systems expected in deployment.
3. **Choose the validation unit.** Decide whether the relevant question concerns new responses, new buildings, or new regions.
4. **Keep the held-out unit isolated.** Fit imputation, encoding, feature processing, and model selection without accessing the test fold.
5. **Report multiple coverage dimensions.** Include record counts, building counts, building-size distributions, regional composition, and publication-source concentration.
6. **Report both weighting schemes.** Pair record-weighted metrics with building-macro metrics and explain what each answers.
7. **Use grouped uncertainty estimates.** Resample at the level of the shared contextual unit whenever that unit is a building.
8. **Test transport separately.** A feature’s usefulness within random or grouped folds does not establish that it will survive a geographic shift.
9. **Separate retrospective prediction checks from operational validation.** Before connecting a model to control decisions, prospective testing is needed for sensor drift, actuator response, timing, energy use, occupant overrides, and safety.

## The methodological takeaway

A thermal-sensation model should not be described simply as “accurate” or “inaccurate.” Its error depends on the question being asked.

The paper’s workflow provides a disciplined way to align validation with deployment: preserve building boundaries, isolate the test data from every fitting step, report evidence coverage at both record and building levels, and test whether contextual relationships survive transfer.

The key lesson is methodological rather than algorithmic. Before comparing algorithms or adding context variables, a modeling team should first decide what “unseen” means in the intended building decision—and then construct the validation procedure around that estimand.