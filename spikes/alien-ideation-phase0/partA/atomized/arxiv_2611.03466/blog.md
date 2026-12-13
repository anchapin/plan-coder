<think>We need produce blog ~2 pages methodology only no experiments/results. Need markdown. Need accurately synthesize. We should avoid mention empirical evaluations. Need perhaps equations accessible. Length around 1200-1600 words maybe 2 pages. Explain pipeline: state-space, PMCMC posterior, scenario generation, validation CP, CVaR synthesis, adaptive calibration, receding horizon. Focus how it works. Exclude experiment and results. Could include methodological guarantees, that's okay, no empirical results. Need intuitive technical blog audience. No citations necessarily. Mention arbitrary causal control laws. Need be accessible.

Let's draft with headings. Ensure "approximately 2 pages" perhaps 1400 words. No results. Method only. Avoid vertical farm entirely because experimental application excluded. Could explain input-output data. Need perhaps emphasize distinctions epistemic/aleatoric. Equations enough.

Need independently generated validation each attempt, training reused, union bound beta/nmax. Adaptive response model log-log and recovery. Receding horizon guarantee caveat.

Let's formulate equations cleanly. Note algorithm PMMH accepts based on unbiased likelihood estimate. PG alternative. Posterior samples independent assumption via thinning/chains. Scenario generation includes x current from posterior trajectory plus future noises.

Potential issue theorem CP delta equation unusual: P(Bin(K,delta) <= V)= beta? They define delta unique solution sum_{i=0}^V C(K,i) δ^i(1−δ)^{K-i}=β, that is standard upper bound δ. We can summarize without equation detail or include binomial count. Validation independent of controller critical.

CVaR signs: Z=h <=0 safe, violation Z>0. CVaR upper tail penalized. τ=α. Weight omega. λ mapping. Calibration target margin. Acceptance band. Return lowest empirical cost among certified? Text says admissible candidate smallest empirical cost, but calibration may terminate immediately when in band. Maybe say among candidates evaluated. The paper says every certified candidate admissible, smallest empirical cost. Fine.

The adaptive calibration risk monotonicity perhaps explain. Recovery ensures ω=1. At ω=1 CVaR only. Since local optimization no impact on certificate validity.

Need distinguish confidence beta from risk alpha and certification probability. Good.

Let's answer only blog.</think>

# Safe Bayesian Control from Input–Output Data: How the Framework Works

Learning a controller from data is appealing, but it is not enough to predict future behavior well. A controller must also recognize what it does not know and avoid making safety-critical decisions based on an unjustifiably narrow view of the possible future.

This paper presents a framework for controlling nonlinear, stochastic systems when:

- only noisy inputs and outputs are observed;
- the internal state is hidden;
- the dynamics contain unknown parameters;
- prior physical knowledge is available; and
- safety constraints must hold with high probability rather than absolute certainty.

The central idea is to combine a **Bayesian state-space model**, **particle Markov chain Monte Carlo (PMCMC)**, **scenario-based validation**, and **CVaR-based optimization** into a repeated synthesis-and-validation loop.

---

## 1. Start with a State-Space Model

The unknown system is represented by a discrete-time state-space model:

\[
x_{t+1}=f_\theta(x_t,u_t,v_t), \qquad
y_t=g_\theta(x_t,u_t)+w_t.
\]

Here:

- \(x_t\) is the unobserved internal state;
- \(u_t\) is the control input;
- \(y_t\) is the measured output;
- \(\theta\) contains unknown model parameters;
- \(v_t\) is process noise, which changes the actual state trajectory; and
- \(w_t\) is measurement noise, which corrupts only the observation.

Separating process and measurement noise is important. A purely input–output model treats all variability as a single disturbance, which can distort multi-step predictions. The state-space formulation also makes it possible to incorporate structural knowledge—conservation laws, kinematic relations, or a physiological model—directly through \(f_\theta\), \(g_\theta\), and priors over \(\theta\).

The available information consists of:

\[
D=(u_{0:t_0-1},y_{0:t_0-1}),
\]

together with a prior \(p(\theta)\) and an initial-state prior \(p(x_0\mid\theta)\).

The control objective is to choose a sequence of inputs that minimizes cost while satisfying state or output constraints with probability at least \(1-\alpha\):

\[
P\!\left[h(u_{0:H},x_{0:H},y_{0:H})\leq 0\right]\geq 1-\alpha.
\]

Thus, \(\alpha\) is the tolerated probability of constraint violation.

---

## 2. Infer Dynamics and Hidden States Jointly

After collecting data, the framework needs a posterior distribution over the unknown parameters and hidden state trajectory:

\[
p(\theta,x_{0:t_0-1}\mid D).
\]

This posterior is not used merely to produce a point estimate. Instead, it represents the remaining uncertainty about both:

- **epistemic uncertainty**—what the data have not yet revealed about the parameters; and
- **aleatoric uncertainty**—the inherent randomness of process and measurement noise.

