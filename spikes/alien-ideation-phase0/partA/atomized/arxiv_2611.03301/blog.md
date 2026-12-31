<think>
We need craft ~2 pages markdown methodology only no experiments/results. Need accurately explain. Avoid mentioning empirical. Could include limitations perhaps methodology. Need around 1200-1600 words maybe 2 pages. Clear. Equations okay. Need perhaps explain NAHT setup, decomposition, Shapley axioms translations, algorithm templates, procedure, caveats.

Need ensure distinction Dec-POMDP state-specific games, basis games, controlled/uncontrolled. Explain explicit Shapley not used. Efficiency reward shaping equation, symmetry network. Linearity TTD lambda and coalition-to-horizon assignment. Shapley/Banzhaf.

No experiments/results/empirical evaluations means exclude entire experiments and claims of performance. Maybe don't say "improves". Could note theoretical claim. No empirical.

Let's compose ~1500 words.
</think>
# From Shapley Axioms to Learning Algorithms in Open Multi-Agent Systems

Multi-agent reinforcement learning often assumes a familiar setting: every agent is under our control, the team has a fixed composition, and all policies are optimized together.

Real systems are rarely so tidy. A robot may work with teammates whose policies are unknown, while other team members may change across scenarios. The framework of **n-agent ad hoc teamwork (NAHT)** formalizes this setting: only a subset of agents is controlled, and those agents must cooperate with uncontrolled teammates whose behaviour may vary.

The central design question is:

> How should individual value functions be structured so that agents can cooperate in an open team?

This paper answers through cooperative game theory. Rather than directly calculating a Shapley value, it derives learning objectives from the Shapley axioms—**Efficiency, Linearity, and Symmetry**—and turns them into practical constraints for reinforcement learning algorithms.

## 1. The Open Multi-Agent Setting

The environment is modeled as a decentralized partially observable Markov decision process, or **Dec-POMDP**. Agents receive local observations and maintain their own action-observation histories. They share a team reward, but do not necessarily observe the complete state or one another’s internal information.

A team \(\mathcal M\) contains two groups:

- **Controlled agents** \(\mathcal C\): their policies are optimized.
- **Uncontrolled agents** \(\mathcal U\): their policies are fixed, unknown, or potentially different across episodes.

The learning objective is to maximize expected discounted team return over randomly sampled combinations of controlled and uncontrolled agents. This objective captures the desired outcome, but it does not explain how each controlled agent’s individual value should be constructed.

That distinction matters because conventional cooperative multi-agent reinforcement learning focuses only on cooperation among controlled agents. In an open system, an agent must also learn how its value depends on the presence and behaviour of teammates it cannot control.

## 2. Decomposing Team Value into Two Forms of Cooperation

The paper begins with a cooperative-game representation.

A cooperative game assigns a value \(v(C)\) to every coalition \(C\subseteq\mathcal M\). To make this representation easier to work with, any such game can be expressed as a linear combination of **basis games**:

\[
v=\sum_{\emptyset\neq C\subseteq\mathcal M} k_Cv_C^1.
\]

A basis game \(v_C^1\) is nonzero only for coalitions containing \(C\). This lets the framework separate a team value according to which coalitions contribute to it.

For NAHT, the team value at state \(s\) is decomposed as

\[
v_s(\mathcal M)
=
\sum_{C_I\subseteq\mathcal C} k_{C_I}v_{C_I,s}^1(\mathcal M)
+
\sum_{C_E\subseteq\mathcal M\setminus\mathcal C} k_{C_E}v_{C_E,s}^1(\mathcal M).
\]

The two terms represent:

1. **Internal cooperation:** contributions from coalitions consisting entirely of controlled agents.
2. **External teamwork:** contributions from coalitions containing at least one uncontrolled agent.

This is the paper’s structural definition of openness. It is not simply a different reward or a different set of teammates. Openness introduces additional coalition-level dependencies that closed multi-agent learning does not represent.

When every agent is controlled, the external-teamwork term disappears, and the framework reduces to ordinary cooperative multi-agent reinforcement learning.

## 3. From Coalition Games to Temporal Returns

The coalition representation is then connected to sequential decision-making.

For a state-specific game, the value of a coalition is interpreted as an expected return under the joint policy. A one-step return connects the value at the current state to the value at the next state:

\[
v_s(\mathcal M)
=
\mathbb E_\pi\left[
R_t+\gamma v_{s_{t+1}}(\mathcal M)
\right].
\]

More generally, an \(n\)-step return connects the current value to a future state:

\[
v_s(\mathcal M)
=
\mathbb E_\pi\left[
\sum_{\tau=0}^{n-1}\gamma^\tau R_{t+\tau}
+
\gamma^n v_{s_{t+n}}(\mathcal M)
\right].
\]

Using a suitable ordering of coalitions, each coalition’s basis-game value is assigned an \(n\)-step horizon. Coalitions ordered earlier receive shorter horizons; later coalitions receive longer horizons. The sampled return is therefore an estimator of a coalition’s value.

This correspondence provides the bridge from game theory to reinforcement learning:

- **Coalitions** determine what contributions the team value contains.
- **Return horizons** determine how those contributions are estimated over time.

## 4. Turning the Shapley Axioms into Learning Constraints

The paper does not use the explicit Shapley formula. Instead, it asks which properties individual value functions must satisfy.

A payoff-allocation operator \(\phi\) maps a team value to an individual value for every agent:

\[
\phi(v_s)=\bigl(V_1(s),V_2(s),\ldots,V_{|\mathcal M|}(s)\bigr).
\]

The three axioms translate into different parts of the learning algorithm.

### Efficiency: Individual Rewards Must Add Up

