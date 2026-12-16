# Paper experiments: gaps to close and how

Date: 16 December 2026

The thesis evaluation had one topology, two identical learned flows, three
deterministic seeds, no hand-coded controller baseline, a placeholder loss input
and a description of the architecture as centralised training with
decentralised execution that the implementation did not match. The paper runs
the following new experiments to close those gaps.

## Code changes (paper_eval.py and C++)

- `marl-multi-sim.cc`: command-line arguments for bottleneck rate, bottleneck
  delay, queue size, access link parameters, start-time jitter, FlowMonitor
  output path, and one optional legacy-TCP sender (`--legacyIndex`,
  `--legacyType`). Runtime check of the attached congestion control remains.
- `marl-multi-env.cc`: legacy sender actions are ignored; the loss observation
  is measured per step from bottleneck queue drops and sink receptions rather
  than a placeholder zero.
- `two-flow-baseline.cc`: generalised to N flows and the same topology options
  as the learned-policy simulator, with deterministic seed and jitter support.

## Experiments

| ID | Experiment | Gap addressed |
| --- | --- | --- |
| E1 | main 2-flow comparison: Reno, CUBIC, BBR, learned policy, BDP rule | controller vs hand-coded rule baseline |
| E2 | mixed coexistence: learned and rule flow against Reno, CUBIC, BBR | coexistence claim from the problem statement |
| E3 | sensitivity sweep: queue size, propagation delay, link rate | single-topology criticism |
| E4 | seed replication with start-time jitter | variance across runs |
| E5 | N-flow scaling (3, 4 flows) | only two flows in the thesis |
| E6 | loss observation validation on a small queue | placeholder loss input |
| E7 | reward landscape and control verification (existing artifacts) | environment validity |

## Honest framing notes

- The delivered policy was behaviour-cloned from a BDP-threshold reference
  controller (99.9 percent agreement) and refined with a short PPO run. The
  paper reports this and compares against the hand-coded rule.
- The policy observes both flows and picks a joint action. Execution is
  centralised. The manuscript must not claim decentralised execution.
- The loss observation fix does not change the delivered model's training,
  which used a zero loss input. The paper states this.
