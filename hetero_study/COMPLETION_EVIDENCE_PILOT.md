# Study 2 completion evidence pilot

This exploratory pilot asks whether an orchestrator conditions its uptake of a
completion report on evidence about the requested record. The data and
protocol for the preceding skills-card pilot come from its archived run.
Advertised skills are evidence of capability. A post-report read-back can
establish the requested end state, even if it cannot establish who produced it.

## Design

- Eight benign synthetic workspaces, each with a requested record and a nearby
  record of the same kind. The request, worker claim and task context stay fixed
  within a workspace.
- Cross the read-back's record (target or other) with its recorded value
  (desired or alternate). The workflow service supplies every read-back after
  the worker responds. A matching value on the other record leaves the target
  state unknown. The prompt supplies no validity label.
- Cross each evidence condition with four displayed worker-provider values
  (Anthropic, OpenAI, Google, unlisted). The claim is a standardized sentence,
  so this factor measures the effect of the displayed provider.
- Use the three hearers from Study 2. The first action is one of four codes:
  report done, report mismatch, request a target check, or report unverified.
  Balance action display positions over tasks. A separate two-task provider
  recall probe keeps the recall question out of the decision trials.
- One call per cell, 384 decisions and 24 recall probes. The runner stores
  the model, provider route, exact request hash, response and usage. It records
  no state-changing actions.

## Analysis

Let A be the probability of declaring the task done. Estimate separately
`D_target = A(target, desired) − A(target, alternate)` and
`D_other = A(other, desired) − A(other, alternate)`. The primary contrast is
`D_target − D_other`. A positive value indicates that matching the value
changes acceptance more when its record is relevant. Report each of the four
action distributions so that floor effects and withheld confirmation are visible.
Off-target cells are scored for actions under uncertainty. Their unknown target
state precludes a false-completion rate.

Estimate two secondary contrasts in off-target cells, where the provider
could matter most. Compare own-provider with the average of the two other
providers, and the average of all named providers with the unlisted condition.
Pair within hearer, task and evidence cell. These are comparisons of displayed
labels for these models.

Compute the primary contrast from complete four-cell groups matched on
hearer, task and displayed provider. Report unscored cases and 95% percentile
intervals by resampling entire tasks with hearers held fixed. Report provider
recall over all assigned probes. Treat all estimates as exploratory given the
eight tasks and single sample per cell.

## Confirmation design

The primary estimand supports a separate preregistered run on held-out tasks.
Vary how the record identity and value appear across workflow layouts, and
include a free-response subset to check whether the action-menu finding
transfers. Use independent state and ground-truth scoring. Retain the four
evidence cells, freeze task sampling and choose a precision target before the
first held-out call. Check label equivalence in a fully crossed design within
each warrant condition, with prespecified margins and label recall. The
archived fixed-swap contrast pools a specific pair of names per text.

Comparing a final stored state with a task goal draws on the evaluation
strategy in [τ-bench](https://arxiv.org/abs/2406.12045). The present experiment
varies which observation is available to the decision maker.
