<think>We need craft blog 2 pages methodology only, no results/empirical eval. Need infer methods from abstract and perhaps title. Need avoid claiming details unavailable. Explain pipeline: simulation dataset 32 trajectories six buildings 4 climates 2 policies, inputs historical operation setpoints weather forecasts, outputs temp/power 24h, adapt TTM, source training zero-shot target no fine tune, baselines perhaps methodology but exclude results. Mention reproducibility tools. Need be clear distinction methodology and no results. Could note article preview and details. Around maybe 1200-1600 words. Markdown headings. Don't include findings metrics. Let's compose accessible.</think>

# Building a Transferable HVAC Model with Tiny Time Mixers

Advanced building climate control often begins with a difficult data problem: every building behaves differently, and collecting enough operating data to train a reliable predictive model can be expensive and slow.

A model designed for one building may also fail when moved to another. Differences in construction, occupancy, climate, equipment, and control policy can make past experience only partially relevant.

This paper explores a different approach: adapting IBM’s **TinyTimeMixer (TTM)**—a compact time-series foundation model—into a predictive HVAC surrogate that can be trained using data from multiple source buildings and applied to a target building without additional fine-tuning.

The focus is not a new control algorithm by itself. Instead, the proposed methodology creates a reusable predictive layer between a building controller and its physical environment.

## Why HVAC systems need predictive models

Heating, ventilation, and air-conditioning systems must anticipate what will happen over the next day. A useful controller needs to estimate:

- How indoor temperature will evolve
- How much HVAC power will be required
- How proposed control actions will change future conditions
- How outdoor weather will affect the building
- How recent operating history should influence those forecasts

These forecasts can support decisions such as preheating a space, adjusting equipment schedules, or changing temperature setpoints in advance.

However, a conventional model usually needs substantial data from the specific building it will control. That creates a practical obstacle: by the time enough data has been collected, much of the potential benefit from smarter control may already have been missed.

The central methodological idea is to replace the building-specific model with a **control-conditioned surrogate** learned from a collection of buildings.

## What “control-conditioned” means

In this approach, the model does more than forecast from historical measurements alone. Its inputs include three main groups of information.

### 1. Historical building operation

The model can use recent observations such as indoor temperature, HVAC power, and other operational history. This gives it a picture of the building’s current state and recent dynamics.

### 2. Proposed setpoints

The controller supplies the setpoints it plans to apply or is considering applying. This is what makes the model *control-conditioned*: the forecast changes according to the intended operating decisions rather than assuming that yesterday’s control sequence will simply repeat.

Including setpoints allows the surrogate to approximate the relationship between control actions and future building behavior.

### 3. Weather forecasts

Outdoor conditions are essential for predicting thermal dynamics. Weather forecasts provide anticipated external disturbances, allowing the model to distinguish between changes caused by the building itself and changes caused by its environment.

Together, these inputs form a multivariate sequence that the adapted TTM processes to predict two quantities simultaneously:

- **Indoor temperature**
- **HVAC power**

The shared multi-output setup reflects the fact that temperature and power consumption are closely coupled: the same weather and control decisions influence both.

## Building a diverse simulated training corpus

The methodology uses simulation to create a controlled and reproducible collection of building trajectories. The dataset covers:

- Six building configurations
- Four climate contexts
- Two control policies
- One year of operation per trajectory

This produces 32 simulated trajectories across different combinations of building characteristics, environmental conditions, and control behavior.

Simulation is particularly useful for developing a transferable methodology because it makes it possible to vary building and climate conditions systematically. The same generation process can also be reproduced and extended as more configurations are added.

The broader dataset-generation workflow is described in a separate MethodsX dataset study. The paper relies on established building-simulation and machine-learning infrastructure, including EnergyPlus, SINERGYM, BOPTEST, and IBM’s TTM implementation.

## Adapting TinyTimeMixer for HVAC forecasting

TTM is a compact, pre-trained time-series foundation model designed for forecasting tasks. Rather than training a new model from scratch, the methodology adapts its existing forecasting structure to the HVAC domain.

The adaptation changes the model from a general time-series forecaster into a domain-specific surrogate by teaching it the relationships among:

- Building-state variables
- Control setpoints
- Weather inputs
- Future indoor temperature
- Future HVAC power

The model is then trained on trajectories from the source buildings. Because each example contains both control context and corresponding future outcomes, the model learns not only how time series evolve, but how they evolve under particular HVAC decisions.

