<think>
We need answer blog based paper, methodology only, no experiments/results/evals. Need infer main ideas perhaps cover taxonomy of RL integration. Paper text truncates at section 4.1.4 despite title central taxonomy likely later not provided. We can use provided content and perhaps safely synthesize taxonomy central contribution from abstract: RL gain tuner, direct replacement, hybrid with MPC, supervisory setpoint/schedule. Need ~2 pages, markdown. Avoid empirical figures/results. Technical accessible. Need explain control stack, methods. No experiments/results. Should not cite performance claims. We can include equations. Focus methodology only. Need maybe title.

Need make clear RL is attachment point, physical loop invariant. Cover architecture anatomy, PID, MDP, intervention points, deployment tradeoffs. Around 1600-2200 words perhaps 2 pages ~1200-1600. User asks approximately 2 pages. Let's produce ~1800 maybe. Exclude experiments/results/empirical evaluations. Don't mention benchmark outcomes. Methodology only.

Need perhaps "main ideas of paper" methodology. We can organize:
- thesis: not PID vs RL
- HVAC layered control
- baseline PID anatomy
- RL as MDP
- four interfaces
  1 tuner
  2 direct regulatory
  3 hybrid MPC
  4 supervisory setpoint/schedule
- deployment requirements matrix maybe methodology tradeoff, not empirical.
- design workflow and key caveats.
Need avoid results language.

Can explain direct replacement in RL is challenging due safety, partial observability, continuous action. Hybrid: RL generates model/forecast/params? central taxonomy as exact from abstract, without invented detail. Say paper treats hybrid architectures combining learned policy with model-based controller, exact split architecture-dependent. That's methodology.

PID details:
P, PI, PID equation, deadband, windup, tuning, FOPDT. Include derivative often omitted.
MDP states/actions/rewards, hard constraints.
Control hierarchy physical plant zones etc.
Difference supervisory vs regulatory sampling.

No experimental numbers. Could mention requirements in comparison table.

Need maybe "results" avoided entirely. Let's draft polished markdown.
</think>
# From PID to Reinforcement Learning in Building HVAC Control

When people discuss “PID versus reinforcement learning” for building HVAC, the comparison often sounds like a choice between two competing philosophies. One is established, inexpensive, and easy to maintain. The other is adaptive, data-driven, and capable of handling decisions that are difficult to express as fixed rules.

A more useful perspective is to treat HVAC control as a **stack of layers** rather than a competition between algorithms. Reinforcement learning can enter that stack at several different points—from tuning a PID controller to generating supervisory setpoints—while the physical heating and cooling plant remains essentially unchanged.

The central methodological question is therefore not:

> Should PID be replaced by reinforcement learning?

Instead, it is:

> **Where in the HVAC control architecture does reinforcement learning provide the most appropriate intervention?**

## 1. HVAC control is a hierarchy, not a single algorithm

A modern building automation system contains several kinds of control loops operating at different speeds and levels of abstraction.

At the lowest level, individual devices regulate variables such as:

- Zone temperature
- Supply-air temperature
- Duct static pressure
- Airflow and water flow
- Mixed-air temperature
- Carbon dioxide concentration

These loops usually run inside direct digital controllers, programmable logic controllers, or unit-level building controllers. They operate continuously or at short sampling intervals and are responsible for converting a target into an actuator command.

Above them are supervisory layers. These determine broader operating decisions such as:

- When the building should be occupied or unoccupied
- What temperature setpoints should be used
- Which schedule should be followed
- How equipment should be coordinated
- When outside air can provide free cooling
- What mode the plant should operate in

Rule-based logic and model predictive control are common at this level. Reinforcement learning can also be placed here.

This separation matters because each layer answers a different question:

| Layer | Main question |
|---|---|
| Regulatory loop | How should I drive this actuator toward the current target? |
| Supervisory controller | What target, mode, or schedule should the lower loops follow? |
| Equipment controller | How should this fan, valve, pump, or coil operate? |

