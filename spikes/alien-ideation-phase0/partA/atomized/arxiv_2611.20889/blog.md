<think>
We need produce blog ~2 pages methodology only, exclude results/evaluations. Need be careful not discuss findings. Explain main ideas methodology. Maybe title, equations, sections. Around 1200-1600 words? 2 pages ~1000-1400. Focus methodology. Exclude empirical eval/results. Could mention motivation and implications but not results. Need no experiments/results. We can describe benchmark, training/evaluation perhaps methodology includes training design, but "exclude experiments, results, empirical evaluations." Training methodology is perhaps methods, but avoid evaluation episodes/hyperparameter search? They specifically request methodology only. Explain system, formulations, MPC, RL, Lagrange, hard/soft nuances, comfort cost. Could mention exact penalty and operational design. Need intuitively communicate.

Let's formulate markdown with headings. Mention their key conceptual contribution: isolate formulation from algorithm; compare same objective. Don't state outcomes. No results. Explain hard implementation caveat due infeasibility. Their hard Lagrangian is expected discounted not per step, subtly differs from equation hard. Important methodological nuance.

Need perhaps call out units and weight grid? Weight grid is experimental setup and may be included methodology, but user says exclude experiments. Could omit grid. Maybe say varying weight systematically. MPC technical specifics: 24h horizon, MILP, UKF, forecasts. RL observations and architectures. Training in parallel, hyperparam tuning, distinct episodes; but that's experimental protocol. Maybe include briefly under "Reproducible implementation" but likely methodology. Yet no results. Approx 2 pages.

Let's draft with accessible technical blog style. Ensure no claims from results. Title. Sections:
- problem: energy vs comfort
- two formulations equations
- shared testbed
- comfort violation measure
- MPC method
- RL method weighted
- constrained RL
- mapping formulations: exact penalty vs upper bound
- practical workflow and takeaway methodology.

No results language "hard behaves like large weight" perhaps that's conceptual/result, but paper's main idea. User says explore main ideas, methodology only; can explain relation analytically. Say exact penalty threshold ensures equivalence when feasible. In RL Lagrange multiplier acts adaptive weight, but upper cap makes implementation differ. Avoid empirical numbers. 

Need perhaps not mention "experiment". Let's ensure approximately 2 pages maybe 1400 words.
</think>
# Comfort as a Constraint—or a Cost: How to Formulate Energy-Efficient Building Control

Building controllers are usually asked to do two things at once:

1. Minimize heating energy.
2. Keep indoor temperature within a comfort band.

The second objective can be expressed in two fundamentally different ways. It can be a **hard constraint**, meaning the controller must satisfy the comfort bounds, or a **soft constraint**, meaning violations are allowed but penalized.

This choice changes the optimization problem itself—not merely the algorithm used to solve it. The same distinction applies whether the controller is model predictive control (MPC) or reinforcement learning (RL).

A useful way to compare these approaches is therefore to hold the plant, comfort definition, and algorithmic family constant while varying only the formulation.

## The Core Control Problem

At each control step, a building has:

- an internal state \(x_k\), including temperatures throughout the building;
- a control input \(u_k\), such as heat-pump modulation;
- an exogenous disturbance \(d_k\), such as weather, solar radiation, and occupancy-related heat gains;
- an output \(y_k\), including the zone temperature and electrical power.

The dynamics are written as

\[
x_{k+1}=f(x_k,u_k,d_k), \qquad y_k=h(x_k,u_k,d_k).
\]

The controller minimizes a stage cost \(\ell_k\), representing the electrical energy used during step \(k\). It also defines a nonnegative constraint cost \(c_k\), which is zero when comfort is satisfied and positive when the temperature leaves the comfort band.

The distinction between hard and soft comfort comes down to how \(c_k\) enters the objective.

## Formulation 1: Comfort as a Hard Constraint

The hard-constrained problem is

\[
\min_{\pi} \mathbb{E}\left[\sum_k \ell_k\right]
\quad\text{subject to}\quad
c_k=0 \text{ for every }k.
\]