A key design choice is **joint forecasting**. Predicting temperature and power together gives the model a more complete representation of the operating state. It also mirrors the information needs of downstream controllers, which may care about comfort, energy consumption, or both.

## Transferring the model to an unseen building

The transfer stage is deliberately simple: the source-trained model is applied directly to the target building in **zero-shot mode**.

Zero-shot here means that no target-building data is used to update or fine-tune the model’s parameters. The model must therefore rely on knowledge acquired from the source-building trajectories.

This is the methodological feature that distinguishes the approach from conventional supervised learning. Rather than fitting a new model to the target site, the workflow becomes:

1. Generate diverse source-building trajectories.
2. Adapt and train TTM on those trajectories.
3. Supply a new building’s history, proposed setpoints, and weather forecast.
4. Forecast future indoor temperature and HVAC power directly.

In principle, this reduces the amount of target-specific training data required. It also changes the role of target-site data: if any data are available, they can potentially support assessment or adaptation without being a prerequisite for the initial prediction.

## Designing the comparison with standard alternatives

To place the transfer methodology in context, the study includes standard supervised-learning alternatives: an LSTM and a gradient-boosted tree model using LightGBM.

These models represent two common approaches to HVAC time-series prediction:

- **LSTM:** A recurrent neural network that learns sequential dependencies directly from data.
- **LightGBM:** A tree-based model that captures nonlinear relationships and interactions through structured splits.

The methodological comparison asks a practical question: what changes when a compact foundation model is trained across source buildings instead of relying primarily on data from one building?

The source-trained TTM and target-specific baselines are evaluated under the same forecasting task: predicting indoor temperature and HVAC power over a 24-hour horizon. This keeps the comparison centered on the learning strategy rather than on a different forecasting objective.

## Reproducible model development and deployment

The methodology is designed around reproducibility at several layers.

### Reproducible simulation

Building trajectories are generated with established simulation tools rather than collected as an opaque, one-off dataset. This makes the underlying building, climate, and control combinations inspectable.

### Reproducible training workflow

The workflow uses established software for simulation, forecasting, experiment tracking, and hyperparameter optimization. The study also uses early stopping and Hyperband-style sweeps to manage the training process.

### Public artifacts

The trained checkpoints are published in the **TTM4HVAC collection on Hugging Face**, while inference code and usage instructions are provided through the associated model card. The dataset study documents the generation workflow and provides access to the underlying data.

These artifacts support three different needs:

- **Reproducibility:** The model and data can be regenerated or inspected.
- **Benchmarking:** Other teams can compare methods under a common forecasting setup.
- **Deployment:** The released checkpoints provide a practical starting point for inference.

## How the surrogate fits into a larger control system

The proposed methodology should be viewed as one component of a climate-control architecture rather than a complete controller.

A typical operational loop would look like this:

1. Gather recent building measurements.
2. Obtain an outdoor weather forecast.
3. Propose candidate temperature or HVAC setpoints.
4. Pass the historical data, weather, and candidate setpoints to the TTM surrogate.
5. Forecast indoor temperature and HVAC power for the control horizon.
6. Compare candidate actions using a controller objective.
7. Apply the selected control action.
8. Repeat as new observations become available.

This arrangement resembles model-predictive control: a predictive model is used to evaluate possible future actions. The TTM-based surrogate replaces a bespoke physics or data-driven model while leaving the decision-making policy separate.

That separation is useful because the same forecast model can potentially support different control objectives. One controller might emphasize thermal comfort, another energy use, and another equipment constraints. The predictive layer provides the forward-looking behavior; the optimization layer determines what to do with it.

## The methodological takeaway

This paper’s main contribution is a concrete recipe for making a time-series foundation model useful across buildings:

- Build a diverse simulated corpus rather than relying on one building’s history.
- Encode control intentions as model inputs.
- Forecast physically meaningful outputs jointly.
- Train the foundation model across source domains.
- Transfer it to a new building in zero-shot mode.
- Release data, checkpoints, and inference instructions to make the approach testable and reusable.

The broader lesson is that foundation-model transfer can be adapted to specialized physical systems. The model does not need to “understand” architecture in the way a physics engine does. Instead, it learns recurring temporal and control patterns from many examples and applies those patterns to a new building.

That does not eliminate the importance of careful validation, simulation quality, or domain coverage. It does, however, offer a practical way to replace repeated building-specific model development with a shared, transferable forecasting workflow.