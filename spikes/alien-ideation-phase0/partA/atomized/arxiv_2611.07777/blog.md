<think>
We need answer ~2 pages markdown, methodology only, no exp/results/eval. Need transform intuitive blog. Need avoid mentioning numerical outcomes. Can discuss tradeoffs methodological perhaps not empirical. Need make clear. Likely headings. Approximately maybe 1200 words. Focus how works. Need exclude experiments/results/empirical evaluations. Explain model, E-MPC, QP, online nature, PG custom projection, PPD. Maybe intuition and workflow. No results. Need be faithful to text. Ensure equations maybe readable. Could mention computational budget as methodology. Not numerical values from experiments. Title.

Need perhaps note sources? No citations needed. Avoid "results show". Let's draft 1000-1400 words. Two pages. Methodology only.

Need perhaps call "From Reactive Heating to Online Optimization". Explain thermal RC second-order. E-MPC objective tracking, effort, price, constraints. Stack horizon. QP constant matrices, changing q,b. Algorithms.

Projected gradient custom alternating projection, offline inverse. PPD with penalty equality. Compare design tradeoffs but no evaluation. Conclude workflow and key idea. Mention online only applies first control input then replan.

No experiments/results. We can state intended characteristics. Avoid empirical claims. Let's ensure no claims based on numerical section. Use "The paper's methodological choice..." Fine.

Let's formulate.
</think>
# Online Optimization for Smarter HVAC Control

Heating, ventilation, and air-conditioning systems must satisfy several competing goals at once: keep rooms within a comfortable temperature range, track a desired temperature, respect equipment limits, and minimize electricity costs. Traditional controllers usually react to the current temperature, but they do not explicitly consider how today’s HVAC decision will affect the building over the next hour or how electricity prices may change.

The paper reframes HVAC control as an **online constrained optimization problem**. At every sampling instant, the controller predicts the building’s future behavior and chooses a control action under a strict computational budget.

This methodology combines three pieces:

1. A compact thermal model of the building  
2. Economic model predictive control (E-MPC)  
3. Two lightweight online optimization algorithms  

## 1. A Compact Model of Building Temperature

The first step is to represent the dominant thermal dynamics of a room. The paper uses a second-order **resistance-capacitance model**, which divides the building into two thermal masses:

- Indoor air, with thermal capacitance \(C_{in}\)
- The surrounding wall, with thermal capacitance \(C_w\)

The model tracks two temperatures:

\[
x =
\begin{bmatrix}
T_{in}\\
T_w
\end{bmatrix},
\]

where \(T_{in}\) is the indoor-air temperature and \(T_w\) is the average wall temperature.

Heat can flow between the indoor air and wall, while the outdoor environment affects the room through windows and exterior walls. Internal gains also enter the model through occupants and solar irradiance.

The HVAC system contributes through a single aggregate control input:

\[
u = Q_{ctrl},
\]

representing the thermal power supplied to the zone.

The continuous-time equations can be written as:

\[
\dot{x} = Ax + Bu + Ew,
\]

where \(w\) contains forecast disturbances such as:

- Outdoor temperature
- Occupancy
- Solar irradiance

The model is discretized with forward Euler:

\[
x_{k+1} = A_d x_k + B_d u_k + E_d w_k.
\]

This is a useful level of abstraction for an online controller. It captures the building’s thermal inertia while remaining inexpensive to evaluate. The wall temperature is especially important: even when the HVAC system applies substantial heating or cooling, the indoor temperature may respond slowly because the walls store and release heat.

## 2. Economic Model Predictive Control

With the thermal model in place, the controller can look ahead. At each sampling time \(k\), it optimizes over a prediction horizon of \(H\) steps.

The objective combines three terms:

1. **Reference tracking:** Keep the indoor temperature close to a desired value \(T_{ref}\).
2. **Control effort:** Avoid using more HVAC power than necessary.
3. **Electricity cost:** Account for the time-varying price \(c_h\) of electricity.

A generic objective is:

\[
\sum_{h=k}^{H+k-1}
\left[
\frac{\gamma_{trk}}{2}\lVert x_{h+1}-x_{ref}\rVert_Q^2
+
\frac{\gamma_{ctrl}}{2}\lVert u_h\rVert_R^2
+
\gamma_{price}c_hu_h
\right].
\]

This is an **economic** formulation of MPC because energy cost is not handled separately from temperature regulation. It is part of the same optimization problem.

The optimization must also satisfy:

- The predicted thermal dynamics
- Indoor-temperature comfort bounds
- Minimum and maximum HVAC power

### From a sequence of decisions to one quadratic program

At each sampling instant, the future states and controls are collected into one vector:

\[
z_k =
[
x_{k+1},\ldots,x_{H+k},
u_k,\ldots,u_{H+k-1}
]^T.
\]

The E-MPC problem can then be written in standard quadratic-program form:

\[
z_k^\star =
\arg\min_z
\frac{1}{2}z^TPz + q_k^Tz
\]

subject to

\[
A_{eq}z=b_{eq,k},
\qquad
z_{\min}\le z\le z_{\max}.
\]

Here:

- \(P\) contains the quadratic tracking and control-cost terms.
- \(q_k\) contains terms that change with the current state, forecasts, and electricity prices.
- \(A_{eq}z=b_{eq,k}\) enforces the thermal model over the prediction horizon.
- The box constraints enforce temperature and actuator limits.

With positive-definite state and input weights, the objective is strictly convex, so the feasible problem has a unique minimizer.

## 3. Why This Is an Online Optimization Problem

A conventional MPC implementation could solve each quadratic program from scratch and wait for the optimizer to converge. In an HVAC setting, that may be impractical because the controller must produce the next control action before the next sampling interval.

