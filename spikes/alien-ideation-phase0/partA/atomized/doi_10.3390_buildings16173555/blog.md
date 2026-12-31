<think>
We need craft blog ~2 pages methodology only, no results empirical evaluations. Need transform. Need ensure exclude results even abstract says findings. Discuss methodology. Markdown headings. Maybe title, intro, workflow, heatwaves, building simulation, metrics, ML, explainability, strategy mapping, limitations perhaps methodological scope. Don't mention results. Approximately maybe 1200-1500 words. Technical accessible. Need use paper specifics accurately. No experiments/results. Could mention sample sizes methodology. "36 events, 18,000 simulations". Exclude results, not data/method. Explain indicators. Caveat perhaps assumptions. Need perhaps point out future article date weird irrelevant.

Let's compose around 1400 words. No experiments results. "The study asks..." Fine.

Need methodology only focus how works. Avoid reporting findings like thresholds 27, durations 4/6. Those are results. Do not mention model performance. Could say models assessed case-level/event-level holdout, but no performance numbers. That's methodology. Do not infer findings.

Need explain ALE vs PDP, SHAP. Include equations maybe C and NCR conceptual. Could mention hierarchical data and splitting.

Let's formulate.
</think>
# Beyond the “Open the Windows” Rule: Modeling Night Ventilation During Heatwaves

Night ventilation is often presented as a simple cooling strategy: open the windows after a hot day, admit cooler nighttime air, and let the building recover before the next heatwave day.

The problem is that heatwaves are not uniform. Some arrive with unusually cool nights; others remain hot after sunset. They also vary in duration, cumulative intensity, solar exposure, and the timing of their peak temperatures. Meanwhile, every building responds differently depending on its thermal mass, window arrangement, and ventilation schedule.

A research framework developed for this study treats night ventilation as a **conditional decision problem**. Instead of asking, “Does night ventilation work?” it asks:

> Under a particular heatwave, building configuration, and opening schedule, when is ventilation likely to provide net nighttime cooling?

To answer that question, the study combines historical heatwave characterization, parametric building simulation, machine learning, and explainable analysis.

## 1. Representing Heatwaves as Distinct Events

The workflow begins with hourly meteorological data for central Shanghai. The dataset includes air and dew-point temperature, surface pressure, and solar and longwave radiation.

Heatwaves are identified using a moving climatological threshold rather than a single fixed temperature. For each calendar day from June through October, daily maximum temperatures within a ±7-day window are pooled across the 1991–2020 baseline. The 90th percentile of that local distribution becomes the threshold for that day.

Any sequence lasting at least two days and exceeding the corresponding threshold is treated as a heatwave. This procedure identifies 36 events from the 2021–2026 study period.

Each event is then described by an eight-indicator “morphology vector” covering:

- Event duration and persistence  
- Cumulative heat intensity  
- Peak and minimum temperatures  
- The nighttime temperature profile  
- Available nighttime cooling potential  
- Solar and radiative loading  
- Timing of the heat peak  
- Variability within the event  

Nighttime indicators use a consistent 19:00–07:00 evaluation period. Treating every event as a separate scenario is important: it preserves the climatic diversity that would be lost if the simulations used only one generic “design heatwave.”

## 2. Building a Parametric Thermal Model

The building model is a prototype room measuring 3 × 5 × 3 meters, designed to isolate the variables of interest. Geometry, envelope finishes, internal conditions, and other operating assumptions are held constant.

The model is developed in Rhino and Grasshopper, connected to OpenStudio and EnergyPlus, and simulated at an hourly time step.

### Thermal mass

Three wall configurations represent low, medium, and high thermal mass. They differ in the material properties and thickness of the principal heat-storage layer while retaining nearly the same overall U-value. This design separates two concepts that are often conflated:

- **Steady-state insulation:** how quickly heat passes through the wall  
- **Thermal storage:** how much heat the wall can absorb, delay, and later release  

The three cases use wall assemblies based on gypsum board, lightweight concrete, and heavyweight concrete. Their areal heat capacities are calculated as:

\[
C = \rho c_p \delta
\]

where density \((\rho)\), specific heat capacity \((c_p)\), and layer thickness \((\delta)\) determine the heat stored per unit area.

### Ventilation configuration

Two natural-ventilation arrangements are modeled:

1. **Single-sided ventilation:** operable windows are located only on the south façade.  
2. **Cross-ventilation:** opposing north and south windows provide a potential through-flow path.

Natural ventilation is represented with EnergyPlus’s `ZoneVentilation:WindandStackOpenArea`, which estimates airflow from operable area, indoor–outdoor temperature difference, wind, opening characteristics, and stack effect.

The model does not resolve individual jets, recirculation cells, or room-scale flow patterns. Instead, it provides a consistent zone-level representation across all cases. Surface convection is calculated separately through EnergyPlus’s standard envelope heat-balance routines.

## 3. Exploring the Strategy Space

The building and ventilation variables are combined using Latin hypercube sampling, which spreads cases more evenly across a high-dimensional parameter space than simple random sampling.

The sampled variables include:

- Three thermal-mass levels  
- Two ventilation configurations  
- Window-to-wall ratio, from 0.10 to 0.70  
- Openable fraction  
- Opening start time  
- Opening duration  

