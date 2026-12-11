<think>
We need craft ~2 pages methodology only, no experiments/results/evals. Need intuitive blog markdown. Need accurately explain architecture, equations perhaps readable. Mention floorplan prior, RLS, planner, plant mapping, schedules, safeguards. Exclude outcomes claims. Approximately maybe 1400-1700 words? 2 pages ~1200. Need no results/empirical evaluations. We can frame "method". Don't mention scores/results. Also paper title idea. Need focus how works. Let's formulate with headings, summary, intuition. Ensure not accidentally include evaluation protocol, comparisons, empirical numbers? Method contains constants okay. Requirements exclude experiments/results/empirical evaluations. We can state simulation? Probably avoid. Discuss deployment. Maybe mention target one policy. Include caveat one-step lag, coupling approximation, empty zones float and frost optional. Since methodology only.

Need explain floor plan geometry counts, priors formulas. Model equation. RLS. Planner. Mapping. Schedule handling. Disturbance estimator. Device specifics.

Let's ensure accessible technical audience. Around 1600 words perhaps.
</think>
# How an HVAC Controller Can Start with a Floor Plan—and Adapt as the Building Responds

Controlling HVAC in an unfamiliar building creates an awkward dilemma.

Model predictive control needs a reasonably accurate thermal model, but commissioning a model usually requires weeks of measurements, carefully planned experiments, or a detailed digital twin. Meanwhile, many real buildings already contain something useful: a floor plan.

The method in *Online Identification Can Replace a Floor-Plan Prior on Unseen Buildings* combines these two sources of information:

1. **Start with a simple model inferred from the floor plan.**
2. **Correct that model online using the building’s own sensor stream.**
3. **Translate model predictions into low-cost equipment commands.**

The result is not a learned policy trained on the target building. It is a reusable control algorithm that treats the floor plan as an initial guess and the live building data as a continuous correction.

## The Big Picture

Every five minutes, the controller repeats three main steps:

```text
Floor plan → initial thermal model
                         ↓
Live sensors → online model correction
                         ↓
Model → desired zone heating/cooling
                         ↓
Desired heat → airflow, pressure, reheat, and setpoints
```

Each zone gets its own lightweight model. The controller predicts how the zone will respond to different amounts of heat, computes an interval of heating or cooling that should keep the zone comfortable, and then solves for the smallest plant settings capable of delivering that amount of heat.

Nothing is fitted to the building in advance beyond a few global constants and a model derived from its geometry.

---

## 1. A Simple Physical Model for Each Zone

The controller represents each zone with a linear, first-order grey-box model:

\[
x_{k+1,i}-x_{k,i}=\theta_i^\top\phi_{k,i}
\]

where \(x_{k,i}\) is the modeled temperature of zone \(i\), and the six coefficients in \(\theta_i\) describe how the zone responds to:

- Outside-air temperature
- Heat delivered by the zone’s VAV box
- A slow thermal state representing the slab or surrounding mass
- The average temperature of the building
- Scheduled occupancy
- A constant offset

This is deliberately not a detailed building simulation. It captures only the effects needed to make near-term control decisions.

### Accounting for the thermal mass

Buildings do not respond instantly to a change in supply temperature. To represent this delay, each zone has a slow state \(m_{k,i}\), updated as an exponential average:

\[
m_{k+1,i}=m_{k,i}+\frac{x_{k+1,i}-m_{k,i}}{24}
\]

The building-mean term captures heat exchanged between zones, while the slow state approximates the way the building structure stores heat.

### Delivered heat comes from the controller’s own commands

The controller knows the heat it requested because it calculates it from the commanded airflow and discharge temperature:

\[
Q_{k,i}=C_{k,i}\frac{T^d_{k,i}-x_{k,i}}{1000}
\]

This closed-loop calculation is important. The model is trained not against some idealized actuator, but against the actual commands issued by the controller.

---

## 2. Turning the Floor Plan into an Initial Model

