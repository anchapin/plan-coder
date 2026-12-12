<think>
We need produce blog 2 pages methodology only, no results/evals. Need be faithful. Need likely title, headings. Approximately maybe 1400-1800 words? Two pages around 1200-1600. Focus methodology. Exclude operational characterization results. Can mention case building's role methodology. Avoid metrics/results and empirical findings. Explain pipeline. Also paper has future 2026 weird, no need. Need not include outcome findings. Include limitations methodologically perhaps. User explicitly exclude results, so don't state rankings/trends. We can frame "how it works." Technical audience. Let's draft with sections: pipeline, case/parametric, simulation, dataset, preprocessing, XGB, SHAP, boundaries. No experiments/results. Maybe mention 62,208 design schemes because dataset methodology, not result. Hyperparameters perhaps methodology, but too detailed? Include search and split. Avoid metrics. Mention cross validation. Explain SHAP.

Need ensure distinction actual operational data and independent parametric simulation. No interpolation. Weather Ganzi TMY. Geometry, variables. Ideal Loads? Paper says Ideal Air System. Honeybee Energy EnergyPlus.

Could discuss target normalization caveat.

Let's compose ~1600 words maybe.
</think>
# How to Explain Building Energy Performance with Simulation, XGBoost, and SHAP

Building energy analysis often faces a practical challenge: every design change may alter heating demand, cooling demand, and overall energy use in different—and sometimes nonlinear—ways. Testing each possibility through conventional simulation is accurate but slow. A purely statistical model can explore many combinations quickly, but its predictions may be difficult to interpret.

The methodology in this paper combines three tools into a single workflow:

1. **Parametric EnergyPlus simulation** generates building-energy data across many designs.
2. **XGBoost** learns the nonlinear relationships between design variables and energy use.
3. **SHAP explanations** reveal how each design variable contributes to individual and aggregate predictions.

The important distinction is that the machine-learning model does not replace the physics-based simulation. Instead, it learns from the simulation dataset and becomes an interpretable representation of the simulated relationships.

## 1. Starting from a Real Building

The workflow begins with an actual building in the Western Sichuan Plateau. It is a single-story reinforced-concrete structure with a floor area of approximately 968 m² and insulated exterior walls, an insulated roof, a ground-contact floor, and Low-E double-glazed windows.

Hourly operational data are used to characterize the building’s seasonal energy-use patterns. The available records are aggregated into daily and monthly profiles to expose the temporal structure of heating and cooling demand.

Importantly, the building was not occupied throughout the year. No operational data were recorded between June 2 and September 15, and the researchers did not fill this gap through interpolation or supplementation. Missing periods are therefore treated as unavailable observations rather than periods of zero consumption.

This case-building analysis serves two purposes:

- It establishes the climatic and operational context in which energy demand must be understood.
- It confirms the importance of analyzing heating and cooling separately.

The operational records do **not**, however, directly drive the later parametric analysis. The design study uses an independent, controlled model so that the influence of building parameters can be isolated systematically.

## 2. Building a Controlled Parametric Model

To investigate design effects, the researchers created a standardized rectangular building rather than modifying the case building one parameter at a time.

This simplification reduces confounding from complex architectural forms. The prototype preserves the thermal characteristics and regional climate that motivate the study, while allowing geometry, orientation, windows, and envelope properties to vary systematically.

### Design variables

The parametric model varies four groups of inputs:

- **Geometry:** building length, width, and height
- **Orientation:** eight directions around the compass
- **Window-to-wall ratio:** applied uniformly to all façades
- **Envelope construction:** alternative wall and glazing systems

Building length ranges from 6 to 16 meters, width from 5 to 10 meters, and height from 2.8 to 3.5 meters. Window-to-wall ratio ranges from 0.1 to 0.6. The study includes three wall constructions—stone masonry, grass clay, and insulated wall—and three glazing configurations: single clear glass, double Low-E glass, and double clear glass.

Some orientations of the rectangular prototype are geometrically equivalent when the same window-to-wall ratio appears on every façade. The workflow nevertheless retains them to preserve a complete, consistent parameter grid.

### Conditions held constant

Many operational assumptions remain fixed across all designs:

- Occupancy density
- Lighting and equipment power
- Operating schedules
- Heating and cooling setpoints
- Infiltration and ventilation
- Roof and ground-contact floor constructions
- Thermal zoning
- Weather boundary conditions

An **Ideal Air System** is used so that the analysis focuses on the thermal demands required to maintain indoor conditions rather than on the detailed behavior of a particular HVAC system.

Every simulation uses the Ganzi Typical Meteorological Year weather file. Keeping the weather constant is essential: any variation in the outputs can then be associated with design changes rather than with changing outdoor conditions. It also means that the resulting relationships apply to the climatic conditions represented by that weather file.

## 3. Automating Thousands of Simulations

Model generation and simulation are handled through Python, Honeybee-Energy, and EnergyPlus.

A Python program enumerates every combination of the predefined design variables. This full-factorial design produces **62,208 building configurations**. For each configuration, the program:

1. Generates the building geometry.
2. Assigns the selected orientation, envelope constructions, windows, and internal conditions.
3. Writes an EnergyPlus input file in IDF format.
4. Runs EnergyPlus through Python’s `subprocess` module.
5. Parses the simulation outputs.
6. Extracts annual heating, cooling, and total site energy.
7. Adds the design variables to the extracted outputs.

This automation turns model creation, batch simulation, and dataset construction into a repeatable pipeline.

### Defining the prediction targets

The workflow uses three targets:

\[
\text{Heating EUI}=
\frac{\text{Annual heating demand}}{\text{Floor area}}
\]

\[
\text{Cooling EUI}=
\frac{\text{Annual cooling demand}}{\text{Floor area}}
\]

