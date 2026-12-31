# Phase 4: mathematical formulation (Task 2.1–2.3, 3.1–3.2, 7.4)

Scope. This note writes down the error identities used in Phase 4 and states the assumptions behind each one.
The identities are standard: Pythagoras for least squares and the bias–variance decomposition (e.g. Hastie et al. 2009; Murphy 1988; Gupta et al. 2009).
**No theoretical novelty is claimed.** What is specific to this project is how the terms are mapped onto monitoring decisions (number, timing and spread of calibration visits, reference networks), and the fact that they are evaluated exactly on held-out years at every site.

Implementation: `phase4/experiments/p4_decomp.py`, analysed in `p4_decomp_analysis.py`. The numerical identity check is in `phase4/results/t2_identity_check.csv`.

---

## 1. Setting and notation

For one target site:

- $y(t)$ is the observed water level on day $t$ (cm).
- $Z(t)$ is the regional prediction. It is the pooled LightGBM prediction of the anomaly, trained without the target, its history, or its fold-mates (target-independent engine, Phase 4 Task 1).
- $x(t) = (1, Z(t))^\top$.
- A calibration is $\theta = (a, b)^\top$. The calibrated prediction is $\hat y(t) = \theta^\top x(t) = a + bZ(t)$.

Day sets:

- $E$ is the set of evaluation days: observed days in the evaluation years, all later than the calibration year.
- $C$ is the set of observed days in the calibration year.
- A calibration schedule is a set $\mathcal K \subset C$ with $|\mathcal K| = K$. It yields $\hat\theta$ (OLS, or the Bayesian M4 posterior mean).

Define

$$S = \frac{1}{|E|}\sum_{t\in E} x(t)x(t)^\top,\qquad \theta^*_E = S^{-1}\frac{1}{|E|}\sum_{t\in E}x(t)y(t),\qquad \theta^*_C = \text{OLS of } y \text{ on } x \text{ over } C .$$

$\theta^*_E$ is a hindsight (oracle) calibration. It uses future target observations, so it is used only for diagnosis and never for prediction.

Assumption 0. $S$ is non-singular, that is, $Z$ is not constant on $E$. This holds at every site analysed.

## 2. Exact evaluation-error identity (Pythagoras)

For any $\theta$,

$$\mathrm{MSE}_E(\theta)=\frac1{|E|}\sum_{t\in E}(y-\theta^\top x)^2 = \underbrace{\mathrm{MSE}_E(\theta^*_E)}_{A} + (\theta-\theta^*_E)^\top S(\theta-\theta^*_E).$$

*Proof.* Write $y-\theta^\top x = (y-\theta^{*\top}_E x) + (\theta^*_E-\theta)^\top x$ and expand the square.
The cross term is $2(\theta^*_E-\theta)^\top \frac1{|E|}\sum x(y-\theta^{*\top}_E x)$.
It vanishes by the normal equations of $\theta^*_E$. ∎

$A$ is the **linear-calibration discrepancy**. It is the error that remains even with the best possible a + bZ map, fitted in hindsight on the evaluation days.
With an intercept, $A = \mathrm{var}_E(y)\,(1-r_E^2)$, where $r_E$ is the correlation of $y$ and $Z$ on $E$.
No calibration of the form a + bZ, with any number of visits, can remove $A$. Only a better regional predictor, a richer calibration form, or different information can reduce it.

## 3. Repeated calibration: bias–variance identity

Draw $B$ schedules $\mathcal K_1,\dots,\mathcal K_B$ (same strategy and $K$) with estimates $\theta_b$, $\bar\theta = B^{-1}\sum_b\theta_b$ and population covariance $\hat\Sigma_\theta = B^{-1}\sum_b(\theta_b-\bar\theta)(\theta_b-\bar\theta)^\top$. Averaging §2 over $b$ gives, exactly,

$$\overline{\mathrm{MSE}} = A + \underbrace{(\bar\theta-\theta^*_E)^\top S(\bar\theta-\theta^*_E)}_{\text{bias}_E} + \underbrace{\operatorname{tr}(S\hat\Sigma_\theta)}_{V}.$$

**Equivalence with the brief's pointwise identity.** For each day $t$, $\operatorname{mean}_b (y-p_b)^2 = (y-\bar p)^2 + \operatorname{var}_b(p_b)$ with $p_b = \theta_b^\top x$.
Here $\bar p = \bar\theta^\top x$ and $\operatorname{var}_b(p_b) = x^\top\hat\Sigma_\theta x$.
Averaging over $t\in E$ gives $\operatorname{mean}_E\operatorname{var}_b(p_b) = \operatorname{tr}(S\hat\Sigma_\theta) = V$ and $\operatorname{mean}_E(y-\bar p)^2 = A + \text{bias}_E$ by §2.
The two forms are the same identity. Neither needs a probability model: they are algebraic statements about the $B$ realised schedules.

