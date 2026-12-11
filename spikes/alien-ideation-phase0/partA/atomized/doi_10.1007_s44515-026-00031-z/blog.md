<think>
We need craft blog post markdown ~2 pages, methodology only exclude experiments results empirical evaluations. Need not mention results. Need explain intuitive. We can organize title, why, architecture, RC physics, PINN loss, FL loop, prediction, why it matters, caveats maybe methodological limitations not empirical results. Need be faithful, no fabricated. User asks convert paper. Avoid experiments/results. Could mention setup as methodology but perhaps no data/results. Approximately 2 pages maybe 1200-1600 words? Desired 5. We can do ~1400. Include equations simplified. Ensure no results. Use headings. Maybe note source paper in intro. No citations necessary. Let's formulate.
</think>
# Building a Shared Indoor-Temperature Model Without Sharing Building Data

Modern HVAC controllers can save energy, reduce peak demand, and improve comfort—but they depend on an accurate model of how a building’s temperature evolves. A model that performs well in one office may not transfer cleanly to another building with different construction, occupancy, solar exposure, or equipment.

A promising solution is to combine three ideas:

1. **Federated learning**, so buildings can collaborate without centralizing their raw operating data.
2. **Physics-informed neural networks**, so predictions remain consistent with building heat-transfer behavior.
3. **Grey-box RC models**, which translate building physics into a compact set of interpretable equations.

Together, these ideas form a **federated physics-informed neural network (FL-PINN)** for indoor-temperature prediction. This post focuses on the methodology: how the system represents thermal dynamics, how it trains, and how multiple buildings contribute to a shared model.

---

## The Core Problem: Every Building Is Different

Building thermal behavior can be represented at several levels of complexity.

- **White-box models** describe detailed physical processes using engineering drawings, construction data, and equipment specifications.
- **Black-box models** learn input-output relationships directly from data.
- **Grey-box models** strike a middle ground by expressing physical behavior with a simplified mathematical structure.

For building control, grey-box models are especially useful because they retain physical meaning without the overhead of a detailed simulation. However, a model calibrated for one zone still requires local calibration, and calibrating hundreds of buildings independently is expensive and difficult to scale.

Federated learning offers another route to shared knowledge. Each building trains on its own data, while the participants exchange model updates rather than raw measurements. This can preserve privacy and allow a common model to capture patterns shared across buildings.

The limitation is that a purely data-driven federated model has no explicit reason to respect thermal principles. It may fit the training data well while producing physically implausible predictions, especially for a new building or a future operating condition.

The proposed methodology addresses this by adding an RC thermal model as a physical constraint during federated training.

---

## Step 1: Build a Simple Physical Model of Each Zone

The first stage creates a local **resistance-capacitance (RC) model** for each building zone. An RC model is analogous to an electrical circuit:

- **Thermal resistance** represents opposition to heat flow.
- **Thermal capacitance** represents the ability of a material to store heat.

The model uses two principal temperature states:

- The temperature of the building envelope
- The indoor room-air temperature

The envelope exchanges heat with outdoor air through an exterior thermal resistance and with the room through an interior resistance. The room is also connected to an adjacent space, such as a corridor or neighboring office.

The model is driven by several physical and operational inputs:

- Outdoor-air temperature
- Solar radiation
- Lighting heat gain
- Internal heat gain from occupants and equipment
- HVAC cooling power
- Adjacent-zone temperature

Its behavior is written as two first-order heat-balance equations:

\[
C_e\dot{T}_e =
\frac{T_{out}-T_e}{R_{ce}}
+
\frac{T_{room}-T_e}{R_{cr}}
+
\alpha_e\dot Q_{solar}
+
(1-\beta)\dot Q_{internal}
+
(1-\gamma)\dot Q_{lighting}
\]

\[
C_r\dot{T}_{room} =
\frac{T_e-T_{room}}{R_{cr}}
+
\frac{T_{adjacent}-T_{room}}{R_{ra}}
+
\alpha_r\dot Q_{solar}
+
\beta\dot Q_{internal}
+
\gamma\dot Q_{lighting}
+
\dot Q_{cooling}
\]

Here, the coefficients \(\alpha\), \(\beta\), and \(\gamma\) describe how solar radiation, internal heat, and lighting heat are distributed between the envelope and the room.

Although these equations are continuous, the measured data arrive at discrete time intervals. The model is therefore converted into state-space form and discretized for the selected sampling interval.

### Local parameter identification

The unknown parameters include:

- Thermal resistances \(R\)
- Thermal capacitances \(C\)
- Solar and internal-heat distribution coefficients

They are estimated with nonlinear optimization. The objective is to minimize the normalized difference between simulated and measured room temperatures.

Each building zone consequently produces its own parameter set. These local models provide the initial understanding of each client’s thermal behavior.

---

## Step 2: Aggregate the RC Parameters into a Global Physical Model

Using every local RC model directly would make the physics constraint client-specific. Instead, the method creates one **global RC model** that represents the common thermal characteristics of the participating zones.

Because zones differ in size, their raw parameters cannot be averaged directly. The parameters are therefore normalized:

- Thermal resistances are normalized by the relevant surface area.
- Thermal capacitances are normalized by the associated thermal volume.

The normalized local parameter sets are then aggregated into a global RC model.

This global model becomes the shared physical reference for neural-network training. It does not need to reproduce every detail of an individual zone; instead, it provides a common approximation of how the participating buildings store and exchange heat.

---

## Step 3: Turn the RC Model into a Physics Constraint

The neural network is trained to predict the next indoor temperature from a sequence of recent observations. During training, it receives two kinds of guidance.

### Data loss: fit the measurements

The first term is a conventional mean-squared prediction error:

\[
L_{data}
=
\frac{1}{N}
\sum_{i=1}^{N}
\left(
\hat T_{room,i}-T_{measured,i}
\right)^2
\]

This term encourages the network to reproduce observed indoor temperatures.

### Physics loss: agree with the RC model

The second term measures the difference between the neural network’s prediction and the temperature generated by the global RC model:

\[
L_{physics}
=
\frac{1}{N}
\sum_{i=1}^{N}
\left(
\hat T_{room,i}-T_{RC,i}
\right)^2
\]

The RC model is run using each client’s physical inputs, including outdoor conditions, solar radiation, internal gains, cooling power, and adjacent-zone temperature. Its output is normalized with the same indoor-temperature statistics used for the neural network’s output, keeping the two loss components on a comparable scale.

The complete local objective is:

\[
L =
\alpha L_{data}
+
(1-\alpha)L_{physics}
+
\mu\|\theta-\theta_g\|_2^2
\]

The weighting coefficient \(\alpha\) balances measured-data agreement against physical consistency. The final term is a FedProx-style proximal penalty. It discourages a client’s local model from moving too far away from the current global model, reducing client drift when buildings have different data distributions.

In intuitive terms, the network is asked to satisfy three conditions:

1. Match the building’s measured temperature.
2. Remain consistent with the RC thermal model.
3. Avoid making an unnecessarily large departure from the shared model.

---

## Step 4: Prepare the Learning Sequences

Before local training, each client normalizes its dataset using its own means and standard deviations. Client-specific normalization is important because indoor temperatures, solar gains, HVAC operation, and other variables can have different distributions across buildings.

The measurements are then converted into sliding sequences:

- **Input window:** the previous three hours
- **Sampling interval:** 15 minutes
- **History length:** 12 time steps
- **Prediction target:** room temperature at the next 15-minute step

Each input sequence contains seven variables:

1. Indoor room temperature
2. Outdoor temperature
3. Solar heat gain
4. Lighting heat gain
5. Internal heat gain
6. HVAC cooling input
7. Corridor or adjacent-zone temperature

The output is the indoor room temperature for the next time step.

---

## Step 5: Use an LSTM to Learn Temporal Dynamics

The prediction model uses a sequence-based architecture:

1. An input layer receives the historical sequences.
2. Two stacked LSTM layers capture temporal dependencies.
3. Layer normalization and dropout are applied after each LSTM.
4. A fully connected layer with 32 neurons and ReLU activation processes the learned representation.
5. A final one-neuron layer produces the next indoor temperature.

LSTMs are useful here because thermal response depends on more than the current condition. The effect of solar radiation or HVAC operation unfolds over several time steps, and the model must account for the thermal inertia of the zone.

The physics is not built directly into the network architecture. It enters through the loss function, where the network’s output is compared with the RC model’s output.

---

## Step 6: Train Across Buildings with Federated Learning

The training process follows a repeated server-client cycle.

### Initialization

The central server creates a global neural-network model and sends the same parameters to every participating client. All clients use the same architecture and begin each communication round from the current global model.

### Local training

Each client trains the model using only its own data. During each local update, the objective combines:

- Measurement error
- Agreement with the global RC model
- Proximity to the global neural-network parameters

This is the key distinction from conventional federated learning: the local updates are not guided by prediction error alone.

### Parameter update

After local training, client \(i\) calculates the change from the global parameters received at the beginning of the round:

\[
\Delta\theta_i = \theta_i-\theta_g
\]

Only these parameter updates are sent to the server. The raw measurements never leave the client.

### Weighted aggregation

The server weights each client according to its number of training sequences:

\[
w_i=\frac{N_i}{\sum_j N_j}
\]

It then combines the client updates:

\[
\Delta\theta_g=\sum_i w_i\Delta\theta_i
\]

and updates the global model:

\[
\theta_g^{r+1}=\theta_g^r+\Delta\theta_g
\]

The updated model is redistributed to the clients, and the cycle repeats.

In the reported implementation, the process uses 200 communication rounds, ten local epochs per round, Adam optimization, and a batch size of 16. FedProx is used to stabilize local training across heterogeneous clients.

---

## Step 7: Produce One-Step and Multi-Step Forecasts

The same trained model supports two forecasting modes.

### One-step-ahead prediction

The model receives measured indoor temperatures from the previous three hours and predicts the temperature at the next 15-minute step. Measured history is available throughout this procedure.

### Recursive multi-step prediction

For longer forecasting, the model generates a temperature and feeds that prediction back into the next input sequence. The remaining disturbance and control variables are retained from the measured sequence.

This recursive structure reveals how the network handles evolving operating conditions without requiring a separate model for each forecast horizon. It also means that an early prediction error can influence subsequent predictions.

---

## Why the Combination Matters

The methodology separates the responsibilities of its components:

- The **RC model** provides a physically meaningful description of heat flow.
- The **neural network** learns patterns and nonlinear relationships from operational history.
- The **federated process** allows multiple buildings to contribute knowledge without centralizing their data.
- The **FedProx penalty** keeps local optimization aligned with the shared model.

The result is not simply “a neural network with a physics penalty.” It is a collaborative modeling pipeline: first identify physical behavior locally, consolidate it into a shared RC representation, and then use that representation to coordinate federated learning.

For advanced building control, this architecture offers a practical bridge between detailed physics and scalable data-driven modeling. Its shared model could ultimately serve as a prediction environment for control strategies such as reinforcement learning or trajectory-based HVAC optimization.

The main methodological limitations are equally important: the physical model is intentionally simplified, the participating buildings are relatively homogeneous, and multi-step forecasts assume that future disturbances and control inputs are available. Extending the approach to more diverse buildings, seasonal data, forecast weather inputs, and genuinely optimized HVAC actions would make the framework more useful in real-world model-predictive control.