\[
\text{Total EUI}=
\frac{\text{Annual total site energy}}{\text{Floor area}}
\]

Heating and cooling EUI express annual thermal demand per unit floor area. Total EUI uses EnergyPlus’s annual site-energy output divided by the same floor-area measure.

Because lighting and equipment loads are identical in every case, their contribution to total site energy is constant. Subject to consistent energy units, total EUI can therefore be understood as the combination of heating EUI, cooling EUI, and a fixed non-HVAC component.

## 4. Preparing the Dataset for Machine Learning

Before model training, the simulation records are converted into a supervised-learning table.

For each building, the features include:

- Length, width, and height
- Orientation
- Window-to-wall ratio
- Wall construction
- Window construction

Orientation, wall type, and glazing type are categorical variables, so they are converted through **one-hot encoding**. Each encoded column indicates whether a particular category is present in a building design.

The dataset is divided into an 80% training set and a 20% test set. Because it comes from a predefined full-factorial design space, the split evaluates performance within the sampled simulation space rather than extrapolation to entirely new geometries or parameter levels. Geometrically equivalent configurations can also appear in both subsets, so the test protocol should not be interpreted as evidence of generalization to unseen building types.

## 5. Learning Nonlinear Relationships with XGBoost

The researchers train separate XGBoost models for heating EUI, cooling EUI, and total EUI.

XGBoost is an ensemble method based on gradient-boosted decision trees. Each tree captures a portion of the relationship between the design variables and energy demand. Adding trees sequentially allows the model to refine earlier predictions and represent nonlinear effects and feature interactions.

This structure is useful for building-energy analysis because the design space includes several kinds of variables:

- Continuous dimensions
- Categorical envelope types
- Orientation
- Window-to-wall ratio

The same design may not affect energy use linearly. For example, a parameter can behave differently across wall constructions or building dimensions. Tree ensembles can represent these conditional relationships without requiring the researchers to specify them in advance.

### Hyperparameter selection

Model tuning uses `RandomizedSearchCV` with five-fold cross-validation. Thirty randomly selected hyperparameter combinations are evaluated, and the coefficient of determination, \(R^2\), is used as the optimization criterion.

The search covers:

- Number of estimators
- Maximum tree depth
- Learning rate
- Row and column subsampling
- Minimum child weight
- Gamma regularization

Cross-validation is performed only within the training set. Once the hyperparameters are selected, the model is retrained on the full training portion and assessed on the held-out test set.

Four types of evaluation measures are defined:

\[
R^2 = 1-\frac{\sum_i(y_i-\hat y_i)^2}
{\sum_i(y_i-\bar y)^2}
\]

\[
RMSE=\sqrt{\frac{1}{n}\sum_i(y_i-\hat y_i)^2}
\]

\[
MAE=\frac{1}{n}\sum_i|y_i-\hat y_i|
\]

\[
MAPE=\frac{100\%}{n}\sum_i\left|\frac{y_i-\hat y_i}{y_i}\right|
\]

RMSE and MAE receive particular attention for cooling because cooling EUI can approach zero, making percentage errors sensitive to very small denominators.

## 6. Making XGBoost Interpretable with SHAP

A tree ensemble may predict well while still behaving like a black box. The paper addresses this with **SHAP**, or SHapley Additive exPlanations.

SHAP treats prediction as a cooperative game among the input variables. Each feature receives a contribution reflecting how much it moves the prediction away from a baseline:

\[
f(x)=\phi_0+\sum_{i=1}^{M}\phi_i
\]

Here:

- \(f(x)\) is the model prediction for a building.
- \(\phi_0\) is the baseline prediction.
- \(\phi_i\) is the contribution assigned to feature \(i\).

A positive SHAP value means the feature pushes the prediction above the baseline; a negative value means it pushes it below. The magnitude of the value indicates the strength of that contribution.

The paper applies SHAP at two levels.

### Global feature importance

For each model, the mean absolute SHAP value is calculated for every encoded feature. This creates an importance ranking across the full dataset.

Because categorical variables are one-hot encoded, the encoded features are also regrouped at the level of the original variable. For each building, the absolute SHAP values of all dummy columns associated with a categorical variable are summed. These grouped values are then averaged across the dataset.

This distinction matters. Feature-level rankings identify specific orientations or construction types, while grouped rankings answer broader questions such as whether the wall system as a whole is more influential than orientation.

### Local response patterns

SHAP dependence and summary plots relate each feature value to its contribution to the model output. For continuous variables, the feature value can be displayed alongside the corresponding SHAP value. This reveals both the direction and nonlinearity of the model’s response.

The plots also expose interactions. A SHAP value can depend on more than one design variable at once—for example, the effect of window-to-wall ratio may differ between insulated and uninsulated walls. Such interaction patterns can be identified by comparing the distribution and color patterns across related features.

## 7. A Methodology with Clear Boundaries

This workflow provides an efficient way to move from physical simulation to interpretable design guidance. Its strength lies in the combination:

- **EnergyPlus** supplies physically grounded outputs.
- **XGBoost** compresses a large, nonlinear design space into fast predictive models.
- **SHAP** connects those predictions back to the design choices that produced them.

The method also has clear boundaries. It describes one simplified rectangular building under one weather file, fixed occupancy assumptions, standardized internal loads, and an ideal HVAC system. Geometry effects on EUI include the consequences of normalizing energy use by floor area, which changes with building length and width. The framework also does not explicitly represent vernacular forms, local construction practices, cultural landscapes, or year-to-year weather variability.

Within those boundaries, however, the workflow offers a practical template for asking not only **“How much energy might this design use?”** but also **“Which design choices are driving the answer, in what direction, and under what conditions?”**