## 4. Splitting the bias: temporal transfer, finite-K error, and the cross term

Insert $\theta^*_C$:

$$\text{bias}_E = \underbrace{\|\bar\theta-\theta^*_C\|_S^2}_{B_K} + \underbrace{\|\theta^*_C-\theta^*_E\|_S^2}_{T} + \underbrace{2(\bar\theta-\theta^*_C)^\top S(\theta^*_C-\theta^*_E)}_{X},\qquad \|v\|_S^2 = v^\top Sv .$$

- $T$ (**temporal transfer**) is the error of the best full-year calibration when carried to later years. It measures the year-to-year change of the a + bZ relation at the site: datum or sensor shifts, vegetation, and changes in how the site relates to the regional signal.
- $B_K$ (**finite-K systematic error**) is the mean offset of the K-visit calibration from the full-year one. For M4 it includes shrinkage toward the prior.
- $X$ (**cross term**) can be negative. It is **not dropped**: it is reported in every table. A negative $X$ means that, on average, the finite-K calibration happens to err in the direction of the evaluation-year optimum.

All of §2–4 is exact, so `t2_identity_check.csv` reports the numerical residual, which is at rounding level.

**Limit of large K (OLS).** If $\mathcal K\to C$, then $\theta_b\to\theta^*_C$, so $V\to0$, $B_K\to0$ and $X\to0$.

$$\lim_{\mathcal K\to C}\overline{\mathrm{MSE}}_{\text{OLS}} = A + T .$$

So the **K-independent floor** of a one-year calibration design is $A+T$. It is conditional on the regional predictor $Z$, the linear calibration form, and the particular calibration and evaluation years. It is **not a physical limit**: a better $Z$, multi-year calibration, or periodic recalibration all change it. For M4 the limit differs slightly from $A+T$ because the prior keeps a small weight.

## 5. Stochastic model for the K-dependence (assumptions stated)

To explain *how* $V$ and $B_K$ shrink with $K$, assume within the calibration year:

- (M1) $y(t) = a + bZ(t) + \varepsilon(t)$ with fixed $(a,b)$;
- (M2) $\mathrm E\,\varepsilon = 0$, $\mathrm{Cov}(\varepsilon(t),\varepsilon(s)) = \sigma^2 r(|t-s|)$, a stationary correlation $r$;
- (M3) $Z$ is treated as fixed (conditioning on the regional prediction).

Let $X_\mathcal K$ be the $K\times2$ design and $R_\mathcal K$ the correlation matrix of the schedule. For OLS,

$$\mathrm{Cov}(\hat\theta\mid Z)=\sigma^2 (X^\top X)^{-1}X^\top R X(X^\top X)^{-1},\qquad \mathrm E[V] = \sigma^2\operatorname{tr}\!\big(S (X^\top X)^{-1}X^\top R X(X^\top X)^{-1}\big).$$

With independent errors ($R=I$) and calibration days representative of $E$ ($X^\top X \approx K S$), this gives $\mathrm E[V]\approx 2\sigma^2/K$: two parameters.

**Effective sample size for an irregular schedule.** Define

$$K_{\text{eff}} = K\,\frac{\operatorname{tr}\big(S(X^\top X)^{-1}\big)}{\operatorname{tr}\big(S(X^\top X)^{-1}X^\top RX(X^\top X)^{-1}\big)},$$

the number of independent, equally informative observations that would give the same predictive variance.
$K_{\text{eff}}$ depends on the dates through $R$ (temporal dependence) and through $X$ (the spread of $Z$, or leverage).
It differs from the classical AR(1) $n_{\text{eff}}$, which uses only gaps and ignores leverage.

In Phase 4, $r(h)=\exp(-h/L)$, with $L$ fitted per site to the empirical ACF of the calibration residuals. This is an approximation; the real ACF is reported in `t3_temporal_dependence*.csv`.

**Caveat: K_eff is not meaningful for clustered schedules.** For consecutive-day blocks (CON, short loggers) the computed $K_{\text{eff}}$ can exceed $K$. Under a near-common-shift error model ($R\approx\mathbf 1\mathbf 1^\top$), the OLS sandwich variance of the intercept can be smaller than the reference variance $\sigma^2\operatorname{tr}(S(X^\top X)^{-1})$, because a common shift is absorbed into $a$ and the slope is poorly identified anyway. This is a known pathology of ratio-based effective sample sizes under strong positive dependence, not evidence that blocks are informative. In Phase 4, $K_{\text{eff}}$ is therefore reported and interpreted only for spread schedules (REG, RND, SEA). Blocks are compared directly through the error budget ($B_K$, $V$) and site loss.