For nonlinear state-space models, this joint posterior is generally analytically intractable. The paper therefore uses PMCMC, which embeds a particle filter inside an MCMC sampler.

### PMMH

In particle marginal Metropolis–Hastings, each iteration:

1. proposes new parameters \(\theta'\);
2. runs a particle filter for those parameters;
3. estimates the likelihood \(p(D\mid\theta')\) from the particles;
4. accepts or rejects the proposal using the Metropolis–Hastings ratio.

The particle filter represents the hidden-state distribution using weighted particles. Its likelihood estimate is unbiased, allowing the resulting MCMC kernel to target the exact joint posterior.

Proposal quality and particle count matter. A poorly matched proposal can produce low acceptance rates, while too few particles can make the likelihood estimate noisy. The method can therefore adapt the proposal covariance, proposal scale, and number of particles using previous iterations.

### Particle Gibbs

An alternative is Particle Gibbs. It alternates between:

- drawing a new state trajectory with a conditional particle filter; and
- sampling parameters from \(p(\theta\mid x,D)\).

This avoids the explicit accept–reject step and can mix more efficiently, although it requires a tractable parameter-sampling mechanism, often obtained through a conjugate prior. Ancestor sampling can reduce path degeneracy when long data records are used.

For control, the retained posterior samples must be effectively independent. This can be achieved by thinning a single chain or, preferably for later online updates, by maintaining separate chains that can each be continued with new data.

---

## 3. Convert Posterior Samples into Scenarios

PMCMC samples provide plausible realizations of the unknown parameters and historical hidden states. The framework extends each sample into a complete predictive scenario:

\[
\xi^{(k)}
=
\left(
\theta^{(k)},
x_{t_0}^{(k)},
v_{t_0:t_0+H}^{(k)},
w_{t_0:t_0+H}^{(k)}
\right).
\]

For each scenario, it:

1. samples future process and measurement noise;
2. propagates the sampled hidden state from the last observed time to the current planning time;
3. retains the parameter realization and noise sequences for later simulation.

A scenario completely determines the future behavior of the closed-loop system once a control law is specified. This is the bridge between Bayesian inference and control design: the controller is optimized and evaluated against a finite but probabilistically grounded collection of possible futures.

Importantly, training scenarios and validation scenarios are kept separate. The controller must not be designed and then judged using the same random realizations, because doing so would make the safety assessment overly optimistic.

---

## 4. Validate a Control Law with a Statistical Certificate

Consider any causal control law, such as a fixed input sequence or an output-feedback policy:

\[
u_t=\pi(y_{0:t-1},u_{0:t-1},t).
\]

For each independently generated validation scenario, the framework simulates the closed-loop system over the planning horizon and evaluates the constraint function

\[
Z^{(k)}
=
h\!\left(
u_{t_0:t_0+H}^{(k)},
x_{t_0:t_0+H}^{(k)},
y_{t_0:t_0+H}^{(k)}
\right).
\]

A violation occurs whenever \(Z^{(k)}>0\). If \(V\) of the \(K_{\mathrm{val}}\) validation scenarios violate the constraints, the violation count follows a binomial model under the posterior predictive distribution.

The framework converts this count into an upper confidence bound \(\delta\) using a Clopper–Pearson construction. With confidence \(1-\beta\), the result is

\[
P(Z>0\mid D,\pi)\leq\delta.
\]

The safety certificate is therefore the pair \((\pi,\delta)\): the control policy and a statistically justified bound on its posterior-predictive violation probability.

Several details are essential:

- The posterior samples must effectively represent the joint parameter-state uncertainty.
- Validation scenarios must be independent of the controller being tested.
- Each validation set must be generated independently of previous validation attempts.
- If multiple candidates are tested, the confidence budget must account for multiple testing.

The certificate does **not** require the synthesized controller to be globally optimal. It remains valid even if the optimization returns only a local solution or uses an imperfect approximation of the true posterior objective.

---

## 5. Synthesize a Controller with a CVaR Penalty

Validation can assess a controller, but it does not construct one. The synthesis stage therefore solves a scenario-based optimization problem over the training scenarios.

A hard requirement that every training scenario satisfy the constraint would be unnecessarily conservative. Explicitly selecting which scenarios may fail is also combinatorially expensive. Instead, the method uses a risk-sensitive objective.

The expected cost is combined with the conditional value-at-risk of the constraint value:

\[
\min_u
\quad
(1-\omega)E[J]
+
\omega\,\mathrm{CVaR}_\tau(Z),
\qquad 0\leq\omega\leq1.
\]

Here:

- \(E[J]\) represents nominal performance;
- \(\mathrm{CVaR}_\tau(Z)\) measures the upper tail of the constraint value;
- \(\omega\) controls the trade-off between performance and robustness.

Because \(Z>0\) indicates a violation, penalizing its upper tail discourages both severe violations and an excessive frequency of violations. The default tail level is \(\tau=\alpha\), aligning the penalized tail with the desired risk level.

The expectations are replaced by sample averages over the training scenarios. The resulting optimization includes the dynamics simulation, cost, and constraint value for every scenario. Only actuator and input restrictions remain as hard constraints, so the CVaR penalty can continuously adjust conservativeness without changing the feasible set.

This objective is generally non-convex. Nevertheless, numerical optimization can produce a useful candidate, and the later statistical certificate remains valid regardless of whether that candidate is globally optimal.

---

## 6. Calibrate the Risk Weight Automatically

Choosing the risk weight \(\omega\) is part of the design problem. Too small a value may produce an inexpensive controller with too many constraint violations; too large a value may sacrifice more performance than necessary.

The method therefore alternates between synthesis and validation.

1. Solve the scenario optimization using a current value of \(\omega\).
2. Evaluate the resulting controller on a fresh, independent validation set.
3. Compute the confidence bound \(\delta\) on its violation probability.
4. If \(\delta\leq\alpha\), the candidate is certified.
5. If certification has not occurred, update \(\omega\) and repeat.

A fresh validation set is used for every attempt, while the training scenarios are reused. To preserve the overall confidence level across all attempts, the paper allocates

\[
\beta_{\mathrm{att}}=\frac{\beta}{n_{\max}},
\]

where \(n_{\max}\) is the maximum number of attempts. A union bound then provides confidence \(1-\beta\) for the selected candidate.

### Adaptive weight updates

For \(\omega<1\), the objective can be rewritten as

\[
E[J]+\lambda\,\mathrm{CVaR}_\tau(Z),
\qquad
\lambda=\frac{\omega}{1-\omega}.
\]

The calibration process estimates how the violation rate responds to \(\lambda\). Around the transition region, it uses a local power-law approximation:

\[
\log \nu \approx a+s\log\lambda,
\qquad s<0.
\]

The slope \(s\) is estimated from previous attempts using exponentially weighted least squares. It determines how far the next risk weight should move:

- if the observed violation rate is too high, increase the risk penalty;
- if it is already below the target, decrease it;
- cap the step to avoid overreacting to noisy validation results.

The target violation rate is placed slightly below the certification boundary, leaving a margin for sampling variability.

### Recovery phase

If the adaptive model is inaccurate, the search could exhaust its attempt budget before reaching a conservative enough controller. A recovery phase prevents this by advancing \(\omega\) toward \(1\) in equal steps. At \(\omega=1\), only the CVaR term remains, so the optimization focuses entirely on minimizing tail risk.

The search can stop once a certified candidate’s bound lies in a narrow acceptance band,

\[
\alpha-\alpha_{\mathrm{tol}}\leq\delta\leq\alpha.
\]

Among admissible candidates, the method returns the one with the lowest empirical cost. If no candidate passes certification, it returns the candidate with the smallest violation bound and explicitly marks the result as uncertified.

---

## 7. Replan as New Measurements Arrive

The complete open-loop sequence is not the final control policy. The framework embeds synthesis and validation in a receding-horizon loop.

At each cycle:

1. collect the latest input–output data;
2. update the posterior over parameters and hidden states;
3. synthesize and validate a new input sequence;
4. apply only its first few inputs;
5. repeat after the next measurement arrives.

This allows later actions to exploit information that was unavailable when the original plan was made. For example, an observation indicating unexpectedly rapid growth may justify a less conservative future input sequence.

The implementation uses warm starts to reduce computation. Posterior chains continue from their previous states with the updated dataset. The previous control sequence is shifted forward and used to initialize the next scenario optimization. Within a cycle, previous optimization solutions similarly initialize later risk-weight attempts.

These shortcuts affect efficiency, not validity. Each cycle receives its own statistical certificate. The certificate applies to the planned trajectory for that cycle; it is not automatically a joint guarantee over the entire closed-loop execution. If such a multi-cycle guarantee is required, \(\alpha\) and \(\beta\) can be allocated across planning steps.

---

## The Complete Workflow

The framework can be summarized as a six-stage pipeline:

1. **Build a Bayesian state-space model** from prior knowledge and input–output data.
2. **Infer parameters and hidden states jointly** using PMCMC.
3. **Generate predictive scenarios** from posterior samples and sampled disturbances.
4. **Validate candidate controllers** on independent scenarios to obtain a finite-sample safety bound.
5. **Synthesize risk-sensitive controllers** using a CVaR-penalized scenario optimization, adapting the risk weight until certification succeeds.
6. **Replan in a receding-horizon loop**, updating the posterior and repeating the process with each new measurement.

The key methodological idea is that Bayesian inference, safety validation, and control synthesis are not separate modules. The posterior supplies the uncertainty representation, the scenarios turn that representation into simulated futures, the CVaR objective shapes the controller toward safer outcomes, and independent validation converts those simulations into a probabilistic safety certificate.