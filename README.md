
---

# CongestiQ – MARL for Adaptive TCP Congestion Control

> **Final-year project by Kosisochukwu Okafor (FUTO, Software Engineering)**  
> A shared-policy multi-flow reinforcement learning testbed for TCP congestion control in ns-3. The journal manuscript draft is in [`docu/paper/`](docu/paper/).

[![GitHub last commit](https://img.shields.io/github/last-commit/Ksschkw/CongestiQ-FYP)](https://github.com/Ksschkw/CongestiQ-FYP)
[![YouTube Playlist](https://img.shields.io/badge/YouTube-Playlist-red)](https://youtube.com/playlist?list=PLhU0J79Smu6kmr6QNJgd0cFa2f-UCwU1K)

---

## Table of Contents

- [What is CongestiQ?](#what-is-congestiq)
- [Repository Structure](#repository-structure)
- [Milestones](#milestones)
- [Setup & Installation](#setup--installation)
- [Usage](#usage)
- [Key Findings](#key-findings)
- [Documentation (the `docu/` folder)](#documentation)
- [Author](#author)
- [Acknowledgements](#acknowledgements)

---

## What is CongestiQ?

**CongestiQ** is a simulation‑based research platform that replaces traditional TCP congestion‑control algorithms (Reno, CUBIC, BBR) with a **Reinforcement Learning agent**. The agent learns to adjust the congestion window by interacting with a realistic network inside the **ns‑3** simulator.

### Why simulation, not real Linux TCP?

- **Safety** – Untrained RL policies could crash a real network.
- **Reproducibility** – Every experiment runs in an identical, controlled environment.
- **Speed** – Training happens in accelerated simulation time, not real‑time ACK intervals.

### Core design decisions

| Decision | Rationale |
|----------|-----------|
| **Offline training, frozen policy** | RL is too slow for per‑ACK decisions; we train in simulation, then evaluate. |
| **Shared joint-action policy** | One shared policy observes all flows and selects their window actions; execution is centralised. The paper does not claim decentralised execution. |
| **Periodic actions (every 100 ms)** | The policy acts at a fixed decision step, coarse enough to learn and simple to reason about. |
| **Discrete action space** | Five window choices per agent (keep, plus or minus 10 and 20 percent), sent as one joint value. |
| **Cooperative reward with a window charge** | Throughput and fairness are rewarded; queueing delay, loss and window growth are charged, which stops both flows from filling the queue. |
| **ns3‑gym bridge** | Python RL agents talk to ns‑3 via ZMQ and Protobuf. |

---

## Paper draft

The journal manuscript and its evidence are in [`docu/paper/`](docu/paper/):

- [`CongestiQ_paper.pdf`](docu/paper/draft/CongestiQ_paper.pdf) and
  [`CongestiQ_paper.docx`](docu/paper/draft/CongestiQ_paper.docx)
- [`paper.md`](docu/paper/draft/paper.md): Markdown source
- [`figures/`](docu/paper/figures/): publication figures
- [`results/`](docu/paper/results/): FlowMonitor files and summaries for every table
- [`notes/`](docu/paper/notes/): writing rules, results summary, topology correction and design notes
- [`code/`](docu/paper/code/): evaluation harness, retraining script and trained models

Headline results on the corrected DropTail topology (60 seconds, 10 Mbps,
20 ms one-way delay, 100-packet queue):

| Controller | Total throughput (kbps) | Mean delay (ms) | Loss (%) | Jain index |
| --- | --- | --- | --- | --- |
| TCP Reno | 9938.4 | 52.17 | 0.092 | 0.9895 |
| TCP CUBIC | 9757.5 | 51.80 | 0.467 | 0.9990 |
| TCP BBR | 7527.2 | 51.97 | 2.240 | 0.9380 |
| BDP rule | 9881.9 | 25.37 | 0.000 | 1.0000 |
| Learned policy (retrained) | 9881.9 | 25.37 | 0.000 | 1.0000 |

The learned policy matches the hand-coded BDP rule rather than beating it.
In mixed coexistence the learned flow receives less than half of the link
against legacy Reno, CUBIC or BBR. The paper also reports the silent ns-3
configuration failure, the default FqCoDel queue disc that overrides the
configured DropTail queue, and the verification protocol that detects them.

---

## Repository Structure

```
CongestiQ-FYP/
├── docu/                          ← All project documentation, notes, and results
│   ├── m1-network-sandbox/        ← M1: Reno vs CUBIC
│   ├── m2-congestion-dynamics/    ← M2: Multi‑flow analysis
│   ├── m3-single-agent-rl/        ← M3: RL environment and training
│   ├── m4-marl-training/          ← M4: MARL environment, training, evaluation
│   ├── m5-evaluation/             ← M5: Full benchmarks
│   ├── m6-final-documentation/    ← M6: report figures and defence material
│   └── paper/                     ← Journal manuscript, figures, results, notes and code
├── ns-3-dev/                      ← ns‑3 simulator (gitignored)
├── netanim/                       ← NetAnim visualiser (gitignored)
├── rl_agent/                      ← Python RL code (reward wrappers, training/eval scripts)
├── .gitignore
└── README.md                      ← This file
```

Everything you need to understand, reproduce, or evaluate my work lives inside `docu/`. Each milestone sub‑folder contains:

- `code/` – all source files (C++ simulation scripts, Python agents, modified ns‑3 modules)  
- `results/` – graphs (PNG), FlowMonitor XML, NetAnim screenshots  
- `notes/` - detailed observations, as-built narratives and experiment logs

---

## Milestones

| ID | Milestone | Status |
|----|-----------|--------|
| M1 | Network Sandbox | Complete |
| M2 | Congestion Dynamics | Complete |
| M3 | Single-Agent RL | Complete |
| M4 | MARL Training | Complete |
| M5 | Full Evaluation | Complete |
| M6 | Documentation and Defence | Complete |

Each milestone has a **dedicated walkthrough video**. See the [YouTube Playlist](https://youtube.com/playlist?list=PLhU0J79Smu6kmr6QNJgd0cFa2f-UCwU1K).

---

## Setup & Installation

### 1. Operating System & Dependencies

Developed on **Linux Mint 22 (Cinnamon)**. Ubuntu 22.04+ works identically.

```bash
sudo apt update && sudo apt install -y \
  build-essential gcc g++ cmake git \
  python3 python3-pip python3-venv python3-dev \
  libzmq3-dev libprotobuf-dev protobuf-compiler \
  libxml2-dev libgtk-3-dev libboost-dev libeigen3-dev \
  qtbase5-dev sqlite3 libsqlite3-dev graphviz
```

### 2. Clone and set up Python

```bash
git clone https://github.com/Ksschkw/CongestiQ-FYP.git
cd CongestiQ-FYP
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install gymnasium stable-baselines3 numpy matplotlib zmq protobuf==3.20.3
```

### 3. Build ns‑3 with the **ns3‑gym** module

```bash
cd ns-3-dev
cd contrib
git clone https://github.com/tkn-tub/ns3-gym.git
cd ns3-gym
git checkout app-ns-3.36+

# Generate protobuf files manually (often needed)
cd model
protoc --cpp_out=. messages.proto
cd ../..

# Patch CMakeLists to include messages.pb.cc and disable broken examples
# (see m3_as_built.md for the exact edits)

cd ../..
./ns3 configure --enable-examples
./ns3 build

# Install the Python side of ns3‑gym
cd contrib/ns3-gym/model/ns3gym
pip install -e .
# In ns3env.py, change `np.float` → `np.float64` for NumPy 2.x compatibility
```

---

## Usage

### Run a baseline Reno vs CUBIC simulation (M1)

```bash
cd ns-3-dev
./ns3 run scratch/dumbbell-tcp
```

Generate graphs:

```bash
cd docu/m1-network-sandbox
python3 code/plot_flowmon.py results/dumbbell-tcp-flowmon.xml
```

### Train the single-agent policy (M3 and M4)

```bash
cd rl_agent
python3 train_m3_v3.py
```

### Evaluate a single-agent model

```bash
python3 eval_m4_single_v2.py
```

### Train and evaluate the two-agent policy (M4 and M5)

```bash
python3 bc_warmstart.py
python3 finetune_marl.py
python3 m5_evaluate.py --marl --seeds 1 2 3 --duration 60
```

### Verify that the policy owns the congestion window

```bash
python3 verify_control.py --duration 15
```

### Reproduce the paper experiments

```bash
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/paper_eval.py main
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/paper_eval.py mixed
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/paper_eval.py seeds --seeds 1 2 3 4 5 --jitter 0.2
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/paper_eval.py sweep
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/paper_eval.py losscheck --duration 10 --queue-size 10p --bottleneck-delay 10ms --controller rule
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/plot_paper_figures.py
```

Retrain the two-flow policy in the corrected environment:

```bash
/home/ksschkw/Projects/fyp/venv/bin/python rl_agent/retrain_twoflow_corrected.py
```

### Run full evaluation baselines (M5)

```bash
cd ns-3-dev
./ns3 run "scratch/two-flow-baseline --tcp=TcpNewReno --duration=60"
./ns3 run "scratch/two-flow-baseline --tcp=TcpCubic --duration=60"
./ns3 run "scratch/two-flow-baseline --tcp=TcpBbr --duration=60"
```

---

## Key Findings

### M1 – Reno vs CUBIC

- CUBIC grabs more throughput (5331 kbps vs 4611 kbps) but both suffer from **bufferbloat** (~61 ms delay on a 20 ms path).  
- Full observations: [M1 observations](docu/m1-network-sandbox/notes/observations.md)

### M2 – Multi‑flow Dynamics

- BBR gets bullied by aggressive CUBIC flows → 82 ms delay, 2.5% loss.
- The bottleneck queue shows a perfect **TCP sawtooth**, confirming classic AIMD behaviour.
- Jain’s Fairness Index = 0.98, fair but at the cost of high latency.  
- Full observations: [M2 observations](docu/m2-congestion-dynamics/notes/observations.md)

### M3 – Single‑Agent RL

- **Two bugs were found.** The C++ environment reported a bogus throughput (the sum of `bytesInFlight` snapshots, not actual delivery), and the action code assigned the window to a fixed absolute value instead of multiplying it.
- Because of those two bugs, all three reward functions failed to push cwnd beyond ~209 kbps. Both bugs are now fixed, and the single-agent result after the fix is 8565.3 kbps.
- At the time, the agent learned a **zero-loss, ultra-low-latency policy** (22.8 ms delay, 0% loss) that was useless for bulk transfer.
- Lesson: **validate the observation space and the action path before designing rewards.**
- Full experiment log: [M3 experiment log](docu/m3-single-agent-rl/notes/m3_experiments.md)  
- As-built narrative: [M3 as-built](docu/m3-single-agent-rl/notes/m3_as_built.md)  
- Observations: [M3 observations](docu/m3-single-agent-rl/notes/m3_observations.md)

### M4 - Single-Agent RL Fix and MARL

- Fixed two critical bugs:
  - **Observation bug**: throughput now measured from `PacketSink::GetTotalRx()` delta.
  - **Action bug**: cwnd multiplier applied correctly.
- Single-agent RL achieved **8565.3 kbps** throughput, but with high delay (85.67 ms) and loss (0.34%).
- MARL two-agent environment built, trained and evaluated. The first evaluation matched CUBIC exactly. During the October correctness review I found the real cause: the no-op congestion control was configured before the `TcpL4Protocol` object existed, so `Config::Set` matched nothing and every socket ran the default TCP CUBIC. The corrected environment attaches the no-op control with `SetFailSafe` after the internet stack installs and aborts on a miss.
- The delivered two-flow policy was retrained after the queue-disc and loss-observation fixes (imitation warm start followed by PPO). It holds **27,650 bytes per flow**, matching the hand-coded BDP rule, and achieves **9881.9 kbps**, **25.37 ms** delay, **0.000%** loss and a Jain fairness index of **1.0000**. An earlier model trained before those fixes gave 8696.3 kbps / 22.80 ms and is kept for the record.
- Full details: [root cause correction](docu/m4-marl-training/notes/m4_root_cause_correction.md), [control verification](docu/m4-marl-training/notes/m4_control_verification.md), [retrain record](docu/m4-marl-training/notes/m4_retrain_v2.md), [how to run](docu/m4-marl-training/notes/m4_v2_how_to_run.md)

### M5 - Full Evaluation

- The paper results use the DropTail 100-packet bottleneck (flow control disabled so ns-3's default FqCoDel queue disc is not installed): Reno **9938.4 kbps / 52.17 ms / 0.092% / Jain 0.9895**, CUBIC **9757.5 kbps / 51.80 ms / 0.467% / 0.9990**, BBR **7527.2 kbps / 51.97 ms / 2.240% / 0.9380**.
- The retrained learned policy and the hand-coded BDP rule both deliver **9881.9 kbps at 25.37 ms with 0.000% loss and Jain 1.0000**, about 1% more throughput than CUBIC at about half its mean delay. The learned policy matches the rule rather than improving on it.
- In mixed coexistence the learned flow receives less than half of the link: 3687.8 vs 6244.4 kbps against Reno (Jain 0.9379), 3797.3 vs 6020.9 against CUBIC (0.9512) and 974.0 vs 7170.2 against BBR (0.6334).
- Full details: [paper results summary](docu/paper/notes/results_summary.md), [topology correction](docu/paper/notes/topology_discovery.md), [corrected evaluation](docu/m5-evaluation/notes/m5_corrected_evaluation.md), [M5 as-built](docu/m5-evaluation/notes/m5_as_built.md), [M5 observations](docu/m5-evaluation/notes/m5_observations.md)

---

## Documentation

The `docu/` folder is the project’s memory. Every milestone is self‑contained and linked below.

### M1 – Network Sandbox

- **Code:** [`dumbbell-tcp.cc`](docu/m1-network-sandbox/code/dumbbell-tcp.cc), [`plot_flowmon.py`](docu/m1-network-sandbox/code/plot_flowmon.py)  
- **Results:** [`throughput.png`](docu/m1-network-sandbox/results/throughput.png), [`delay.png`](docu/m1-network-sandbox/results/delay.png), [`loss.png`](docu/m1-network-sandbox/results/loss.png)  
- **Notes:** [`observations.md`](docu/m1-network-sandbox/notes/observations.md)  
- **Video:** [M1 Walkthrough](https://youtu.be/mEq3XPbP3ms)

### M2 – Congestion Dynamics

- **Code:** [`multi-flow-bottleneck.cc`](docu/m2-congestion-dynamics/code/multi-flow-bottleneck.cc), [`plot_multi_flow_stats.py`](docu/m2-congestion-dynamics/code/plot_multi_flow_stats.py), [`plot_queue.py`](docu/m2-congestion-dynamics/code/plot_queue.py)  
- **Results:** [`throughput_m2.png`](docu/m2-congestion-dynamics/results/throughput_m2.png), [`delay_m2.png`](docu/m2-congestion-dynamics/results/delay_m2.png), [`loss_m2.png`](docu/m2-congestion-dynamics/results/loss_m2.png), [`fairness_m2.png`](docu/m2-congestion-dynamics/results/fairness_m2.png), [`queue_occupancy.png`](docu/m2-congestion-dynamics/results/queue_occupancy.png)  
- **Notes:** [`observations.md`](docu/m2-congestion-dynamics/notes/observations.md)  
- **Video:** [M2 Walkthrough](https://youtu.be/rWTC8cTxTPI)

### M3 – Single‑Agent RL

- **C++ environment:** [`sim.cc`](docu/m3-single-agent-rl/code/sim.cc), [`tcp-rl-env.h`](docu/m3-single-agent-rl/code/tcp-rl-env.h), [`tcp-rl-env.cc`](docu/m3-single-agent-rl/code/tcp-rl-env.cc)  
- **Reward wrappers:** [`reward_wrapper.py` (v1)](docu/m3-single-agent-rl/code/reward_wrapper.py), [`reward_wrapper_v2.py` (v2)](docu/m3-single-agent-rl/code/reward_wrapper_v2.py), [`reward_wrapper_v3.py` (v3)](docu/m3-single-agent-rl/code/reward_wrapper_v3.py)  
- **Training scripts:** [`train_m3_v2.py`](docu/m3-single-agent-rl/code/train_m3_v2.py), [`train_m3_v3.py`](docu/m3-single-agent-rl/code/train_m3_v3.py)  
- **Evaluation scripts:** [`eval_safe.py`](docu/m3-single-agent-rl/code/eval_safe.py), [`eval_v2.py`](docu/m3-single-agent-rl/code/eval_v2.py), [`eval_v3.py`](docu/m3-single-agent-rl/code/eval_v3.py)  
- **Trained models:** [`ppo_rl_tcp_model.zip` (v1)](docu/m3-single-agent-rl/code/ppo_rl_tcp_model.zip), [`ppo_rl_tcp_model_v2.zip` (v2)](docu/m3-single-agent-rl/code/ppo_rl_tcp_model_v2.zip), [`ppo_rl_tcp_model_v3.zip` (v3)](docu/m3-single-agent-rl/code/ppo_rl_tcp_model_v3.zip)  
- **Results:** [`training_rewards_all.png`](docu/m3-single-agent-rl/results/training_rewards_all.png), [`throughput_comparison_all.png`](docu/m3-single-agent-rl/results/throughput_comparison_all.png), [`delay_comparison_all.png`](docu/m3-single-agent-rl/results/delay_comparison_all.png), [`loss_comparison_all.png`](docu/m3-single-agent-rl/results/loss_comparison_all.png)  
- **Notes:** [`m3_as_built.md`](docu/m3-single-agent-rl/notes/m3_as_built.md), [`m3_experiments.md`](docu/m3-single-agent-rl/notes/m3_experiments.md), [`m3_observations.md`](docu/m3-single-agent-rl/notes/m3_observations.md), [`setup-notes.md`](docu/m3-single-agent-rl/notes/setup-notes.md)  
- **Video:** [M3 Walkthrough](https://youtu.be/)

### M4 – MARL Training

- **C++ multi‑agent environment:** [`marl-multi-sim.cc`](docu/m4-marl-training/code/m4.3-marl-two-agents/marl-multi-sim.cc), [`marl-multi-env.h`](docu/m4-marl-training/code/m4.3-marl-two-agents/marl-multi-env.h), [`marl-multi-env.cc`](docu/m4-marl-training/code/m4.3-marl-two-agents/marl-multi-env.cc)  
- **Python wrapper:** [`marl_multi_env.py`](docu/m4-marl-training/code/m4.3-marl-two-agents/marl_multi_env.py)  
- **Training/eval:** [`train_marl_multi.py`](docu/m4-marl-training/code/m4.3-marl-two-agents/train_marl_multi.py), [`eval_marl_multi.py`](docu/m4-marl-training/code/m4.3-marl-two-agents/eval_marl_multi.py)  
- **Paper model (retrained two-flow):** [`ppo_marl_twoflow_v5.zip`](docu/paper/code/ppo_marl_twoflow_v5.zip)  
- **Earlier model:** [`ppo_marl_multi_v2.zip`](docu/m4-marl-training/code/m4.3-marl-two-agents/ppo_marl_multi_v2.zip)  
- **Notes:** [`m4_as_built.md`](docu/m4-marl-training/notes/m4_as_built.md), [`m4_experiments.md`](docu/m4-marl-training/notes/m4_experiments.md), [`m4_observations.md`](docu/m4-marl-training/notes/m4_observations.md)

### M5 – Full Evaluation

- **Baseline script:** [`two-flow-baseline.cc`](docu/m5-evaluation/code/two-flow-baseline.cc)  
- **Plotting:** [`plot_m5_results.py`](docu/m5-evaluation/code/plot_m5_results.py)  
- **Results:** [`m5_throughput_comparison.png`](docu/m5-evaluation/results/m5_throughput_comparison.png), [`m5_fairness_comparison.png`](docu/m5-evaluation/results/m5_fairness_comparison.png), [`m5_delay_comparison.png`](docu/m5-evaluation/results/m5_delay_comparison.png), [`m5_loss_comparison.png`](docu/m5-evaluation/results/m5_loss_comparison.png)  
- **FlowMonitor files:** [`two-flow-TcpNewReno.flowmon`](docu/m5-evaluation/results/two-flow-TcpNewReno.flowmon), [`two-flow-TcpCubic.flowmon`](docu/m5-evaluation/results/two-flow-TcpCubic.flowmon), [`two-flow-TcpBbr.flowmon`](docu/m5-evaluation/results/two-flow-TcpBbr.flowmon)  
- **Notes:** [`m5_as_built.md`](docu/m5-evaluation/notes/m5_as_built.md), [`m5_observations.md`](docu/m5-evaluation/notes/m5_observations.md)

### Paper

- **Manuscript:** [`CongestiQ_paper.pdf`](docu/paper/draft/CongestiQ_paper.pdf), [`CongestiQ_paper.docx`](docu/paper/draft/CongestiQ_paper.docx), [`paper.md`](docu/paper/draft/paper.md)
- **Code:** [`paper_eval.py`](docu/paper/code/paper_eval.py), [`retrain_twoflow_corrected.py`](docu/paper/code/retrain_twoflow_corrected.py), [`plot_paper_figures.py`](docu/paper/code/plot_paper_figures.py)
- **Models:** [`ppo_marl_twoflow_v5.zip`](docu/paper/code/ppo_marl_twoflow_v5.zip), [`ppo_marl_n3.zip`](docu/paper/code/ppo_marl_n3.zip), [`ppo_marl_n4.zip`](docu/paper/code/ppo_marl_n4.zip)
- **Results:** [`results/`](docu/paper/results/), **Figures:** [`figures/`](docu/paper/figures/)
- **Notes:** [`results_summary.md`](docu/paper/notes/results_summary.md), [`topology_discovery.md`](docu/paper/notes/topology_discovery.md), [`experiment_plan.md`](docu/paper/notes/experiment_plan.md)

### M6 - Final Documentation

- **Report:** [`MyFInalReport_corrected.docx`](reportssofar/MyFInalReport_corrected.docx)
- **Presentation:** [`Okafor_Kosisochukwu_Johnpaul_FYP_Presentation_corrected.pptx`](reportssofar/Okafor_Kosisochukwu_Johnpaul_FYP_Presentation_corrected.pptx)
- **Report figures:** [`figures/`](docu/m5-evaluation/results/figures/)
- **NetAnim guide:** [`netanim-guide.md`](docu/m6-final-documentation/notes/netanim-guide.md)

---

## Author

**Kosisochukwu Okafor**  
Final‑Year Student, Software Engineering  
Federal University of Technology, Owerri (FUTO)  

[GitHub](https://github.com/Ksschkw) • [LinkedIn](https://www.linkedin.com/in/okafor-kosisochukwu-65a256384/) • [YouTube Playlist](https://youtube.com/playlist?list=PLhU0J79Smu6kmr6QNJgd0cFa2f-UCwU1K)

---

## Acknowledgements

- ns‑3 and ns3‑gym communities for the simulation tools
- Stable‑Baselines3 and Gymnasium for the RL libraries
- My supervisor for guidance
- Everyone who provided feedback along the way