Five hundred parameter combinations are generated and simulated for each of the 36 heatwaves, producing 18,000 EnergyPlus cases.

Because the same event-level climate information applies to all 500 cases associated with a given heatwave, the resulting dataset is hierarchical rather than 18,000 independent climate observations. It contains 36 climatic scenarios nested within a much larger parametric design space.

Windows follow deterministic schedules. There is no automatic temperature-based cutoff, so the model can evaluate what happens when ventilation continues even if the indoor–outdoor temperature difference becomes unfavorable.

## 4. Measuring More Than Peak Temperature

Night ventilation can alter several different parts of a building’s thermal trajectory. The framework therefore calculates six response indicators from the hourly simulation output.

| Response | What it measures |
|---|---|
| Mean daytime peak temperature | Typical maximum daytime indoor temperature |
| Maximum continuous overheating duration | Longest uninterrupted period above the overheating threshold |
| Mean peak temperature lag | Difference between the timing of daily indoor and outdoor temperature peaks |
| Mean nighttime overheating degree | Average magnitude of nighttime temperature exceedance |
| Nighttime thermal recovery time | Time required to return below the threshold and remain there |
| Nighttime cooling rate | Average indoor temperature change per hour during the relevant nighttime opening interval |

This multidimensional approach reflects the different roles thermal mass and ventilation can play. A building may lower its peak while retaining heat, delay warming without recovering quickly, or recover efficiently during part of the night while still becoming overheated overall.

For the nighttime cooling rate, the analysis window is the overlap between the scheduled opening period and 19:00–07:00. A positive value indicates net indoor cooling over that interval; a negative value indicates net warming. The measure is intentionally duration-normalized, allowing different opening schedules to be compared on a common basis.

## 5. Learning Nonlinear Relationships

Six independent XGBoost regression models are trained, one for each thermal response. Every model receives the same 16 predictors: the eight heatwave morphology indicators, thermal mass, ventilation configuration, window design, and opening schedule.

The choice of gradient-boosted trees is well suited to the problem because the relationships are likely to include:

- Thresholds and saturation points  
- Nonlinear trends  
- Interactions between climate and building properties  
- Reversals under different ventilation configurations  

The data are split into training, validation, and test subsets at the case level, with stratification by heatwave event. Hyperparameters are tuned using Optuna and tree-structured Parzen estimators over five-fold cross-validation.

A separate event-level holdout procedure reserves six complete heatwaves for evaluation. Unlike the ordinary case-level split—which tests interpolation among cases drawn from familiar events—the event-level procedure asks whether the models can predict buildings exposed to heatwaves entirely excluded during development.

This distinction is central to how the models should be used: high case-level accuracy and out-of-event generalization are different questions.

## 6. Making the Models Interpretable

Predictive models alone are not enough for operational guidance. The study therefore combines several complementary explanation methods.

### SHAP

SHAP values decompose each prediction into the contribution of individual features. Aggregated SHAP values reveal which variables matter globally and whether high or low values tend to raise or lower a response.

TreeSHAP interaction values extend this analysis to pairwise effects. These are especially useful for detecting cases such as ventilation configuration changing the effect of opening time or window size.

### Accumulated Local Effects

Accumulated Local Effects, or ALE, is used to trace nonlinear relationships for continuous variables. Unlike partial dependence plots, ALE evaluates changes within local neighborhoods of the data and accumulates them according to the observed distribution. This reduces the risk of interpreting unrealistic combinations created when predictors are correlated.

The eight morphology indicators and the continuous building variables are divided into 20 quantile intervals. Local changes in model predictions are calculated within each interval and then accumulated and centered. Low-order polynomial curves help reveal broad trends such as monotonic change, saturation, or reversal without replacing the underlying ALE estimates.

Bootstrap resampling within heatwave groups is used to construct confidence intervals around the estimated effects.

### Response Relationships

The six thermal responses are also compared directly using Spearman rank correlations, density distributions, and bivariate plots. This step checks whether the indicators provide genuinely different information or whether some are largely substitutes for others.

## 7. Converting Explanations into Operating Maps

The final step translates the model into a decision tool. For each combination of thermal mass and ventilation configuration, the predicted nighttime cooling rate is mapped onto a two-dimensional space defined by:

- **Horizontal axis:** opening start time  
- **Vertical axis:** opening duration  

For each coordinate, thermal mass, ventilation configuration, start time, and duration are fixed, while the remaining heatwave and building predictors are averaged over their observed distributions. The model then supplies the mean predicted nighttime cooling rate.

The zero-cooling line acts as the operational boundary:

- Above the boundary: predicted net nighttime cooling  
- Below the boundary: predicted net warming  

These maps do not imply a universal rule. They are conditional operating landscapes: the appropriate start time and duration depend jointly on the heatwave’s characteristics and the building’s physical configuration.

## A Methodology for Conditional Guidance

The framework’s central contribution is methodological: it replaces a one-size-fits-all rule with an interpretable pipeline connecting **event morphology → building behavior → ventilation strategy → thermal outcome**.

That pipeline can support forecast-informed night-ventilation controls, passive-design comparisons, and resilience-oriented retrofit decisions. More broadly, it demonstrates how large simulation datasets can be used not only to predict building performance, but also to expose the conditions under which a passive strategy is likely to help—or fail.