In an ideal setting, the controller minimizes energy while never violating the comfort bounds.

This formulation has an important weakness: it may be infeasible. For example, a heating-only building might start outside the comfort band. With no cooling available, no sequence of heating decisions can make the initial violation disappear. Forecasting errors can create similar problems.

A hard constraint therefore needs a defined fallback behavior. In practice, one of two strategies is used:

- impose the constraint for every step, including the initial state, even though that state may already violate it;
- allow violations but give them a sufficiently large penalty.

The second strategy is easier to implement and can approximate the hard problem when feasible.

## Formulation 2: Comfort as a Penalized Cost

The soft-constrained formulation replaces the constraint with a weighted penalty:

\[
\min_{\pi} \mathbb{E}\left[\sum_k \ell_k+w c_k\right],
\qquad w>0.
\]

Here, \(w\) expresses how strongly the controller values comfort relative to energy.

- A small \(w\) allows the controller to save energy by accepting comfort violations.
- A large \(w\) makes violations increasingly expensive.
- As \(w\) grows, the soft solution approaches the hard-constrained solution when that solution is feasible.

Because comfort is now part of the objective rather than an absolute requirement, the optimization problem always has a feasible solution. The controller is not asked to satisfy an impossible condition; it is asked to trade energy against violation.

The weight \(w\) therefore acts like a policy dial. It does not simply set “how comfortable” the building is. Instead, it selects an operating point on an energy–comfort trade-off.

## Defining Comfort Violation

The comfort band changes over the day. In the building studied, the desired temperature is centered at \(22.5^\circ\text{C}\), with a narrower band while the building is occupied and a wider band otherwise:

\[
L_k=m-h_k, \qquad U_k=m+h_k,
\]

where \(m\) is the center temperature and \(h_k\) depends on occupancy.

The instantaneous comfort cost is

\[
c_k=\max(0,L_k-T_k)+\max(0,T_k-U_k).
\]

Only one of these two terms can be positive because the lower and upper bounds never cross. The episode-level violation is measured in Kelvin-hours:

\[
C=\Delta t\sum_k c_k.
\]

This formulation treats every degree of violation equally and integrates it over time. A brief, moderate temperature excursion and a longer one with a similar average deviation therefore contribute differently through the sum.

The energy cost includes the compressor, fan, and circulation pump, since all three consume electricity when the heat pump operates.

## MPC: Solving the Problem Repeatedly

Model predictive control solves a finite-horizon optimization problem at every control step.

Using a building model \(\hat f\), a state estimate \(\hat x_k\), and forecasts \(\hat d_j\), MPC predicts how its planned actions will affect temperatures over the horizon:

\[
\min_{\mathbf u}
\sum_{j=0}^{N-1}
\ell(\hat y_{j+1},u_j)+\rho c(\hat y_{j+1},u_j),
\]

subject to the model dynamics, actuator limits, and comfort bounds.

After solving the problem, MPC applies only the first control action. It then observes the building, updates its state estimate, forecasts the future again, and solves a new problem.

For the soft formulation, the penalty weight is \(\rho=w\).

For the hard formulation, \(\rho\) is set above an exact-penalty threshold. This is possible because the comfort cost is linear in the amount of violation. When the hard-constrained problem is feasible, an sufficiently large penalty reproduces its solution. If it is infeasible, the controller minimizes energy plus the least possible violation, with the penalty increasingly prioritizing comfort as \(\rho\) grows.

### The MPC implementation

The paper’s MPC uses a reduced-order thermal model containing the zone, building mass, wall, floor, and condenser temperatures. These are connected through thermal resistances. Weather, solar radiation, and internal heat gains form the disturbance model.

The optimization is a mixed-integer linear program. A binary variable indicates whether the compressor is active, while a continuous variable represents modulation. A slack variable permits comfort violations in the soft formulation.

An unscented Kalman filter estimates the hidden building temperatures from measured zone temperature and, when available, condenser heat. The controller uses a 24-hour horizon and solves a new problem whenever a re-optimization is required.