Using the same generic thermal parameters for every room would ignore obvious geometric differences. A small room generally responds differently from a large one, and a room next to an exterior wall loses heat differently from an interior room.

The controller therefore parses the zone map and extracts two quantities for each room:

- \(n_i\): the number of floor-plan cells inside the room
- \(e_i\): the number of cells adjacent to the exterior

Rooms are found as connected components of the interior space. The method then modifies two coefficients of the initial model:

\[
\theta_{0,2,i}=\left[s\frac{1000}{n_i}\right]^{0.5}
\]

for heat gain, and

\[
\theta_{0,1,i}=\left[1.1\frac{e_i}{n_i}\right]^{0.05}
\]

for envelope coupling.

The intuition is straightforward:

- **Smaller zones have less air volume and therefore react more strongly to a given amount of delivered heat.**
- **A larger exterior-facing share implies stronger coupling to outdoor conditions.**

The scale \(s\) is chosen from the first outside-air reading. A full geometry-based heat-gain prior is used in cold conditions, while a reduced scale is used in warm weather because the unadjusted prior would otherwise overestimate cooling response.

If the floor plan cannot be parsed reliably—for example, it is not a two-dimensional map or does not match the available zone labels—the controller falls back to a global prior shared by all zones.

This fallback is useful: the method does not require perfect metadata to operate.

---

## 3. Correcting the Model Online with Recursive Least Squares

The floor-plan model is only a starting point. As the building operates, the controller compares its temperature predictions with observed temperatures and updates the model coefficients using recursive least squares, or RLS.

At each step, it forms a feature vector:

\[
\phi_{k,i}=
[
T^o_k-x_{k,i},
Q_{k,i},
m_{k,i}-x_{k,i},
\bar{x}_k-x_{k,i},
c_k,
1
]^\top
\]

The prediction error is then used to update both:

- The parameter vector \(\theta_i\)
- The uncertainty matrix \(P_i\), which determines how strongly new observations should influence the model

The update uses a forgetting factor of \(\lambda=0.9995\). This gives the model a memory of roughly a week: recent behavior matters more than old behavior, but the controller does not discard its history too aggressively.

Several safeguards keep the online estimate stable:

- Parameters are projected into physically reasonable ranges.
- The covariance matrix is rescaled if it becomes excessively large.
- Steps with non-finite observations or implausible temperature jumps are skipped.
- Heating and cooling gains are bounded to prevent the model from producing impossible behavior.

### A faster disturbance estimate

RLS with a week-long memory reacts too slowly to some changes, such as a sudden increase in internal loads. The controller therefore maintains a separate per-zone bias \(d_i\), an exponential average of recent one-step residuals with a time constant of about 36 minutes.

RLS estimates the building’s persistent thermal behavior. The fast bias estimate captures temporary disturbances. Together, they provide the controller with a more responsive current-state estimate.

### Compensating for delayed observations

In the benchmark, observed zone temperatures lag the plant’s action by one control step. Before planning, the controller advances the latest measurement through its model using the previous command. The result is an estimated current temperature \(\hat{x}_k\), rather than the stale measurement itself.

---

## 4. Computing the Heat Needed for Comfort

The planner does not try to predict the entire day. Instead, it uses a short two-step lookahead.

For each zone, it rolls the model forward twice under two conditions:

1. With no heating or cooling, producing a free-response temperature \(x^f_H\)
2. With 1 kW of heat, producing \(x^1_H\)

The difference estimates the zone’s response gain:

\[
G_i=\max(x^1_{H,i}-x^f_{H,i},10^{-4})
\]

The controller then defines a target band slightly inside the comfort window:

\[
[L,U]=[T_{\mathrm{lo}}+0.28,\ T_{\mathrm{hi}}-0.26]
\]

Using the free response and the estimated response gain, it calculates an admissible heat interval:

\[
q_i^{\mathrm{lo}}=\frac{L-\tilde{x}_i}{G_i},
\qquad
q_i^{\mathrm{hi}}=\frac{U-\tilde{x}_i}{G_i}
\]