Efficiency requires the individual values to reconstruct the team value:

\[
\sum_{i\in\mathcal M}\phi_i(v_s)=v_s(\mathcal M).
\]

To apply this during learning, the immediate team reward must also be divided among agents:

\[
\sum_{i\in\mathcal M}\phi_i(R_t)=R_t.
\]

The paper treats this as an **additively factored reward**. An agent’s shaped reward is then determined by the team reward minus the other agents’ temporal-difference contributions:

\[
\phi_i(R_t)
=
R_t-
\sum_{j\neq i}
\left(
V_j(s_t)-\gamma V_j(s_{t+1})
\right).
\]

The value functions are also regularized so that their sum matches the team value:

\[
\sum_{i\in\mathcal M}V_i(s_t)=v_{s_t}(\mathcal M).
\]

This makes credit assignment explicit: an agent receives the part of the immediate reward that cannot be explained by the other agents’ value changes.

### Linearity: Preserve Every Coalition Contribution

Linearity is the key connection between the Shapley framework and temporal-difference learning. It requires

\[
\phi\left(\sum_j \alpha_jw_j\right)
=
\sum_j\alpha_j\phi(w_j).
\]

Because the NAHT team value is a weighted sum of basis games, applying linearity means that the individual value updates must also be a weighted sum of the corresponding return components.

This gives the truncated \(\lambda\)-return update:

\[
\delta_{t,i}
=
\sum_{n=1}^{m}
k'_{C_n}
\left(
\sum_{\tau=0}^{n-1}
\bigl[
\gamma^\tau\phi_i(R_{t+\tau})
+
\gamma^n V_i(s_{t+n})
\bigr]
-
V_i(s_t)
\right).
\]

Here:

- \(m\) is the number of coalition basis games considered.
- \(k'_{C_n}\) is the weight assigned to the \(n\)-step component.
- Each component is an estimate of one coalition-level contribution.
- The full update combines them linearly.

The weights are implemented using the geometric weighting convention of truncated \(\mathrm{TD}(\lambda)\). Thus, the game-theoretic linearity requirement becomes a multi-step value-learning objective rather than an abstract constraint.

Importantly, this gives a principled role to multi-step returns: they correspond to the contributions of increasingly large coalitions.

### Symmetry: Individual Values Should Respect Agent Identity

Symmetry means that agents playing equivalent roles should receive equivalent allocations. Operationally, the allocation operator should be **permutation-equivariant**:

\[
\phi_{\sigma(i)}\bigl(\sigma(v_s)\bigr)=\phi_i(v_s).
\]

In practical terms, relabelling agents should simply relabel their outputs:

\[
(V_1,V_2)\longrightarrow(V_2,V_1).
\]

At the network level, two conditions help enforce this:

1. Agent-specific outputs are ordered consistently with agent identities.
2. An agent’s individual value is invariant to irrelevant reorderings of the inputs it actually receives.

The second condition is naturally satisfied when a value function does not directly consume other agents’ identity-specific information. This makes symmetry primarily an architectural constraint on the policy and value networks.

## 5. Algorithmic Templates

The axioms lead to two reusable templates.

### Shapley Machine

A **Shapley Machine** enforces all three constraints:

1. Shape individual rewards so that their sum equals the team reward.
2. Use truncated \(\mathrm{TD}(\lambda)\) updates to enforce linearity.
3. Structure the networks to satisfy permutation symmetry.

Because linearity is stronger than additivity, satisfying the full set yields individual values that correspond to the Shapley value for the Dec-POMDP.

The template is not tied to a particular optimizer. It can wrap base algorithms whose network structure supports symmetry, such as IPPO or POAM, producing variants such as SM-IPPO and SM-POAM.

### Banzhaf Machine

A **Banzhaf Machine** enforces **Linearity** and **Symmetry**, but relaxes **Efficiency**. The resulting allocation is aligned with the Banzhaf index rather than the Shapley value.

One implementation assigns the full immediate reward directly to each agent instead of shaping it through the efficiency equation. The rest of the template remains the same: coalition-aligned multi-step updates and permutation-equivariant value structures.

The distinction is methodological rather than merely a choice between formulas. Each machine represents a different set of structural assumptions about what “good credit assignment” means in an open team.

## 6. The Resulting Workflow

Putting the framework into practice produces the following methodology:

1. **Represent team value as coalition games.**  
   Decompose it into controlled-only and mixed-agent contributions.

2. **Order the coalitions and assign return horizons.**  
   Match each basis game to an \(n\)-step return.

3. **Learn individual values with linear multi-step targets.**  
   Use truncated \(\mathrm{TD}(\lambda)\) to combine coalition-level return components.

4. **Optionally enforce reward conservation.**  
   Shape individual rewards and add a team-value consistency regularizer.

5. **Preserve symmetry in the architecture.**  
   Ensure that agent relabelling produces corresponding relabelling of individual values.

6. **Plug in a compatible base learner.**  
   The framework supplies value-learning structure while the base algorithm supplies policy optimization and representation learning.

## Why This Matters

The paper’s main contribution is methodological: it turns cooperative game theory into a design language for reinforcement learning.

The NAHT decomposition identifies the structural difference between closed cooperation and open teamwork. The three axioms then assign each concern to a concrete part of the learning system:

- **Efficiency** governs reward shaping and value consistency.
- **Linearity** governs temporal-difference learning and multi-step returns.
- **Symmetry** governs the structure of policy and value networks.

Rather than computing coalitional values explicitly, the framework learns individual values whose structure already reflects those requirements. This offers a principled way to design open multi-agent learners while leaving room to relax individual axioms when a different allocation concept is more appropriate.