## Reinforcement Learning: Learning a Policy from Rewards

In reinforcement learning, the same soft-constrained objective becomes a reward:

\[
r_k=-\ell_k-w c_k.
\]

A policy \(\pi\) is trained to maximize the expected discounted return:

\[
J_r(\pi)=\mathbb{E}_\pi\left[\sum_k \gamma^k r_k\right].
\]

The paper uses two continuous-action, off-policy actor–critic methods:

- **DDPG** learns a deterministic policy and uses additive action noise for exploration.
- **SAC** uses a stochastic policy, includes policy entropy in its objective, and uses the minimum of two critics to reduce overestimation.

The controller observes information about the current comfort margins, time of day, previous heating command, and forecasts of ambient temperature, solar irradiation, and future comfort bounds. Forecasts are provided at several lead times, up to 12 hours ahead.

The actor and critics use small multilayer perceptrons with two hidden layers. The actor outputs a continuous action that is clipped and scaled to the heat pump’s valid modulation range. An additional action-bound penalty discourages the network from spending most of its training effort producing saturated actions that are later clipped.

## Constrained RL: Adapting the Comfort Penalty

The constrained-RL interpretation uses the energy-only reward

\[
r_k=-\ell_k
\]

and treats comfort as a separate expected cost:

\[
\max_\pi J_r(\pi)
\quad\text{subject to}\quad
J_c(\pi)\le d.
\]

The Lagrangian combines reward and constraint cost as

\[
L(\pi,\lambda)=J_r(\pi)-\lambda\bigl(J_c(\pi)-d\bigr),
\qquad \lambda\ge 0.
\]

Here, \(\lambda\) is an adaptive comfort penalty:

- it increases when expected constraint violation is too high;
- it decreases when violation is below the allowed level.

SAC-Lagrangian and primal-dual DDPG implement this by adding a cost critic to their base algorithms. The multiplier is updated using projected gradient descent:

\[
\lambda\leftarrow
\operatorname{clip}\left(
\lambda+\eta(\hat J_c-d),\,0,\,\lambda_{\max}
\right).
\]

The cost critic estimates expected discounted comfort cost, while the actor maximizes the Lagrangian objective.

This approach is related to the soft formulation because its multiplier behaves like a learned weight. However, there is an important conceptual distinction: the constrained-RL method adapts the weight during training, and its constraint applies to an expected discounted sum rather than to every step of every trajectory.

## How the Two Formulations Are Made Comparable

The paper’s methodological aim is to isolate the formulation from the learning or optimization algorithm.

For MPC:

- the soft version uses \(\rho=w\);
- the hard version uses a penalty above the exact-penalty threshold.

For RL:

- the soft version includes \(-w c_k\) in the reward;
- the constrained version learns a multiplier and caps it at \(\lambda_{\max}\).

The cap is important. It prevents the multiplier from becoming unbounded when the comfort requirement is impossible or when the estimated violation remains positive. It also means that the implemented “hard” RL controller is effectively a soft controller whose adaptive penalty has reached a large maximum value.

This provides a unified interpretation:

> Both hard formulations ultimately assign a very high price to comfort violation, but they obtain that price through different mechanisms—optimization-based exact penalty in MPC and dual ascent with a cap in RL.

## The Practical Takeaway

When comparing building controllers, the comfort formulation should be treated as a first-class design choice.

A hard constraint expresses an absolute requirement, but it may be infeasible and requires a fallback. A soft constraint always leaves the controller a feasible action, but requires an additional decision: how much energy is comfort worth?

MPC and RL can implement either idea, yet they do so with different machinery. MPC repeatedly solves a constrained optimization problem using a model. RL either folds comfort into the reward or learns a separate multiplier through dual ascent. In either case, the resulting behavior depends on how “hard” the comfort requirement is made.

Understanding that distinction is essential before attributing differences between controllers to MPC versus RL—or to a particular neural-network algorithm. The first question should be whether they are solving the same optimization problem at all.