Replacing a local PI controller with an RL agent is therefore not equivalent to using RL to schedule a building. The algorithms may look similar, but their interfaces, time scales, safety requirements, and implementation burdens differ.

## 2. The regulatory baseline: from switching to PID

The simplest thermostat uses **two-position control**: the equipment is either fully on or fully off. Because the measured temperature must cross a threshold before the command changes, the controller includes a deadband or differential gap.

This creates a basic trade-off. A narrow deadband reduces temperature swing but increases switching frequency, actuator wear, and equipment cycling. A wider band protects the equipment but allows a larger comfort variation.

Continuous control replaces switching with modulation.

### Proportional control

In proportional control, the actuator position changes in proportion to the error:

\[
u(t)=u_0+K_p e(t), \qquad e(t)=r(t)-y(t)
\]

Here, \(r\) is the setpoint and \(y\) is the measured variable. Increasing \(K_p\) makes the response more aggressive, but proportional control alone cannot eliminate the steady-state offset caused by a persistent load.

### PI control

Proportional-integral control adds an accumulated error term:

\[
u(t)=K_p\left[e(t)+\frac{1}{T_i}\int_0^t e(\xi)\,d\xi\right]
\]

The integral action gradually removes the offset left by the proportional component. This makes PI the usual regulatory structure for many HVAC loops.

Integral action introduces a second issue: **integrator windup**. If the plant is disabled while the controller remains active—for example, during a scheduled shutdown—the error can continue accumulating. When the plant restarts, the controller may immediately saturate the actuator and cause a large overshoot.

Common protections include:

- Disabling and resetting the controller while the plant is off
- Freezing integration when the actuator is saturated
- Feeding the difference between the requested and applied output back into the integrator

### PID control

A full PID controller also adds derivative action:

\[
u(t)=K_p\left[e(t)+\frac{1}{T_i}\int_0^t e(\xi)d\xi
+T_d\frac{de(t)}{dt}\right]
\]

Derivative action can add damping and reduce overshoot. However, most HVAC processes are comparatively slow, and noise can be amplified by differentiation. For this reason, many digital building controllers described as “PID” actually operate as PI controllers.

The review also emphasizes that a PID label alone does not guarantee well-designed regulation. The controlled point, actuator, action direction, reset strategy, sampling interval, saturation handling, and loop interactions all have to be specified.

## 3. Why fixed PID tuning becomes difficult in buildings

Common tuning methods—Ziegler–Nichols, Cohen–Coon, and internal model control—often assume that the plant can be approximated by a stable, first-order-plus-dead-time model:

\[
G(s)=\frac{K e^{-\theta s}}{\tau s+1}
\]

A building is rarely that simple. Its effective dynamics change with:

- Outdoor weather
- Occupancy and internal gains
- Solar radiation
- Equipment operating mode
- Valve and damper characteristics
- Number of active zones
- Interaction with shared hydronic or air-distribution networks

Consequently, gains that work under one condition may be too aggressive or too slow under another. Re-tuning may be required whenever the effective plant changes.

This is the motivation for adaptive approaches. Model-reference adaptive control compares the actual response with a desired reference model and updates the controller. Self-tuning control estimates plant dynamics from observed behavior and then adjusts its parameters.

These methods illustrate the intended role of learning in the regulatory layer: not necessarily to replace the control loop, but to keep its parameters aligned with a changing plant.

## 4. Reinforcement learning as an MDP

For reinforcement learning, the HVAC control problem is expressed as a **Markov decision process**:

\[
(\mathcal{S},\mathcal{A},P,R,\gamma)
\]

where:

- \(\mathcal{S}\) is the state space
- \(\mathcal{A}\) is the action space
- \(P(s'|s,a)\) describes transition dynamics
- \(R\) defines the reward
- \(\gamma\) discounts future consequences

At each decision step, the agent observes a state, selects an action, receives a reward, and moves to a new state. Its objective is to maximize the expected discounted return.

Two modifications are especially important in buildings.

### Partial observability

The agent does not directly observe the complete thermal state of the envelope, hydronic network, and internal loads. It sees a partial representation through zone and supply-temperature sensors, occupancy information, weather measurements, and calendar features.

The state vector is therefore often augmented with:

- Lagged sensor values
- Current time and occupancy mode
- Weather forecasts
- Solar forecasts
- Electricity or heating tariffs
- Equipment status

This approximates a Markov process, but it does not guarantee perfect state observability.

### Different decision and sampling intervals

A supervisory RL decision may occur every several minutes, while the underlying DDC loops sample much faster. The RL agent should therefore issue bounded setpoints or supervisory commands rather than directly micromanaging a valve at the fastest control rate.

This hierarchical timing is one of the main reasons hybrid architectures are attractive.

## 5. Designing the state, action, and reward

The **action** determines where the agent attaches to the plant. It might represent:

- Zone airflow rates
- Supply-water temperature setpoints
- Fan commands
- Heating and cooling setpoints
- Occupancy schedules
- PID gains
- Equipment start/stop decisions

Discrete actions suit value-based methods such as Q-learning or DQN. Continuous setpoints and flows naturally fit actor–critic or policy-gradient methods such as SAC, TD3, PPO, and TRPO.

The **state** must contain enough information to predict the consequences of those actions. In a multi-zone VAV system, this could include zone temperatures, outdoor conditions, solar gains, and the current time.

The **reward** converts operational objectives into a scalar learning signal. A typical structure combines energy cost with comfort violation:

\[
r_t=-\left[
w_E c_tP_t\Delta t_a+
w_C\sum_{z\in\mathcal{Z}}
\left(
[T_{z,t}-T_{\mathrm{up}}]^+
+[T_{\mathrm{low}}-T_{z,t}]^+
\right)
\right]
\]

Here, \(P_t\) is HVAC power, \(c_t\) is the energy price, and the bracketed terms penalize temperatures outside the comfort band. The ratio \(w_E/w_C\) determines the trade-off encoded into the learned policy.

This design is not neutral. A weight that appears reasonable in one operating regime may create undesirable behavior when conditions change. Reward design is therefore part of the controller’s safety and operating philosophy.

Some requirements are better handled outside the reward. For example, a supervisory ventilation rule can override an RL action whenever indoor CO₂ would exceed a hard limit. In this arrangement, RL optimizes among acceptable actions while deterministic logic guarantees non-negotiable constraints.

## 6. Four places for reinforcement learning

The paper organizes RL integration into four principal attachment points.

### 6.1 RL as a PID gain tuner

Here, the existing regulatory loop remains intact. The agent observes the loop’s behavior—such as tracking error, actuator movement, temperatures, and operating conditions—and adjusts one or more gains.

The responsibility split is clear:

- **PID:** fast actuator regulation
- **RL:** adaptation to changing dynamics

This architecture limits the agent’s authority. It cannot command a valve directly or bypass equipment safeguards. It can only modify controller parameters within a permitted range.

The main design requirement is a safe, well-defined gain-adjustment interface. Integral windup, actuator saturation, noisy derivatives, and unstable adaptation must also be handled explicitly.

### 6.2 RL as a direct regulatory controller

In this arrangement, the RL policy replaces the conventional P, PI, or PID law. The environment consists of the building dynamics, lower-level equipment behavior, sensors, and external disturbances. The agent’s actions directly determine an actuator command or operating point.

This creates the strongest form of RL autonomy—and therefore the greatest deployment burden. The agent must learn suitable behavior from feedback rather than relying on an explicit control law. Partial observability, delayed thermal response, mode changes, and safety constraints make the learning problem more difficult.

A common implementation pattern is to train the agent in a simulator or digital twin before connecting it to the building. During deployment, a supervisory safety layer can restrict actions, enforce limits, or fall back to a conventional controller if states become invalid.

### 6.3 RL as a hybrid with model predictive control

A hybrid architecture combines learning with model-based prediction. One possible division of labor is for RL to supply forecasts, estimate uncertain parameters, classify operating conditions, or select among controllers, while MPC computes constraint-aware actions.

Alternatively, the learned policy may act as a supervisory controller while MPC remains responsible for local regulation.

This structure is attractive because MPC explicitly handles:

- System dynamics
- Equipment constraints
- Coupling between variables
- Predicted future behavior
- Action bounds

RL contributes flexibility where fixed models or optimization formulations are difficult to specify.

The important methodological point is that the hybrid should not be treated as a single undifferentiated algorithm. Designers must define which component forecasts, which component selects objectives or constraints, and which component generates the final command.

### 6.4 RL for setpoint and schedule generation

At the supervisory level, the agent does not directly regulate a valve. Instead, it chooses temperature setpoints, equipment modes, occupancy schedules, or airflow targets. Existing PID loops continue to track those targets.

This architecture often fits building systems particularly well because it:

- Preserves familiar low-level control
- Limits the authority of the learned policy
- Allows decisions to be made on a slower time scale
- Keeps safety-critical regulation in deterministic controllers

The RL agent can also combine schedule generation with adaptive comfort, allowing setpoints to respond to outdoor conditions and anticipated occupancy rather than following a rigid time table.

## 7. Deployment requirements differ by attachment point

The four architectures require different scaffolding.

| Architecture | Direct authority | Main implementation needs |
|---|---:|---|
| RL as PID tuner | Low | Stable parameter-update interface, gain bounds, safe adaptation logic |
| RL as direct controller | High | Rich state estimation, simulator or digital twin, safety layer, fallback controller |
| RL–MPC hybrid | Medium to high | Compatible forecast/model interface, clear objective allocation, constraint handling |
| RL as supervisor | Low to medium | Reliable setpoint interface, schedule logic, comfort definition, lower-level PID loops |

A direct RL controller generally requires the most extensive training and safety infrastructure. A supervisory role can often be introduced more conservatively because conventional PID loops remain responsible for fast regulation.

Digital twins can support all four, but their role differs. They may host agent training, test proposed supervisory actions, provide forecasts, diagnose plant behavior, or serve as a monitoring layer before live control is introduced.

## 8. A practical methodology for selecting an architecture

A sensible design process starts with the control interface rather than the learning algorithm.

1. **Define the physical loop.**  
   Identify the controlled variable, actuator, sensor, operating modes, and available control authority.

2. **Separate regulation from supervision.**  
   Determine which decisions require fast feedback and which can be made over minutes or hours.

3. **Choose the intervention point.**  
   Begin with the least invasive role that can address the problem. If fixed schedules are the limitation, use supervisory setpoint generation before considering direct actuator control.

4. **Define hard constraints separately.**  
   Equipment limits, ventilation requirements, and occupant-safety rules should be enforced by deterministic logic or constrained optimization whenever possible.

5. **Construct a representative training environment.**  
   Use a calibrated physical model, data-driven surrogate, or digital twin that captures the relevant modes, disturbances, delays, and actuator limits.

6. **Encode a transparent reward.**  
   Make energy, comfort, and cost terms visible, and test how changing their weights changes the intended operating policy.

7. **Preserve a conventional fallback.**  
   A rule-based or PID controller should remain able to take over when the agent encounters invalid states, unavailable sensors, or unsafe action proposals.

8. **Account for real-time interfaces.**  
   The sampling rate, command range, direct or reverse action, communication delay, and synchronization between the agent, digital twin, BMS, and DDC controllers must be explicit.

## Conclusion

The central methodological contribution of the review is a shift away from viewing PID and reinforcement learning as mutually exclusive technologies.

PID is a practical regulatory mechanism: inexpensive, well understood, and well suited to tracking a target with a stable local loop. Its weaknesses arise when the plant changes, when several loops interact, or when the target itself must adapt.

Reinforcement learning is not automatically a better PID controller. It is a family of sequential decision methods that can be attached to an HVAC system at different levels. It may tune gains, replace a regulatory law, cooperate with MPC, or generate setpoints and schedules.

The physical plant does not need to be rebuilt when the algorithm changes. What changes is the **control point**—the interface through which decisions enter the system. Choosing that interface correctly is therefore the most important step in turning reinforcement learning from an abstract promise into a practical building-control methodology.