The interval is clipped by the zone’s actual heating and cooling capacity.

This is an approximation rather than a strict guarantee. The building-mean term means that heating one zone can also affect its neighbors, so the model’s response is not completely independent across zones. Even so, the interval provides a practical local objective without requiring a large optimization problem at every control step.

### Occupied and unoccupied zones

Occupied zones use the comfort interval. Unoccupied zones are allowed to float, avoiding unnecessary heating or cooling when comfort does not matter.

The method can also impose a soft lower-temperature target for empty zones to reduce frost risk. This is explicitly a planning target, not a guarantee that the zone will never fall below it.

---

## 5. Preparing for the Next Occupied Period

A building should not wait until occupants arrive to begin warming up. The controller therefore performs a simple optimal-start calculation before each weekday morning.

It rolls the model forward to the scheduled start:

- Once with no heating
- Once with heating beginning a few steps later

If waiting until later—even while using only 75% of the available heating capacity—would cause the zone to miss the comfort band, the controller heats at full capacity immediately. Otherwise, it waits.

This is a compact form of predictive control: the controller compares several possible start times using its current model rather than following a fixed preheating schedule.

### Night flush

Before a cooling day, the controller can run idle air handlers with cool outside air to store cooling in the building mass. This “night flush” reduces the burden on the chiller later in the day.

The controller only performs the flush when conditions are appropriate:

- Cooling is expected.
- Outside air is sufficiently cooler than return air.
- The zones are warm enough to benefit.
- The next occupied period is approaching.

Reheat valves remain closed during the flush, and the commanded airflow is included in the model update so that identification learns from it.

---

## 6. Converting Desired Heat into Equipment Commands

The planner’s output is still measured in thermal units—watts of heating or cooling. A closed-form plant-mapping layer converts that request into commands for dampers, airflow, duct pressure, reheat valves, pumps, and air handlers.

### Airflow

For each zone, the controller computes the lowest airflow capable of delivering the requested heat:

- In cooling, the airflow removes exactly the requested upper heat limit.
- In heating, the airflow delivers the requested lower heat limit without exceeding the VAV discharge-temperature cap.

This avoids the common strategy of running every zone at maximum airflow and trying to regulate temperature afterward.

### Duct static pressure

Each air handler has one static-pressure setting shared by several zones. The controller chooses the lowest pressure that allows every zone to receive its required airflow:

\[
P=2000\sqrt{\max_i\left(\frac{C_i^{\mathrm{want}}}{C_i^{\mathrm{full}}}\right)^2}
\]

Dampers are then positioned to distribute the required flow.

### Reheat

If supply air alone cannot deliver the required heating, the reheat valve opens only as much as necessary. The controller calculates the required discharge temperature and solves for the corresponding hot-water capacity.

The pump head is set by the zone requiring the most reheat. If no zone needs reheat, the pump is switched off.

### Supply-air temperature

When cooling is required, the controller evaluates a small set of supply-air setpoints between 285 K and 293 K. For each candidate, it estimates:

- Fan electricity
- Chiller electricity
- Reheat energy
- Any excess heat delivered to a zone

It chooses the candidate with the lowest estimated cost. An economizer may increase outside-air use when the outside air is cooler than return air.

---

## 7. A Control System Designed to Keep Learning

The method is attractive because its two information sources have complementary roles:

- The **floor-plan prior** provides a physically sensible starting point before operating data exists.
- **Online identification** corrects that starting point as the building reveals its true thermal behavior.
- The **planner** converts those estimates into comfort-preserving heat intervals.
- The **plant mapper** realizes those intervals with the minimum required equipment effort.

The controller is therefore neither completely model-free nor dependent on a perfect digital twin. It starts with a simple, geometry-aware approximation and progressively personalizes it using the building’s own responses.

That combination is especially relevant for new construction and retrofits: drawings may be available long before reliable operational data has been collected. The floor plan can provide the first estimate, while commissioning and everyday operation supply the corrections needed for adaptive control.