Two factors make this difficult:

- **Limited computation:** Controllers may run on inexpensive embedded hardware.
- **Thermal inertia:** Spending too long computing can delay the HVAC action that was supposed to begin during the current sampling interval.

The important structural observation is that the problem changes over time, but only partly. The thermal model, prediction horizon, and constraint matrices remain fixed. The state, disturbance forecasts, and electricity-price forecasts change at each sampling instant.

This creates a sequence of related quadratic programs. An online algorithm can therefore use information from one iteration to warm-start the next rather than treating every problem as completely independent.

## 4. Algorithm One: Projected Gradient Descent

The first approach is projected gradient descent. Starting from an estimate \(z_k^\ell\), it takes a gradient step:

\[
\tilde z_k^{\ell+1}
=
z_k^\ell-\alpha_{PG}(Pz_k^\ell+q_k),
\]

and then projects the result back into the feasible set:

\[
z_k^{\ell+1}
=
\Pi_{\mathcal C_k}(\tilde z_k^{\ell+1}).
\]

The feasible set is the intersection of:

- A box containing the temperature and actuator limits
- An affine set containing the thermal-dynamics constraints

\[
\mathcal C_k
=
\mathcal C_{box}\cap\mathcal C_{eq,k}.
\]

### A custom projection routine

Computing the exact projection onto this intersection would itself require solving a quadratic program. That would undermine the goal of using a cheap iterative method.

Instead, the paper uses **alternating projections**:

1. Project onto the equality-constrained set \(\mathcal C_{eq,k}\).
2. Project onto the box \(\mathcal C_{box}\).
3. Repeat for a limited number of projection steps.

Both individual projections have closed-form expressions.

For the box constraints, projection simply clips each component:

\[
\Pi_{\mathcal C_{box}}(z)
=
\min(\max(z,z_{\min}),z_{\max}).
\]

For the equality constraints, the projection is:

\[
\Pi_{\mathcal C_{eq,k}}(\tilde z)
=
\tilde z
-
A_{eq}^T(A_{eq}A_{eq}^T)^{-1}
(A_{eq}\tilde z-b_{eq,k}).
\]

Because the horizon, model, and constraint structure are fixed, the inverse term can be calculated once offline. During online operation, this projection therefore requires only matrix-vector multiplications.

The resulting algorithm has a simple interpretation: move toward a lower-cost control sequence, then repeatedly repair violations of the thermal model and physical limits.

## 5. Algorithm Two: Projected Primal-Dual Method

The second approach handles the two types of constraints differently.

The projected primal-dual method projects directly onto the box constraints:

\[
z_k^{\ell+1}
=
\Pi_{\mathcal C_{box}}
\left[
z_k^\ell
-
\alpha_{PPD}
\left(
Pz_k^\ell+q_k
+
A_{eq}^T\lambda_k^\ell
+
\rho A_{eq}^T(A_{eq}z_k^\ell-b_{eq,k})
\right)
\right].
\]

This update contains three ingredients:

- The objective gradient
- A dual term associated with the thermal-dynamics constraints
- A penalty term proportional to the current constraint violation

A dual variable is then updated using:

\[
\lambda_k^{\ell+1}
=
\lambda_k^\ell
+
\beta_{PPD}
(A_{eq}z_k^{\ell+1}-b_{eq,k}).
\]

Here:

- \(\alpha_{PPD}\) is the primal step size.
- \(\beta_{PPD}\) is the dual step size.
- \(\rho\) controls how strongly model violations are penalized.

This design gives box constraints direct priority. After every iteration, temperature and actuator bounds are respected. The thermal-dynamics equalities, however, are enforced indirectly through the dual variable and penalty term, so they are satisfied only as the iteration proceeds.

## 6. The Two Constraint-Handling Philosophies

The algorithms differ mainly in how they reconcile comfort bounds with model consistency.

### Projected gradient descent

PG attempts to compute a point close to the projection onto **all constraints simultaneously**. Its alternating projection routine is more involved, but it treats the thermal model and operational bounds as parts of one common feasible set.

### Projected primal-dual method

PPD treats the constraints asymmetrically:

- Bounds are enforced exactly at every iteration.
- Model equations are handled through a soft penalty and dual updates.

Its iterations are simpler, but more iterations may be needed to drive the model mismatch toward zero.

This is more than an implementation detail. In HVAC control, the equality constraints encode the building’s physical behavior. The box constraints encode safety and comfort requirements. The two methods effectively prioritize those requirements differently.

## 7. The Online Control Loop

The complete methodology can be summarized as a repeating cycle:

1. Measure the current indoor and wall temperatures.
2. Update forecasts for outdoor conditions, occupancy, solar irradiance, and electricity prices.
3. Construct the current E-MPC quadratic program.
4. Run a limited number of projected-gradient or projected primal-dual iterations.
5. Extract the first control input \(u_k\) from the optimized horizon.
6. Apply that HVAC action.
7. Repeat at the next sampling instant.

Only the first action is implemented immediately. The remaining decisions provide a plan that is continuously revised as new information arrives. This is the central feedback principle of MPC: solve for the future, act only on the present, and replan.

## Key Takeaway

The paper’s methodological contribution is to treat HVAC control as a stream of convex quadratic problems that must be solved within strict time limits. Its two algorithms offer different ways to handle the same structure:

- **Projected gradient descent** approximates projection onto the complete feasible set.
- **Projected primal-dual method** enforces comfort and actuator bounds directly while treating model dynamics through dual and penalty terms.

Both are designed around the central practical challenge of MPC: providing a useful control action quickly, even when the optimizer cannot fully converge before the next sampling interval.