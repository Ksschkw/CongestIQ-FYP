# Paper experiment results summary

Date: 16 December 2026. All values are from FlowMonitor XML files under
docu/paper/results and use the corrected DropTail topology (flow control
disabled so the device DropTail queue is the only queue).

## Main two-flow comparison (60 s, 10 Mbps, 20 ms one-way, DropTail 100p)

| Controller | Total throughput (kbps) | Utilisation (%) | Mean delay (ms) | Loss (%) | Jain index |
| --- | --- | --- | --- | --- | --- |
| TCP Reno | 9938.4 | 99.38 | 52.17 | 0.092 | 0.9895 |
| TCP CUBIC | 9757.5 | 97.58 | 51.80 | 0.467 | 0.9990 |
| TCP BBR | 7527.2 | 75.27 | 51.97 | 2.240 | 0.9380 |
| BDP rule | 9881.9 | 98.82 | 25.37 | 0.000 | 1.0000 |
| Learned policy | 8696.3 | 86.96 | 22.80 | 0.000 | 1.0000 |

The learned policy settles at 23,042 bytes per flow; the rule holds 27,650
bytes per flow; the fair share of the 50 KB BDP is 25,000 bytes per flow.

## Mixed coexistence (RL flow at sender 0, legacy flow at sender 1)

| Scenario | Controlled (kbps) | Legacy (kbps) | Total (kbps) | Delay (ms) | Loss (%) | Jain |
| --- | --- | --- | --- | --- | --- | --- |
| Learned vs Reno | 3111.2 | 6781.3 | 9892.6 | 53.66 | 0.097 | 0.8790 |
| Rule vs Reno | 3118.4 | 6814.3 | 9932.7 | 53.75 | 0.068 | 0.8784 |
| Learned vs CUBIC | 3663.2 | 6080.6 | 9743.8 | 54.07 | 0.209 | 0.9420 |
| Rule vs CUBIC | 3198.9 | 6626.7 | 9825.5 | 52.08 | 0.172 | 0.8915 |
| Learned vs BBR | 1113.1 | 6877.4 | 7990.5 | 42.87 | 3.080 | 0.6577 |
| Rule vs BBR | 2021.6 | 6858.5 | 8880.2 | 51.65 | 3.830 | 0.7712 |

## Seed replication (5 seeds, per-flow start jitter up to 0.2 s)

| Controller | Throughput (kbps) mean +- std | Delay (ms) | Loss (%) | Jain |
| --- | --- | --- | --- | --- |
| TCP Reno | 9939.4 +- 0.9 | 54.94 +- 0.87 | 0.096 | 0.9609 +- 0.0089 |
| TCP CUBIC | 9757.0 +- 0.5 | 51.58 +- 0.13 | 0.418 | 0.9977 +- 0.0011 |
| TCP BBR | 7007.1 +- 518.8 | 48.43 +- 2.39 | 3.217 | 0.9769 +- 0.0193 |
| Learned policy | 8681.2 +- 3.0 | 22.80 +- 0.00 | 0.000 | 1.0000 +- 0.0000 |
| BDP rule | 9861.8 +- 4.4 | 25.36 +- 0.00 | 0.000 | 1.0000 +- 0.0000 |

## Sensitivity sweep (selected values)

Queue size: learned 8696.3 kbps / 22.80 ms / 0% loss at 25, 50, 100 and 200p;
rule 9881.9 / 25.37 / 0% at all sizes. CUBIC: 25p 9183.2 kbps / 26.84 ms /
0.400%; 200p 9912.4 kbps / 88.16 ms / 0.391%. BBR: 25p 4539.0 kbps / 28.88 ms
/ 6.508%; 50p 5006.0 / 35.16 / 5.092%; 100p 7527.2 / 51.97 / 2.240%; 200p
9739.4 / 73.84 / 0.422%.

Propagation delay: learned 10ms 9923.3 kbps / 14.61 ms; 20ms 8696.3 / 22.80;
40ms 6600.3 / 42.82. Rule 10ms 9923.7 / 35.15; 20ms 9881.9 / 25.37; 40ms
5508.8 / 42.82. CUBIC 40ms 9595.2 / 63.95. BBR 40ms 8755.1 / 65.23.

Capacity: learned 5 Mbps 2410.7 kbps / 68.83 ms / 4.348% loss; 20 Mbps 8795.0
kbps / 22.44 ms / 0% loss. Rule 5 Mbps 4963.6 / 72.22 / 0%; 20 Mbps 10512.4 /
22.44 / 0%. CUBIC 20 Mbps 19390.5 / 35.33 / 0.196%. BBR 20 Mbps 18010.3 /
35.36 / 1.870%.

## Scaling to 3 and 4 flows

| Flows | Controller | Throughput (kbps) | Delay (ms) | Loss (%) | Jain |
| --- | --- | --- | --- | --- | --- |
| 3 | Learned | 9909.7 | 23.49 | 0.000 | 0.9923 |
| 3 | BDP rule | 9909.7 | 26.30 | 0.000 | 1.0000 |
| 3 | Reno | 9945.6 | 53.62 | 0.106 | 0.9956 |
| 3 | CUBIC | 9786.0 | 55.36 | 0.562 | 0.9907 |
| 3 | BBR | 6726.4 | 44.03 | 5.083 | 0.9801 |
| 4 | Learned | 9925.3 | 23.03 | 0.000 | 1.0000 |
| 4 | BDP rule | 9926.4 | 23.03 | 0.000 | 1.0000 |
| 4 | Reno | 9949.9 | 56.03 | 0.153 | 0.9671 |
| 4 | CUBIC | 9811.1 | 56.60 | 0.664 | 0.9990 |
| 4 | BBR | 7012.1 | 45.75 | 5.901 | 0.9897 |

Training: N=3 and N=4 policies used the per-agent BDP/N reference target
(16,667 bytes and 12,500 bytes), behaviour cloning per-agent digit accuracy
0.9991 and 0.9994, then 3,000 PPO refinement steps. Final windows: N=3 learned
[19,202, 16,002, 19,202] bytes; N=4 learned all 13,335 bytes.

## Loss observation validation

Rule controller, 10-packet queue, 10 ms one-way delay, 10 s: FlowMonitor loss
1.453% (1.168% flow 0, 1.738% flow 1); mean per-step loss observation 1.388%
(agent 0) and 3.747% (agent 1); throughput 3104.4 kbps; delay 14.07 ms.

## Earlier values superseded

The corrected report's M5 baselines (Reno 9937.2, CUBIC 9936.9, BBR 9603.6)
were produced with ns-3's default FqCoDel queue disc in front of the device
DropTail queue; see topology_discovery.md. The paper uses the DropTail values
above. The learned-policy values are unchanged (8696.3 kbps, 22.80 ms, 0.000%
loss, Jain 1.0000).