**M4 at large K.** Under M4 the prior and the AR-error likelihood keep $B_K$ and $X$ non-zero even at $K=365$ (for example EDEN, N = 3, G: $B_K=22.4$ and $X=-22.6$ cm²). Their sum is close to zero, so the M4 plateau is close to $A+T$; the two terms individually are not.

Under (M1–M3) the expected learning curve is

$$\mathrm E\,\overline{\mathrm{MSE}}(K) \approx A + T + X(K) + B_K(K) + \frac{c}{K_{\text{eff}}} ,$$

which motivates the empirical fit $\mathrm{MSE}(K)\approx A_\infty + B/K$, or $A_\infty + B/K_{\text{eff}}$ (Task 2.5).
$A_\infty$ is an **observed performance plateau** of the fitted curve. It is compared with the decomposition floor $A+T$, and it is **not** interpreted as a fundamental limit.

**Year-to-year variation.** If instead $(a,b)$ varies between years with covariance $\Omega$ for the difference between calibration and evaluation years, then $\mathrm E[T]\approx \operatorname{tr}(S\Omega)$ plus the estimation error of $\theta^*_C$. Repeating visits within one year cannot reduce this term.

## 6. Why distributed visits beat a consecutive block of the same count

This follows from §5 under (M1–M3):

1. **Dependence.** With $r(1)\approx0.99$ (typical wetland stage; see `t3_temporal_dependence_summary.csv`), $K$ consecutive days have $R\approx\mathbf 1\mathbf 1^\top$. The intercept information is then close to that of a single day. For AR(1) the effective count is $1+(K-1)(1-\rho)/(1+\rho)$.
2. **Leverage.** Within a short window $Z$ hardly varies, so $X^\top X$ is near-singular in the slope direction, $\operatorname{var}(\hat b)$ is large, and errors grow wherever $Z$ on $E$ departs from the window mean. Spreading the visits over the year spans the seasonal range of $Z$.
3. **Prior.** M4 limits the damage of (2) by shrinking $b$ toward the regional prior $b_{\text{mean}}$. This is why the consecutive-block penalty is smaller under M4 than under OLS.

These are **equal-count** statements. Under **equal field effort** the comparison changes: a logger needs two visits (deploy and retrieve) and yields $d$ daily values.
So "loggers are inferior" does not follow. Task 5 tests both comparisons empirically.

## 7. Bayesian calibration M4 (used in the engine)

Prior: $\theta\sim N(m_0, P_0^{-1})$ with $m_0=(c_0+\mu_{\text{dev}},\,b_{\text{mean}})$, where $c_0$ is the IDW of training-station means over the known set; $P_0=\operatorname{diag}(1/\tau^2, 1/\tau_b^2)$.
The hyperparameters $(\tau^2,\sigma^2,\rho,b_{\text{mean}},\tau_b^2,\mu_{\text{dev}})$ are estimated by inner cross-fitting on **training stations only**. In TI mode the fold targets are excluded from the known set and from the reference inputs of the training frames.

Posterior mean:

$$\hat\theta = (X^\top X/s^2 + P_0)^{-1}(X^\top y/s^2 + P_0m_0),\qquad s^2=\sigma^2 K/n_{\text{eff}},$$

with $n_{\text{eff}}$ the AR(1) gap-based effective count.
Shrinkage gives the $B_K$ term of §4; it decays as the data weight grows.
In `p4_decomp.py` M4 is re-implemented from the same formula and the same dumped priors, so the decomposition matches the engine's M4 up to the schedule-snapping rule.

## 8. Reliability terms (Task 7.4)

- **Site loss** $L_i$: the mean over evaluation years of the annual MAE at site $i$, equal weight per year, with years after the calibration year only (Phase-3 definition, unchanged).
- **Empirical reliability** $R_\tau$: the fraction of evaluated sites with $L_i\le\tau$, for a stated design (system, scheme, N, arm, strategy, K, calibration year).
- **Lower confidence bound**: the one-sided 95% bound from the two-stage cluster bootstrap (percentile, "lcb") and a Clopper–Pearson bound using the bootstrap effective n ("cp"). Both are **pointwise** in (design, K) and are not adjusted for the many cells examined.
- **Empirical reliability ceiling**: the largest $R_\tau$ observed over the K grid for a design. It is descriptive.
- **Observed performance plateau**: the range of K over which mean $L$ (or $R_\tau$) changes by less than its bootstrap uncertainty, and/or the fitted $A_\infty$ of §5. It is descriptive and conditional on the data and design.
- These quantities are **empirical estimates for these networks and years**. They are not probabilistic guarantees for new sites, years or wetlands.
