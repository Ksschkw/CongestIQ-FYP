# Manuscript outline and source map

Target format follows the supervisor's reference papers (MECS Press, single
column, Abstract, Index Terms, numbered sections, numbered references).
The text reuses the corrected final report but restructures it for a journal
and corrects claims that the implementation does not support.

| Section | Content | Source in report | New material |
| --- | --- | --- | --- |
| Abstract | Problem, method, main result, rule baseline, mixed results, limitation | report abstract | new numbers from paper_eval |
| 1 Introduction | Broad: TCP congestion control. Narrow: RL is mostly single-agent; shared bottlenecks need fairness and coexistence. Gap and contributions. | Chapter 1 | contributions list with evidence pointers |
| 2 Related Work | Classical TCP and BBR, RL congestion control, MARL and CTDE, imitation warm starts, ns-3 tooling | Chapter 2 (expanded) | literature search results |
| 3 Problem Formulation | MDP, observation, discrete action space, cooperative reward, window charge | Section 3.3 | corrected loss observation description |
| 4 Testbed and Verification | ns-3 topology, ns3-gym bridge, decoders, runtime ownership check, constant-action control, reward landscape, silent Config::Set failure | Sections 3.1, 3.2, 4.1, 4.2.3 | concise rewrite of the failure as a general lesson |
| 5 Experimental Setup | Topology, baselines, metrics from FlowMonitor, seeds and jitter, scenarios | Section 4.2 | new scenarios and metric definitions |
| 6 Results | 6.1 main comparison, 6.2 rule baseline, 6.3 mixed coexistence, 6.4 sensitivity, 6.5 N flows, 6.6 loss observation check | Section 4.2 | all paper_eval results |
| 7 Threats to Validity | Simulation only, centralised joint action, imitated policy, fixed reward weights, deterministic policy, loss observation fixed after training | Section 5.4 | expanded honesty section |
| 8 Conclusion | Summary of measured results and limits | Chapter 5 | tightened |

## Claims to avoid

- "Decentralised execution": the policy reads the concatenated 8-value state and
  picks both actions.
- "RL learned from scratch": the policy was demonstration-initialised.
- Any implication that the learned policy outperforms CUBIC on throughput.
- Any reference to thesis artefacts (M1 to M6, Chapter numbers) in the paper.
- Citations to Wikipedia.
