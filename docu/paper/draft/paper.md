# Fairness-Aware Multi-Agent Reinforcement Learning for TCP Congestion Control: An ns-3 Evaluation

Okafor Kosisochukwu Johnpaul, Department of Software Engineering, School of
Information and Communication Technology, Federal University of Technology,
Owerri, Nigeria

Ikenna Caesar Nwandu, Department of Software Engineering, School of
Information and Communication Technology, Federal University of Technology,
Owerri, Nigeria

Corresponding author: Ikenna Caesar Nwandu

## Abstract

The Transmission Control Protocol (TCP) regulates how much data each sender
keeps in flight on a shared path. Loss-based congestion control algorithms such
as TCP CUBIC fill router queues to detect congestion, and model-based
algorithms such as BBR (Bottleneck Bandwidth and Round-trip propagation time)
can receive unequal shares of a bottleneck when they compete with other flows.
Reinforcement learning (RL) has been applied to congestion control, but most
studies optimise a single agent in isolation. This paper evaluates a
fairness-aware multi-agent RL controller for TCP flows in Network Simulator 3
(ns-3). A shared policy observes the congestion window, smoothed round-trip
time, loss rate and throughput of each flow every 100 ms and selects one
discrete window action per flow. The reward combines throughput, Jain fairness
(a measure of how equally the flows share the link), queueing delay, loss and a
congestion window charge. The policy is initialised by behaviour cloning
(supervised training that reproduces a reference rule) from a simple rule that
targets the bandwidth-delay product and is refined with Proximal Policy
Optimization (PPO). On a two-flow, 10 Megabits per second (Mbps), 20
millisecond (ms) bottleneck with a 100-packet DropTail queue (a first-in
first-out buffer that drops packets when it is full), the learned policy
delivers 9881.9 kilobits per second (kbps) in total, a mean delay of 25.37 ms,
no measured packet loss and a Jain fairness index of 1.0000, against
9757.5 kbps, 51.80 ms, 0.467 percent loss and 0.9990 for TCP CUBIC. The
hand-coded reference rule reaches the same 9881.9 kbps at 25.37 ms with no
measured loss and a Jain fairness index of 1.0000, so the learned policy
matches, rather than improves on, the rule that seeded it. When one learned
flow competes with a legacy TCP flow, the two flows receive unequal shares
(Jain fairness 0.938 against Reno, 0.951 against CUBIC and 0.633 against
BBR). The paper also reports sensitivity to
buffer size, propagation delay and link capacity and scaling to three and four
flows. It documents a silent ns-3 configuration failure and a default queue
disc that can make an evaluation measure the simulator's default algorithm or
queue, together with verification steps that detect both conditions.

## Index Terms

TCP congestion control, reinforcement learning, multi-agent systems, fairness,
ns-3, network simulation

## 1. Introduction

Data transfer over the Internet is governed by the Transmission Control
Protocol (TCP), which delivers an ordered byte stream between two endpoints and
shares bottleneck links with other senders. The sending rate of each TCP
connection is regulated by a congestion window (cwnd), an upper bound on the
number of unacknowledged bytes that a sender may keep in flight. A congestion
control algorithm increases cwnd as acknowledgements arrive and reduces it when
it detects congestion. Routers do not report their queue occupancy to senders,
so each sender infers the state of the path from packet loss, delay and
delivery measurements.

Loss-based algorithms treat a dropped packet as the primary signal of
congestion. TCP Reno increases cwnd linearly and halves it after a loss
(Jacobson, 1988; Allman et al., 2009). TCP CUBIC, the default algorithm in
Linux, grows cwnd as a cubic function of the time elapsed since the last loss
(Ha et al., 2008; Xu et al., 2023). On a saturated bottleneck, both algorithms
keep the router queue occupied, which raises queueing delay without increasing
throughput. This condition is known as bufferbloat. The Bandwidth-Delay Product
(BDP), the product of bottleneck capacity and minimum round-trip propagation
time (RTT), is the volume of in-flight data that keeps the link busy without
forming a standing queue. BBR (Bottleneck Bandwidth and Round-trip propagation
time) estimates the bottleneck bandwidth and the minimum RTT and paces
transmissions near the BDP (Cardwell et al., 2017). When BBR shares a
bottleneck with loss-based flows, the two classes of algorithms can receive
unequal shares of capacity (Ware et al., 2019; Sarpkaya et al., 2025). The
Internet Engineering Task Force (IETF) requires new congestion control
algorithms to demonstrate safe coexistence with existing traffic, as specified
in Request for Comments (RFC) 9743 (Duke & Fairhurst, 2025).

Reinforcement learning (RL) has been proposed as an alternative to hand-written
control rules (Jay et al., 2019; Abbasloo et al., 2020). A learning agent
observes network state, such as cwnd, RTT and delivered throughput, and selects
actions that change cwnd. A scalar reward evaluates each decision, and training
adjusts the policy to increase the cumulative reward. Most published studies
treat congestion control as a single-agent problem: one learned sender
optimises its own reward while the other flows form part of the environment
(Seo & Cho, 2024; Mahajan et al., 2025). In a shared bottleneck, competing
flows are also decision makers. An agent that maximises its own throughput
tends to occupy the router queue and take capacity from other flows, and
evaluations of learned congestion control have reported fairness failures
against standard TCP (Giacomoni & Parisis, 2024). Multi-agent reinforcement
learning (MARL) represents several flows in one formulation (Liao et al.,
2024; Tian et al., 2025; Bai et al., 2025; Peng et al., 2025). Evidence
remains limited on three questions: whether a learned multi-flow controller
shares a bottleneck fairly, how it behaves beside standard TCP, and how
evaluation faults in the simulator can be detected.

This paper studies a fairness-aware multi-agent RL controller for TCP
congestion control in Network Simulator 3 (ns-3), a discrete-event network
simulator (Henderson et al., 2008; Riley & Henderson, 2010). All flows share
one policy. Every 100 ms the policy observes a four-value state vector for each
flow and selects one discrete window action for each flow. The reward combines
aggregate throughput, Jain's fairness index (a value between 0 and 1 that
measures how equally the flows share capacity; Jain et al., 1984), queueing
delay, measured loss and a congestion window charge. The policy is trained
with Proximal Policy Optimization (PPO), an actor-critic RL algorithm that
learns a policy together with a value estimate of the current state (Schulman
et al., 2017), after a behaviour cloning warm start from a simple rule that
targets the BDP.
We compare the learned controller with TCP Reno, TCP CUBIC, TCP BBR and the
hand-coded rule on a two-flow dumbbell. We then place one learned flow against
each legacy TCP variant, vary buffer size, propagation delay and link capacity,
and extend the policy to three and four flows.

The contributions of the paper are as follows.

1. A multi-flow RL formulation for congestion control on a shared bottleneck.
   The formulation uses per-flow discrete window actions (hold, increase by 10
   or 20 percent, decrease by 10 or 20 percent), a saturating observation
   normalisation and a cooperative reward with a per-byte congestion window
   charge.
2. A reproducible ns-3 and ns3-gym testbed with a verification protocol.
   ns3-gym is a bridge that allows a Python reinforcement learning program to
   control an ns-3 simulation. The protocol checks at run time which congestion
   control object owns each socket, tests the action effect with constant-action
   policies, and exposes a silent configuration failure in ns-3 that can make
   learned-policy evaluations measure the simulator's default TCP CUBIC
   instead. It also identifies a default traffic-control queue disc that
   overrides the configured DropTail queue unless flow control is disabled.
3. An empirical comparison that includes the hand-coded controller reproduced by
   the imitation stage, mixed coexistence with legacy TCP, a sensitivity sweep
   over buffer size, propagation delay and link capacity, and results for three
   and four flows.
4. An open-source implementation with the training scripts, the trained models
   and the FlowMonitor per-flow measurement files used for every table.
   FlowMonitor is the ns-3 module that records per-flow packet and byte
   statistics.

The main measured result is a match with the reference rule rather than a
learned improvement. On the two-flow dumbbell the learned policy delivers
9881.9 kbps at 25.37 ms, about 1 percent more throughput than TCP CUBIC
(9757.5 kbps at 51.80 ms) at about half its mean delay, with zero measured
loss and a Jain fairness index of 1.0000. The hand-coded rule it was trained
to imitate reaches the same 9881.9 kbps and 25.37 ms with no measured loss, so
the learned policy matches the rule and does not improve on it. When one flow
is a legacy TCP variant, the learned flow receives a smaller share than the
legacy flow, and the Jain fairness index falls to 0.938 against Reno, 0.951
against CUBIC and 0.633 against BBR. The
policies are trained in ns-3 with the ns3-gym bridge (Gawłowicz & Zubow, 2019)
and Stable-Baselines3, a Python reinforcement learning library (Raffin et al.,
2021). The paper reports these outcomes
together with the limits of the study, including the centralised joint-action
execution model and the imitation-initialised training procedure.

## 2. Related Work

Research on congestion control combines analytical protocol design, empirical
comparisons of deployed algorithms and, more recently, learned controllers.
This section reviews the classical algorithms and their behaviour on shared
bottlenecks, learning-based congestion control, multi-agent formulations,
imitation-based training and the simulation tools used for evaluation.

### 2.1 Classical Congestion Control and Shared Bottlenecks

Congestion control in the Transmission Control Protocol (TCP) developed from
the Additive Increase Multiplicative Decrease (AIMD) algorithm, which increases
the congestion window linearly while acknowledgements arrive and multiplies it
by a reduction factor after a loss (Jacobson, 1988). The Reno algorithm built
on this mechanism is specified in RFC 5681 (Allman et al., 2009). AIMD
converges towards a fair share among flows that share a bottleneck, but its
linear recovery is slow on high-capacity links. TCP CUBIC replaces linear growth
with a cubic function of the time since the last loss, which accelerates
recovery and makes window growth less dependent on the round-trip time (Ha et
al., 2008; Xu et al., 2023). Loss-based algorithms detect congestion only after
a buffer overflows, so on a saturated bottleneck they maintain a standing queue
and raise delay without increasing throughput. This behaviour is called
bufferbloat.

Model-based congestion control attempts to avoid the standing queue. BBR
(Bottleneck Bandwidth and Round-trip propagation time) estimates the bottleneck
bandwidth and the minimum round-trip propagation time and paces packets near
the bandwidth-delay product (Cardwell et al., 2017). The current specification
of version 3 of BBR (BBRv3) is an Internet-Draft of the IETF Congestion Control
Working Group (Cardwell et al., 2026). Studies of BBR sharing a bottleneck with loss-based
flows report unequal capacity shares that depend on the algorithm version and
on the router buffer depth (Ware et al., 2019; Sarpkaya et al., 2025; Yue et
al., 2025). Because deployment of a new algorithm affects existing traffic, the
Internet Engineering Task Force published RFC 9743, which specifies expectations
for safe coexistence and fairness when a new congestion control algorithm is
standardised (Duke & Fairhurst, 2025). The coexistence question motivates the
mixed-flow experiments in this paper.

### 2.2 Reinforcement Learning for Congestion Control

Reinforcement learning (RL) replaces fixed update rules with a policy that is
optimised through interaction. PCC Vivace uses online learning to maximise a
utility function of throughput and delay (Dong et al., 2018). Aurora applies
Proximal Policy Optimization (PPO) with a reward built from throughput, latency
and loss (Jay et al., 2019). Orca combines classical congestion control
mechanisms with deep RL to improve generalisation beyond the training
conditions (Abbasloo et al., 2020). SPINE separates frequent, lightweight
window updates from slower policy updates to reduce the computational overhead
of a learned controller (Tian et al., 2024). Indigo, evaluated within the
Pantheon benchmark, used imitation learning to derive a policy from an expert
controller (Yan et al., 2018). Early work such as TCP-Drinc mapped a set of
connection and path measurements to window adjustments with a deep network
(Xiao et al., 2019).

Several studies keep an existing protocol and use learning to tune its
parameters or to replace parts of its decision logic. Abedini and Nickray
(2025) used Q-learning to adjust congestion window thresholds in TCP CUBIC and
reported a 47 percent reduction in packet loss compared with standard CUBIC.
Seo and Cho (2024) implemented Deep Q-Network versions of TCP CUBIC and TCP
NewReno and reported improvements in throughput and round-trip time fairness.
Ağlamazlar, Eken and Geçici (2025) evaluated a Deep Q-Network agent in ns-3 and
reported throughput comparable to TCP CUBIC with a 46.29 percent reduction in
round-trip time. Mahajan et al. (2025) applied RL to congestion control in
wireless mesh networks using ns3-gym and reported an 81 percent throughput
improvement over standard TCP variants. Chae et al. (2026) evaluated a Deep
Q-Network controller in ns-3 with a ceiling-normalised reward. Kiarie et al.
(2025) compared state, action and reward choices for RL congestion control and
found that discrete actions outperformed continuous ones in their experiments.

These studies frame congestion control as a single-agent problem. The learned
sender observes its own state and maximises its own reward, while other flows
are part of the environment. In a shared bottleneck, competing flows are also
decision makers. A policy that maximises its own throughput can occupy the
router queue and reduce the share of the other flows. A systematic emulation
study of learned congestion control reported fairness failures and limited
generalisation for two well-known RL controllers when they competed with TCP
CUBIC (Giacomoni & Parisis, 2024). The coexistence requirement of RFC 9743 and
the fairness results of classical algorithms raise a multi-agent question that
single-agent evaluations do not answer.

### 2.3 Multi-Agent Reinforcement Learning and Fairness

Multi-agent reinforcement learning (MARL) trains several decision makers that
interact in a shared environment. Multi-Agent Deep Deterministic Policy
Gradient (MADDPG) uses a centralised critic during training and decentralised
actors during execution (Lowe et al., 2017). Value factorisation methods such
as QMIX and Value-Decomposition Networks (VDN) learn a joint action value from
per-agent values under a shared team reward (Rashid et al., 2018; Sunehag et
al., 2018), and parameter sharing across homogeneous agents is a standard
cooperative design (Gupta et al., 2017). Multi-agent PPO (MAPPO) combines PPO
with parameter sharing and a centralised value function and is a strong
baseline for cooperative multi-agent tasks (Yu et al., 2022). Centralised
training with decentralised execution (CTDE) is a common design pattern in this
literature.

Several recent systems apply MARL to congestion control with an explicit
fairness objective. Astraea optimises fairness and stability across competing
learned flows (Liao et al., 2024), and a journal extension studies the same
problem further (Tian et al., 2026). Jury separates fairness control from the
main learned policy and tests fairness across heterogeneous round-trip times
and multiple bottlenecks (Tian et al., 2025). Pisces uses MAPPO under CTDE with
meta-learning and a reward that contains Jain's fairness index (Bai et al.,
2025). MACC also uses MAPPO with CTDE and a combined fairness and loss
objective on a dumbbell topology (Peng et al., 2025). Pareto studies fair
congestion control with online RL (Emara et al., 2022).

The controller in this paper uses one shared policy over a joint state and a
joint discrete action space, as described in Section 3. Execution is
centralised and the paper does not claim CTDE. The mixed-flow experiments in
Section 6.2 evaluate the controller when one of the flows is a standard TCP
variant rather than a second copy of the learned policy.

### 2.4 Imitation and Demonstration Initialised Reinforcement Learning

Behaviour cloning trains a policy by supervised learning on state and action
pairs recorded from a reference controller. It is simple and stable, but it
cannot improve on the reference behaviour by itself, and errors can accumulate
when the learned policy visits states that the reference controller did not
(Ross et al., 2011). Combining demonstrations with RL has a longer history:
supervised updates from demonstrations can be mixed with temporal-difference
updates (Hester et al., 2018), adversarial imitation methods learn a policy
from expert trajectories without direct action labels (Ho & Ermon, 2016), and
behaviour cloning followed by RL fine-tuning is an established recipe for
learning from demonstrations (Rajeswaran et al., 2018). In this paper
demonstrations provide the starting point for PPO, and the measured metrics
before and after the PPO refinement are reported separately (Section 3.4).

### 2.5 Simulation Tools and Evaluation Validity

ns-3 is a discrete-event network simulator that models the Internet protocol
stack, link layers and queueing at packet granularity (Henderson et al., 2008;
Riley & Henderson, 2010). The ns3-gym module connects ns-3 to Python RL
libraries through the OpenAI Gym interface, a standard interface for RL
environments, and allows an external agent to exchange observations, actions
and rewards with a running simulation (Gawłowicz & Zubow, 2019). Gymnasium is
the maintained interface standard used by current RL libraries (Towers et al.,
2024). A comparison of RL networking
platforms notes that ns3-gym runs the agent in a separate process and has
limited multi-agent support (Giacomoni et al., 2024). The simulation
environment used in this paper builds on this bridge with a Gymnasium wrapper
for current RL libraries.

Simulation evaluations of learned transport protocols depend on details that
are easy to miss, including whether the learned controller actually owns the
congestion window, how the observation is normalised and whether reported
metrics are parsed from per-flow statistics. Section 4.2 documents one such
failure in ns-3 that produces plausible but invalid results without an error
message. The verification steps reported here are intended to make such
failures visible in future studies.

## 3. Problem Formulation and Controller Design

### 3.1 Decision Process

We model N flows that share one bottleneck link as a discrete-time Markov
decision process, a model of a decision maker that observes a state, takes an
action and receives a reward at discrete steps, with a fixed decision interval
of 100 ms. At decision step t, the environment returns a state vector with
four values for each flow i:

- the congestion window cwnd_i in bytes;
- the smoothed round-trip time srtt_i in milliseconds;
- the loss rate loss_i over the last step, as a ratio between 0 and 1;
- the delivered throughput thr_i in bits per second.

For two flows the state vector has eight values. Raw values span several
orders of magnitude, and an earlier training run produced Not a Number (NaN)
loss values when they were fed directly to the policy. The Gymnasium wrapper,
a Python environment interface used by the reinforcement learning library,
therefore maps every component into [0, 1]. The congestion window uses the
saturating transform cwnd / (cwnd + 50000), which keeps windows above 50
kilobytes (KB) distinguishable instead of clipping them at a fixed maximum. The smoothed RTT
is divided by 300 ms and clipped. The loss rate is already in [0, 1]. The
throughput is divided by 10 Mbps and clipped. Non-finite values are replaced
by zero before normalisation.

Section 4.3 describes the per-step loss measurement that populates this input
and the check that validates it.

### 3.2 Action Space

Each flow has five discrete actions that scale its congestion window:

- action 0 multiplies cwnd by 1.0 (hold);
- action 1 multiplies cwnd by 1.1;
- action 2 multiplies cwnd by 0.9;
- action 3 multiplies cwnd by 1.2;
- action 4 multiplies cwnd by 0.8.

The new window is computed from the current socket window and is kept at or
above one segment size. For N flows the joint action is a single integer in
[0, 5^N). Flow i is the digit with weight 5^i, so flow 0 is the least
significant digit. For two flows the joint action space has 25 values. An
earlier version used a continuous action for each flow and rounded it to the
five levels in Python; its deterministic policy stayed near the lower bound of
the space and did not select the window increases favoured by the reward. A
discrete joint action makes the deterministic choice an explicit action of the
policy.

The policy observes the concatenated state of all flows and selects the joint
action. Execution is therefore centralised: one controller sets both windows.
The action space is factorised by flow and the same policy network produces
every digit, but the two agents do not act independently on local observations.
The paper does not claim decentralised execution.

### 3.3 Cooperative Reward

After each decision step the environment computes a scalar reward:

R = 60 * min(T_total / 10, 1) + 20 * J - 0.3 * D_q - 20 * L - 0.0005 * C_avg

where T_total is the sum of the flow throughputs in Mbps, J is Jain's fairness
index computed from the flow throughputs, D_q is the average queueing delay in
milliseconds, L is the average measured loss rate and C_avg is the average
congestion window in bytes. Queueing delay for a flow is its smoothed RTT minus
the lowest smoothed RTT observed so far for that flow, floored at zero. This
reward-side quantity differs from the FlowMonitor mean delay reported in
Section 6, which measures one-way packet delay from sender to receiver and
includes propagation and transmission time. The
first term awards up to 60 points when the flows together saturate the 10 Mbps
link, and the fairness term awards up to 20 points when the flows receive equal
shares. The delay and loss terms penalise queueing and dropped packets. The
window charge subtracts 0.0005 points for each byte of the average window, so a
25 KB window costs about 12.5 points per step and a flooded window of several
hundred kilobytes costs hundreds of points. The charge is the term that makes a
policy which leaves the router queue full unattractive.

The reward weights were selected from constant-action measurements rather than
a systematic search. An earlier reward gave throughput up to 20 points and
charged 1 point per millisecond of queueing delay; a constant-action test
showed that holding a small window earned the most reward under that formula. A
later formula with 60 throughput points and a smaller delay charge produced a
policy that raised the window at every step and flooded the queue. Adding the
per-byte window charge made the flooding action expensive. Under the final
reward, a constant increase of 20 percent per step earns a strongly negative
reward because the queue fills, while the reference rule that raises the window
to about 25 KB and then holds it earns about 73 points per step.

### 3.4 Policy and Training Procedure

The policy is a multilayer perceptron, a fully connected neural network, with
two hidden layers of 64 units and hyperbolic tangent activations, shared by
all flows. The network outputs 25 action logits for two flows (5^N in general)
and one value estimate. Training uses PPO from Stable-Baselines3, a Python
library of reinforcement learning algorithms (Raffin et al., 2021), with 2048
rollout steps collected before each update, a batch size of 64, 10 update
epochs, a discount factor of 0.99 for future rewards and an entropy
coefficient of 0.02 that encourages exploration during the original run.

PPO trained from random weights converged to a policy that raised the window at
every step and flooded the router queue. To provide a starting point near the
intended operating point, we collected demonstrations from a reference
controller and behaviour-cloned the policy head on them. The reference
controller raises both windows by 20 percent while the congestion window is
below 25 KB and holds both otherwise. The 25 KB target is half of the 50 KB BDP
of the default path, which corresponds to an equal share for two flows.
Demonstrations were collected in the corrected DropTail environment by running
the environment with random actions for part of each episode so that the
window visited a wide range of values, and labelling every visited state with
the action the reference rule would select. Ten episodes produced 5,990 state
and action pairs. Six episodes used the default 100-packet queue and four used
a 15-packet queue so that states with nonzero measured loss were present in the
demonstration data; 260 of the 5,990 states carry a nonzero loss observation.

Behaviour cloning is supervised learning: the policy network is trained to
reproduce the reference action for an observed state. The clone reached 99.9
percent overall agreement with the reference controller (99.7 percent on
increase transitions). PPO then refined the cloned policy for 3,000 steps at a
learning rate of 5e-5 with an entropy coefficient of 0.002. The refined policy
holds 27,650 bytes per flow and produces the same measured metrics on the
default topology as the cloned policy (9881.9 kbps, 25.37 ms, zero loss and a
Jain fairness index of 1.0000), so the refinement preserved the behaviour
learned from the demonstrations. The delivered model is the refined model. We
describe this procedure as imitation-initialised PPO and do not present the
policy as having learned congestion control from scratch.

## 4. Testbed and Verification

### 4.1 Network Topology and Simulation

The topology is a dumbbell. Two sender nodes and two receiver nodes connect
through two routers. Each sender has a 100 Mbps, 1 ms access link to the first
router, and each receiver has a 100 Mbps, 1 ms access link to the second
router. The bottleneck between the routers has a data rate of 10 Mbps, a
one-way propagation delay of 20 ms and a DropTail queue of 100 packets. A
DropTail queue accepts packets in arrival order and drops any packet that
arrives when the buffer is full. The base round-trip propagation delay is
therefore 40 ms and the BDP is 50 KB.

A second ns-3 default affects which queue is actually the bottleneck buffer.
InternetStackHelper attaches a TrafficControlLayer to every node, and
PointToPointHelper enables flow control by default, which attaches a device
queue interface. When addresses are assigned, IPv4AddressHelper then installs
a default traffic-control queue disc of type FqCoDelQueueDisc (a fair
queueing queue disc with controlled delay) on every device with that
interface. The queue disc holds the packets while the configured
device DropTail queue receives one packet at a time, so a simulator that only
sets the device queue size measures the queue disc instead. The simulators in
this paper call DisableFlowControl on the access and bottleneck link helpers
before the links are installed. This prevents the default queue disc from being
installed, so the device DropTail queue with the configured size is the only
queue on the link. The results in Section 6 were obtained with this
configuration. An earlier evaluation in the project that did not disable flow
control produced different CUBIC values on the same nominal parameters,
9936.9 kbps and 60.88 ms, because its bottleneck queue was the default FqCoDel
queue disc.

A BulkSend application on each sender transfers data to a PacketSink on the
corresponding receiver for 60 seconds. BulkSend generates a continuous stream
of data, and PacketSink consumes the received bytes and records the total. For
N flows the simulator creates N senders and N receivers with the same link
parameters.

The simulator is ns-3 (version 3.36 or later) built with ns3-gym, a module
that connects ns-3 simulations to reinforcement learning environments. A
Python process communicates with the ns-3 process over a ZeroMQ socket, a
message-passing library, using Protocol Buffers for serialisation, a binary
encoding for structured messages. The Gymnasium wrapper normalises
observations and converts the legacy Gym interface of ns3-gym into the
Gymnasium interface required by Stable-Baselines3. The ns-3 process advances
its event loop and sends a state when the 100 ms decision timer fires; the
Python process returns an action and the simulator continues.

[[FIG:fig_architecture.png|Figure 1. Multi-flow reinforcement learning testbed. The Python process and the ns-3 process exchange state, action and reward over ZeroMQ using Protocol Buffers.]]

The simulator replaces each controlled sender's congestion control with a
no-op class that performs no window changes, so the policy is the only source of
window updates. Each sender socket's congestion control is set to this class
with Config::SetFailSafe after the InternetStackHelper has been installed, and
the program aborts if the call fails or if the congestion control object
reported by a live socket is not the no-op class.

FlowMonitor, an ns-3 module that records per-flow statistics at the network
layer, writes the statistics of each run to an Extensible Markup Language
(XML) file. Throughput is the received bytes multiplied by eight and divided
by the flow duration. Mean delay is the sum of packet delays divided by the
number of received packets. Loss ratio is the number of lost packets divided
by the number of transmitted packets. Jain's fairness index is computed from
the per-flow throughputs.

### 4.2 Verification Protocol and a Silent Configuration Failure

An earlier evaluation of the multi-agent policy produced throughput, delay and
fairness values that were identical to those of two TCP CUBIC flows. The
policy was running, but it did not control the congestion window. The
configuration call that set the socket type ran before the InternetStackHelper
was installed. The TCP layer 4 protocol object is created during that install,
so the configuration path referred to an object that did not exist yet.
Config::Set does not report a missed match: it looks up the matching objects
and sets the attribute on each of them, so a path with no matches returns
without an error. Every sender socket was therefore created with the default
algorithm, TCP CUBIC. The Python policy wrote a new congestion window every
100 ms while the native implementation changed the same window on every
acknowledgement; the native changes dominated and the recorded metrics
belonged to TCP CUBIC.

The repaired simulator applies three checks. First, the socket type is set
after the internet stack is installed, with Config::SetFailSafe, and the
program aborts if no object matches. Second, at the first decision step the
program reads the congestion control object attached to each live socket,
prints its name and aborts if a controlled sender is not running the no-op
class. Third, a
constant-action test runs the same topology with each action applied at every
step. If the policy owns the window, repeated decreases collapse the window
and throughput, holding keeps the window constant and repeated increases grow
it. A native loss-based algorithm cannot hold a congestion window constant for
15 seconds, because it grows the window on every acknowledgement and cuts it
on loss. The test also showed that the reward formula in the original report
made holding a small window the best constant action, which led to the
calibrated reward used in this paper.

[[FIG:fig_reward.png|Figure 2. Mean reward per step for each constant congestion window action under the initial report reward and under the calibrated reward used in this paper.]]

Two related defects were found in the single-flow environment during the
development of the testbed. The throughput observation summed instantaneous
snapshots of bytes in flight and divided by the step time, which measures the
amount of data on the wire at an instant rather than the data delivered to the
receiver, and the resulting value stayed near zero. The action handler stored a
window multiplier as an absolute window value of the form multiplier times
1000 bytes and assigned that value to the socket, so the congestion window was
reset to a small constant at every step instead of being scaled. The
observation was replaced by the difference in delivered bytes at the
PacketSink between consecutive steps, and the action handler now multiplies
the current window. Both faults had produced plausible training curves while
the measured network behaviour stayed wrong, which is why the paper reports
the checks that exposed them.

We report these findings because the failure is silent and the evaluation
otherwise looks valid. An evaluation that does not check window ownership
cannot distinguish a learned congestion controller from the simulator's default
algorithm.

### 4.3 Per-Step Loss Measurement

The loss slot of the observation is computed from two counters so that the
observation and the loss term of the reward reflect actual packet loss. A drop
at the bottleneck queue is traced, the Internet Protocol version 4 (IPv4)
source address of the dropped packet is read after removing the point-to-point
protocol header and the packet is attributed to the corresponding flow.
Delivered segments are counted at each PacketSink through the RxWithAddresses
trace. At each decision step, the per-flow loss rate is drops / (drops +
delivered). The delivered two-flow policy was retrained with this measurement
active, and four of its ten demonstration episodes used a 15-packet queue so
that the imitation data includes states with nonzero loss. The loss term had
no effect on the default-topology behaviour because that policy produces no
measured loss there. Section 6.6 validates the measurement on a small queue
that forces drops.

## 5. Experimental Setup

We evaluate the learned controller against three baseline TCP algorithms (TCP
Reno, TCP CUBIC and TCP BBR) and against the hand-coded rule controller. Each
baseline runs in the same topology with the same traffic, link parameters and
duration as the learned controller. In the baseline runs the socket type is
set to the respective ns-3 congestion control class, and the run aborts if the
class cannot be attached.

The metrics follow the FlowMonitor definitions in Section 4.1. Total
throughput is the sum of the per-flow throughputs and utilisation is total
throughput divided by the 10 Mbps bottleneck capacity. Mean delay is the mean
of the per-flow mean delays, and loss is the mean of the per-flow loss ratios.
Jain's fairness index is computed from the per-flow throughputs.

The experiments are:

1. Main two-flow comparison: TCP Reno, TCP CUBIC, TCP BBR, the learned
   policy and the hand-coded rule on the default topology for 60 seconds.
2. Mixed coexistence: one learned flow (or one rule-controlled flow) shares
   the bottleneck with one legacy TCP flow running Reno, CUBIC or BBR.
3. Sensitivity sweep: queue size (25, 50, 100 and 200 packets), one-way
   bottleneck delay (10, 20 and 40 ms) and bottleneck capacity (5, 10 and
   20 Mbps), with all other parameters at their default values.
4. Repeated runs: five seed runs with a random start-time offset of up to 0.2 s
   drawn per flow, for each controller and baseline.
5. Scaling: policies trained with the same procedure for three and four flows,
   compared with N-flow baselines.
6. Loss observation check: the rule-controlled run on a 10-packet queue with
   10 ms one-way bottleneck delay, comparing the mean observed per-step loss
   rate with the FlowMonitor loss.

Unless stated otherwise, each reported experiment is a single deterministic
run of a deterministic policy or a deterministic protocol in a symmetric
topology. Identical values across seeds without jitter therefore reflect the
simulator's determinism, not a statistical estimate. The repeated runs in
experiment 4 provide the variance estimate.

## 6. Results and Discussion

Unless stated otherwise, the experiments in this section use the topology and
metric definitions of Section 4 and Section 5. Every value is computed from the
FlowMonitor files in the project artifact.

### 6.1 Two-Flow Comparison and the Hand-Coded Rule

Table 1 reports the main two-flow comparison over 60 seconds. The learned
policy reaches 9881.9 kbps in total, a mean delay of 25.37 ms, zero measured
loss and a Jain fairness index of 1.0000. TCP CUBIC reaches 9757.5 kbps,
51.80 ms, 0.467 percent loss and a Jain index of 0.9990. The learned policy
therefore delivers about 1 percent more throughput than TCP CUBIC while its
mean delay is about 51 percent lower, its loss is lower and its fairness index
is higher. TCP Reno delivers 9938.4 kbps at 52.17 ms with 0.092 percent loss
and a Jain index of 0.9895. TCP BBR delivers 7527.2 kbps at 51.97 ms with
2.240 percent loss and a Jain index of 0.9380 on this 100-packet DropTail
bottleneck; in this shallow-buffer setting the ns-3 TcpBbr implementation
performs below TCP CUBIC and TCP Reno. The BBR result is specific to this ns-3
implementation and buffer size, and studies of BBR fairness also report strong
dependence on buffer depth (Yue et al., 2025).

Table 1. Two-flow comparison over 60 seconds on the 10 Mbps, 20 ms bottleneck
with a 100-packet DropTail queue.

| Controller | Total throughput (kbps) | Utilisation (percent) | Mean delay (ms) | Loss (percent) | Jain index |
| --- | --- | --- | --- | --- | --- |
| TCP Reno | 9938.4 | 99.38 | 52.17 | 0.092 | 0.9895 |
| TCP CUBIC | 9757.5 | 97.58 | 51.80 | 0.467 | 0.9990 |
| TCP BBR | 7527.2 | 75.27 | 51.97 | 2.240 | 0.9380 |
| BDP rule | 9881.9 | 98.82 | 25.37 | 0.000 | 1.0000 |
| Learned policy | 9881.9 | 98.82 | 25.37 | 0.000 | 1.0000 |

[[FIG:fig_main_comparison.png|Figure 3. Two-flow comparison of TCP Reno, TCP CUBIC, TCP BBR, the hand-coded BDP rule and the learned policy on throughput, mean delay, packet loss and Jain fairness.]]

The hand-coded rule that seeded the learned policy delivers 9881.9 kbps at
25.37 ms with no measured loss and a Jain index of 1.0000. The learned policy
reaches the same values. It therefore matches the rule it was trained to
imitate and does not improve on it. The congestion window traces in Figure 4
show both flows of both controllers. Each flow increases the window from the
initial 5,360 bytes in 20 percent steps and holds at 27,650 bytes per flow,
which is slightly above the fair share of the 50 KB BDP (25,000 bytes per
flow). Both flows together keep 55,300 bytes in flight, so a small standing
queue adds a few milliseconds of delay while the link reaches 98.8 percent
utilisation. The behaviour-cloning stage learned this threshold and the PPO
refinement preserved it, leaving the measured metrics unchanged. The learned
policy did not discover a better trade-off than the demonstration rule.

[[FIG:fig_cwnd.png|Figure 4. Congestion window of the two flows over 60 seconds under the learned policy and under the hand-coded BDP rule, against the fair share of the bandwidth-delay product (25 KB).]]

### 6.2 Mixed Coexistence with Legacy TCP

Table 2 reports the mixed experiments, in which sender 0 is controlled by the
learned policy or the hand-coded rule and sender 1 runs a legacy TCP variant.
The policy was trained only in symmetric self-play with two copies of the same
controller, so these results are a zero-shot test of coexistence.

Table 2. Mixed coexistence on the 60 second, 10 Mbps, 20 ms dumbbell with a
100-packet DropTail queue. Per-flow throughput is shown for the controlled flow
and the legacy flow, in kbps.

| Scenario | Controlled flow (kbps) | Legacy flow (kbps) | Total (kbps) | Mean delay (ms) | Loss (percent) | Jain index |
| --- | --- | --- | --- | --- | --- | --- |
| Learned vs Reno | 3687.8 | 6244.4 | 9932.2 | 54.53 | 0.071 | 0.9379 |
| Rule vs Reno | 3118.4 | 6814.3 | 9932.7 | 53.75 | 0.068 | 0.8784 |
| Learned vs CUBIC | 3797.3 | 6020.9 | 9818.2 | 52.28 | 0.199 | 0.9512 |
| Rule vs CUBIC | 3198.9 | 6626.7 | 9825.5 | 52.08 | 0.172 | 0.8915 |
| Learned vs BBR | 974.0 | 7170.2 | 8144.3 | 43.26 | 3.405 | 0.6334 |
| Rule vs BBR | 2021.6 | 6858.5 | 8880.2 | 51.65 | 3.830 | 0.7712 |

In every mixed scenario the controlled flow receives less than half of the
link. Against TCP Reno the learned flow receives 3687.8 kbps and the legacy
flow receives 6244.4 kbps (Jain index 0.9379). Against TCP CUBIC the learned
flow receives 3797.3 kbps and the legacy flow receives 6020.9 kbps (0.9512).
Against TCP BBR the learned flow receives 974.0 kbps and the legacy flow
receives 7170.2 kbps (0.6334). The rule-controlled flow shows the same pattern,
with 3118.4 kbps against Reno, 3198.9 kbps against CUBIC and 2021.6 kbps
against BBR. The learned flow therefore holds a slightly larger share than the
rule against Reno and CUBIC and a smaller share against BBR, although it
remains below half of the link in every case. The cooperative reward produced
equal shares in self-play because both flows followed the same policy and the
topology is symmetric. It provides no guarantee when the other flow follows a
different algorithm. In this setting the learned policy does not maintain an
equal share of the link, and the result is consistent with the fairness
failures reported for other learned congestion controllers in mixed
competition (Giacomoni & Parisis, 2024). A controller that is trained with a
legacy competitor in the loop, or that applies a local fairness mechanism,
would be needed to address this case; Section 7 records the limitation.

[[FIG:fig_mixed.png|Figure 5. Mixed coexistence of the learned policy and the hand-coded rule against TCP Reno, TCP CUBIC and TCP BBR: per-flow throughput, per-flow mean delay and Jain fairness index.]]

### 6.3 Sensitivity to Buffer Size, Propagation Delay and Capacity

Figure 6 reports the one-factor sensitivity sweep. Each point changes one
parameter of the default topology while the other parameters stay at their
default values.

The learned policy and the hand-coded rule do not change with the buffer size:
at 25, 50, 100 and 200 packets both deliver 9881.9 kbps at 25.37 ms with zero
loss and Jain index 1.0000. Their windows limit the in-flight data to about
the BDP, so the queue never fills and the buffer size is not exercised. TCP CUBIC uses the extra buffer: from a 25-packet queue to a
200-packet queue its throughput rises from 9183.2 to 9912.4 kbps while its mean
delay rises from 26.84 to 88.16 ms, with loss between 0.391 and 0.467 percent.
TCP BBR depends strongly on the buffer in the opposite direction: with 25
packets it delivers 4539.0 kbps with 6.508 percent loss and 28.88 ms mean
delay, with 100 packets it delivers 7527.2 kbps with 2.240 percent loss and
51.97 ms, and with 200 packets it delivers 9739.4 kbps with 0.422 percent loss
and 73.84 ms. This dependence on buffer depth is consistent with the
buffer-size effects reported for BBR fairness (Yue et al., 2025).

Changing the one-way propagation delay from 10 to 40 ms changes the BDP from
25 to 100 KB. At 10 ms the learned policy reaches 9923.3 kbps (99.2 percent
utilisation) at 27.23 ms with zero loss and Jain index 1.0000, while the rule
reaches 9923.7 kbps at 35.15 ms with zero loss; the learned policy keeps a
shorter queue than the rule. At 20 ms the
values are those of Table 1. At 40 ms both the learned policy and the rule use
less of the link, 6600.3 kbps (66.0 percent) and 5508.8 kbps (55.1 percent)
with zero loss and 42.82 ms delay, because their window targets were learned
for the default BDP and are too small for a 100 KB BDP. TCP CUBIC reaches 96.0
percent utilisation at 63.95 ms and TCP BBR reaches 87.6 percent at 65.23 ms
with 2.964 percent loss at 40 ms. The learned policy adapts in part to the
shorter delay, because smoothed RTT is one of its observations, but it does
not scale its target with the BDP.

The capacity sweep shows the same limit. At the default 10 Mbps link the
values are those of Table 1. At 20 Mbps the learned policy delivers 10512.4
kbps (52.6 percent utilisation) at 22.44 ms with zero loss, the same values as
the rule, while TCP CUBIC reaches 19390.5 kbps (97.0 percent) at 35.33 ms with
0.196 percent loss and TCP BBR reaches 18010.3 kbps (90.1 percent) at 35.36 ms
with 1.870 percent loss. At 5 Mbps the rule delivers 4963.6 kbps (99.3
percent) at 72.22 ms with zero loss, while the learned policy delivers 4784.5
kbps (95.7 percent) at 89.01 ms with 0.140 percent loss and Jain index 0.9952.
The loss observation was present during training, so the 5 Mbps loss does not
move the policy outside its training range; its higher delay than the rule
shows that the fixed window target still does not scale with the BDP. This
sweep marks the value of the sensitivity test: the learned policy is tied to
the topology on which it was trained, and a controller that is meant to
generalise would need observations that expose the BDP and training across
link parameters.

[[FIG:fig_sweep.png|Figure 6. Sensitivity of total throughput (top) and mean delay (bottom) to queue size, one-way propagation delay and bottleneck capacity for TCP CUBIC, TCP BBR, the hand-coded BDP rule and the learned policy.]]

### 6.4 Repeated Runs with Start-Time Jitter

Each controller and baseline was run five times with an independent seed and a
random start-time offset of up to 0.2 s drawn for each flow. The measured
means and standard deviations are as follows. The learned policy and the
hand-coded rule deliver the same means, 9861.8 ± 4.4 kbps at 25.36 ± 0.00 ms
with zero loss and Jain index 1.0000 ± 0.0000. TCP Reno delivers 9939.4 ±
0.9 kbps at 54.94 ± 0.87 ms with 0.096 percent loss and Jain index 0.9609 ±
0.0089. TCP CUBIC delivers 9757.0 ± 0.5 kbps at 51.58 ± 0.13 ms with 0.418
percent loss and Jain index 0.9977 ± 0.0011. TCP BBR delivers 7007.1 ±
518.8 kbps at 48.43 ± 2.39 ms with 3.217 percent loss and Jain index 0.9769 ±
0.0193.

The learned policy and the rule are stable across these runs because their
deterministic threshold behaviour settles to the same operating point after a
short startup period, and the 60 second averages dilute the start-time offset.
The standard deviations of the learned policy and the rule are small. The
classical baselines show larger variation: TCP BBR throughput changes by
several hundred kbps across seeds and TCP Reno fairness drops from its single
run value when one flow starts earlier than the other. The zero loss and Jain
index of 1.0000 for the learned policy hold in every seed. The seed means
differ slightly from the single runs of Table 1 because both the start offsets
and the simulation seed change the initial transient.

### 6.5 Scaling to Three and Four Flows

To test scaling, we trained policies for three and four flows with the same
procedure and the same network architecture as the two-flow policy. The
reference controller for these runs sets the per-flow target to the fair share
of the BDP, 50000 / N bytes, which is 16,667 bytes for three flows and 12,500
bytes for four flows. Behaviour cloning reached 99.9 percent per-agent action
agreement on the demonstrations for both models. The learned joint action
space size is 125 for three flows and 625 for four flows.

Table 3 and Figure 7 report the results. With three flows the learned policy
delivers 9909.7 kbps (99.1 percent utilisation) at 23.49 ms with zero loss and
Jain index 0.9923. TCP CUBIC delivers 9786.0 kbps at 55.36 ms with 0.562
percent loss and Jain index 0.9907; TCP Reno delivers 9945.6 kbps at 53.62 ms
with 0.106 percent loss and Jain index 0.9956; TCP BBR delivers 6726.4 kbps at
44.03 ms with 5.083 percent loss and Jain index 0.9801. With four flows the
learned policy delivers 9925.3 kbps (99.3 percent utilisation) at 23.03 ms
with zero loss and Jain index 1.0000; TCP CUBIC delivers 9811.1 kbps at
56.60 ms with 0.664 percent loss and Jain index 0.9990, TCP Reno delivers
9949.9 kbps at 56.03 ms with 0.153 percent loss and Jain index 0.9671, and TCP
BBR delivers 7012.1 kbps at 45.75 ms with 5.901 percent loss and Jain index
0.9897. The hand-coded rule delivers 9909.7 kbps at 26.30 ms with Jain index
1.0000 for three flows and 9926.4 kbps at 23.03 ms with Jain index 1.0000 for
four flows.

Table 3. Scaling results for three and four flows on the 10 Mbps, 20 ms
bottleneck with a 100-packet DropTail queue.

| Flows | Controller | Throughput (kbps) | Utilisation (percent) | Mean delay (ms) | Loss (percent) | Jain index |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | Learned policy | 9909.7 | 99.10 | 23.49 | 0.000 | 0.9923 |
| 3 | BDP rule | 9909.7 | 99.10 | 26.30 | 0.000 | 1.0000 |
| 3 | TCP Reno | 9945.6 | 99.46 | 53.62 | 0.106 | 0.9956 |
| 3 | TCP CUBIC | 9786.0 | 97.86 | 55.36 | 0.562 | 0.9907 |
| 3 | TCP BBR | 6726.4 | 67.26 | 44.03 | 5.083 | 0.9801 |
| 4 | Learned policy | 9925.3 | 99.25 | 23.03 | 0.000 | 1.0000 |
| 4 | BDP rule | 9926.4 | 99.26 | 23.03 | 0.000 | 1.0000 |
| 4 | TCP Reno | 9949.9 | 99.50 | 56.03 | 0.153 | 0.9671 |
| 4 | TCP CUBIC | 9811.1 | 98.11 | 56.60 | 0.664 | 0.9990 |
| 4 | TCP BBR | 7012.1 | 70.12 | 45.75 | 5.901 | 0.9897 |

The learned policies with the per-flow BDP target reach high utilisation, low
delay, zero loss and high fairness at three and four flows, and their total
throughput and delay are close to those of the hand-coded rule. The congestion
window traces show that the three-flow policy holds 19,202 bytes on two flows
and 16,002 bytes on the third, so one flow stops one 20 percent step below the
other two; that difference produces Jain index 0.9923 and slightly lower delay
than the rule, which holds 19,202 bytes on all three flows. For four flows all
four learned flows hold 13,335 bytes and the fairness index is 1.0000. The
two-flow model of Section 6.1 was trained with the original demonstration rule
in which both windows increase together while the first window is below 25 KB;
after retraining in the corrected environment it holds 27,650 bytes per flow
and matches the rule at 9881.9 kbps and 25.37 ms (Table 1). The three-flow and
four-flow models, which were trained with the per-agent BDP/N rule, settle at
windows of 19,202 bytes and 13,335 bytes and also stay close to the rule. The
scaling results therefore show that the training pipeline extends to more
flows when the demonstration target is scaled with N, while TCP BBR remains
the least efficient classical baseline on this shallow 100-packet buffer.

[[FIG:fig_nflows.png|Figure 7. Scaling of total throughput, mean delay and Jain fairness from two to four flows for TCP Reno, TCP CUBIC, TCP BBR, the hand-coded BDP rule and the learned policies.]]

### 6.6 Loss Observation Validation

To check the per-step loss measurement of Section 4.3, we ran the hand-coded
rule on a 10-packet DropTail queue with a 10 ms one-way bottleneck delay for
10 seconds, a configuration that forces packet drops. FlowMonitor reports a
mean loss ratio of 1.453 percent (1.168 percent for flow 0 and 1.738 percent
for flow 1). The mean per-step loss observation over the run is 1.388 percent
for agent 0 and 3.747 percent for agent 1. The measurement therefore reports
nonzero loss of the same order as FlowMonitor and preserves the ordering of the
two flows. The values are not equal because FlowMonitor divides lost packets by
transmitted packets over the whole run while the observation averages the
per-step ratio of dropped packets to dropped plus delivered packets. The
validation confirms that the loss input of the environment now responds to
packet drops and that the loss term of the reward is active. The delivered
two-flow policy was retrained with this measured loss input active during
demonstration collection and PPO refinement, so the loss term of the reward
depends on real drops during training.

### 6.7 Discussion

The learned policy in this study is a threshold controller. Its window trace
is constant after an initial ramp, and in the two-flow test it holds the same
27,650 bytes per flow as the reference rule. The delivered model was
retrained in the corrected environment with measured loss observations, and
its measured metrics on the default topology match the rule exactly. The
value of the experiment is therefore not a new congestion control algorithm. The experiment shows that a PPO policy can be trained and
evaluated end to end in ns-3 through ns3-gym, that the reward and observation
design determine the operating point, and that the hand-coded reference rule
is a strong baseline that any learned controller must beat. The result also
agrees with the design-principle study of Kiarie et al. (2025), which found
that discrete action spaces work better than continuous ones in this setting,
and with the fairness concerns raised for single-agent learned congestion
control.

Across the flow count, the result depends strongly on the reference target.
The two-flow model with the original rule reaches 98.8 percent utilisation and
matches the rule. The three-flow and four-flow models, trained with the
per-flow target BDP / N, reached 99.1 and 99.3 percent utilisation with zero
loss, 23.49 and 23.03 ms delay and fairness indices of 0.9923 and 1.0000. The
sensitivity sweep adds the opposite evidence: when the buffer, delay or
capacity moves away from the training topology, the fixed threshold does not
adapt as TCP CUBIC does. At 20 Mbps the learned policy and the rule reach 52.6
percent utilisation against 97.0 percent for TCP CUBIC, and at a 40 ms delay
they reach 66.0 and 55.1 percent against 96.0 percent for TCP CUBIC. At 5 Mbps
the learned policy stays near the rule in throughput but its mean delay rises
to 89.01 ms against 72.22 ms for the rule. The policy is therefore a threshold
controller learned for one operating point, not a generally adaptive
congestion control algorithm.

Two negative results shape the conclusion. First, the learned policy did not
improve on the rule it was cloned from. Second, fairness in self-play did not
transfer to competition with legacy TCP. Both results are reported with full
numbers because they delimit what a demonstration-initialised multi-flow RL
controller achieves on this testbed.

## 7. Threats to Validity

The evaluation uses discrete-event simulation only. The computational cost of
running the policy inside an operating system kernel was not measured, and
the policy acts every 100 ms rather than on every acknowledgement.

Execution is centralised: the policy reads the state of all flows and selects
their joint action. A decentralised deployment in which each sender applies the
policy to its own local observation was not tested.

The delivered policy was initialised by behaviour cloning from a simple
threshold rule and refined for a short PPO run that left its measured metrics
unchanged. Its performance therefore reflects the rule and the reward
calibration as much as the RL procedure. The threshold targets the fair share
of the 50 KB BDP of the default topology, and the sensitivity sweep in Section
6.3 shows how the fixed threshold behaves when the topology changes: the
policy underuses a larger BDP and overloads a smaller one.

The mixed experiments of Section 6.2 use the two-flow policy without retraining
against the legacy flow. A policy trained with a legacy competitor in the
training loop was not evaluated, and the mixed results should be read as a
zero-shot coexistence test rather than as a proposed coexistence mechanism.

The reward weights were chosen from constant-action tests and not from a
systematic search. The two-flow model reported in Section 6 was trained in the
corrected DropTail topology with the measured loss observation present in its
demonstration data and in its PPO rollouts. The three-flow and four-flow models
were also trained after the queue-disc correction. One training run was used
for each flow count, so variance across training seeds is not reported.

The protocol evaluation covers one propagation delay, capacity and buffer size
per sensitivity point and one seeding scheme. TCP BBR in ns-3 is a particular
implementation of the algorithm, and its behaviour can differ from other
implementations. The joint action space contains 5^N values (25, 125 and 625
for two, three and four flows), so the centralised joint-action representation
does not scale to large flow counts; a factorised per-flow policy or a
decentralised actor design would be needed beyond small N. The throughput term
of the reward saturates at 10 Mbps and the reward weights are fixed to the
default topology, so the reward scale does not adjust when capacity or delay
changes.

## 8. Conclusion

This paper presented a fairness-aware multi-agent RL controller for TCP
congestion control and an ns-3 evaluation that includes the hand-coded
controller reproduced by its imitation stage. On a two-flow, 10 Mbps, 20 ms
bottleneck with a 100-packet DropTail queue, the learned policy holds each
congestion window near its fair share of the BDP and delivers 9881.9 kbps at
25.37 ms against 9757.5 kbps at 51.80 ms for TCP CUBIC, with zero measured
loss and a Jain fairness index of 1.0000. The hand-coded rule reaches the same
9881.9 kbps and 25.37 ms with no measured loss, so the learned policy matches
rather than improves on it. In mixed coexistence the learned flow receives a
smaller share than a legacy Reno, CUBIC or BBR flow, and the fairness index
falls below one. With the per-flow BDP target, the same
procedure scales to three and four flows; the learned policies deliver 9909.7
and 9925.3 kbps at 23.49 and 23.03 ms with zero loss and Jain index 0.9923 and
1.0000. Under changes of buffer size, propagation delay or link capacity the
learned threshold controller is tied to its training topology and does not
match the adaptation of TCP CUBIC. The study also documented a silent ns-3
configuration failure, a default queue disc that overrides the configured
DropTail queue, and a verification protocol that detects them. Future work
should test decentralised local-observation policies, dynamic topologies,
wireless loss, and execution in an emulated or kernel environment.

## Data Availability

The simulator source files, the training scripts, the trained models, the
FlowMonitor XML files and the analysis scripts that produce the tables and
figures are available in the public repository
https://github.com/Ksschkw/CongestiQ-FYP and in the paper artifact directory
docu/paper. The experiments used Python 3.12, Stable-Baselines3 2.9.0,
Gymnasium 1.3.0, PyTorch 2.13.0, NumPy 2.4.6 and protobuf 3.20.3, with ns-3
3.36 or later and the ns3-gym branch used by the project. The commands
paper_eval.py main, mixed, seeds, sweep, losscheck and nflows reproduce the
result tables, and plot_paper_figures.py regenerates the figures.

## References

Abbasloo, S., Yen, C.-Y., & Chao, H. J. (2020). Classic meets modern: A
pragmatic learning-based congestion control for the Internet. In Proceedings of
the ACM SIGCOMM 2020 Conference (pp. 632-647).
https://doi.org/10.1145/3387514.3405892

Abedini, E., & Nickray, M. (2025). CUBIC-Learn: A reinforcement learning
approach to CUBIC congestion control. Jordanian Journal of Computers and
Information Technology, 11(4), 466-483.
https://doi.org/10.5455/jjcit.71-1748057293

Ağlamazlar, E., Eken, E., & Geçici, H. B. (2025). A deep reinforcement
learning-based TCP congestion control algorithm: Design, simulation, and
evaluation. arXiv:2508.01047. https://arxiv.org/abs/2508.01047

Allman, M., Paxson, V., & Blanton, E. (2009). TCP congestion control (RFC
5681). IETF. https://doi.org/10.17487/RFC5681

Bai, H., Li, H., Que, J., Zhang, M., Hu, Z., Xu, X., Lin, B., Huang, R., Qiu,
J., & Deng, S. (2025). Pisces: Towards adaptive and fair congestion control via
multi-agent meta-reinforcement learning. In Proceedings of the 54th
International Conference on Parallel Processing (ICPP 2025) (pp. 104-114).
https://doi.org/10.1145/3754598.3754674

Cardwell, N., Cheng, Y., Gunn, C. S., Hassas Yeganeh, S., & Jacobson, V.
(2017). BBR: Congestion-based congestion control. Communications of the ACM,
60(2), 58-66. https://doi.org/10.1145/3009824

Cardwell, N., Swett, I., & Beshay, J. (2026). BBR congestion control
(Internet-Draft draft-ietf-ccwg-bbr-07). IETF Congestion Control Working
Group. https://datatracker.ietf.org/doc/draft-ietf-ccwg-bbr/

Chae, H., Lim, W., Noh, G., & Kim, E. (2026). Pacemaker congestion control:
Ceiling-normalized reinforcement learning for TCP. IEEE Access, 14,
43891-43906. https://doi.org/10.1109/ACCESS.2026.3675371

Dong, M., Meng, T., Zarchy, D., Arslan, E., Gilad, Y., Godfrey, B., &
Schapira, M. (2018). PCC Vivace: Online-learning congestion control. In
Proceedings of the 15th USENIX Symposium on Networked Systems Design and
Implementation (NSDI 2018) (pp. 343-356).
https://www.usenix.org/conference/nsdi18/presentation/dong

Duke, M., & Fairhurst, G. (2025). Specifying new congestion control algorithms
(RFC 9743 / BCP 133). IETF. https://doi.org/10.17487/RFC9743

Emara, S., Wang, F., Li, B., & Zeyl, T. (2022). Pareto: Fair congestion control
with online reinforcement learning. IEEE Transactions on Network Science and
Engineering, 9(5), 3731-3748. https://doi.org/10.1109/TNSE.2022.3185253

Gawłowicz, P., & Zubow, A. (2019). ns-3 meets OpenAI Gym: The playground for
machine learning in networking research. In Proceedings of the 22nd
International ACM Conference on Modeling, Analysis and Simulation of Wireless
and Mobile Systems (MSWiM 2019) (pp. 113-120).
https://doi.org/10.1145/3345768.3355908

Giacomoni, L., Benny, B., & Parisis, G. (2024). RayNet: A simulation platform
for developing reinforcement learning-driven network protocols. ACM
Transactions on Modeling and Computer Simulation, 34(3), 1-25.
https://doi.org/10.1145/3653975

Giacomoni, L., & Parisis, G. (2024). Reinforcement learning-based congestion
control: A systematic evaluation of fairness, efficiency and responsiveness.
In Proceedings of IEEE INFOCOM 2024 (pp. 1451-1460).
https://doi.org/10.1109/INFOCOM52122.2024.10621288

Gupta, J. K., Egorov, M., & Kochenderfer, M. (2017). Cooperative multi-agent
control using deep reinforcement learning. In Autonomous Agents and Multiagent
Systems Workshops (AAMAS 2017), Lecture Notes in Computer Science 10642 (pp.
66-83). Springer. https://doi.org/10.1007/978-3-319-71682-4_5

Ha, S., Rhee, I., & Xu, L. (2008). CUBIC: A new TCP-friendly high-speed TCP
variant. ACM SIGOPS Operating Systems Review, 42(5), 64-74.
https://doi.org/10.1145/1400097.1400105

Henderson, T. R., Lacage, M., Riley, G. F., Dowell, C., & Kopena, J. (2008).
Network simulations with the ns-3 simulator. In Proceedings of ACM SIGCOMM
2008 (demonstration) (p. 527).
https://conferences.sigcomm.org/sigcomm/2008/papers/p527-hendersonA.pdf

Hester, T., Vecerik, M., Pietquin, O., Lanctot, M., Schaul, T., Piot, B.,
Horgan, D., Quan, J., Sendonaris, A., Osband, I., Dulac-Arnold, G., Agapiou,
J., Leibo, J. Z., & Gruslys, A. (2018). Deep Q-learning from demonstrations. In
Proceedings of the AAAI Conference on Artificial Intelligence, 32(1),
3223-3230. https://doi.org/10.1609/aaai.v32i1.11757

Ho, J., & Ermon, S. (2016). Generative adversarial imitation learning. In
Advances in Neural Information Processing Systems 29 (NeurIPS 2016) (pp.
4565-4573).
https://proceedings.neurips.cc/paper/2016/hash/cc7e2b878868cbae992d1fb743995d8f-Abstract.html

Jacobson, V. (1988). Congestion avoidance and control. ACM SIGCOMM Computer
Communication Review, 18(4), 314-329.
https://doi.org/10.1145/52325.52356

Jain, R., Chiu, D.-M., & Hawe, W. (1984). A quantitative measure of fairness
and discrimination for resource allocation in shared computer systems (DEC
Research Report TR-301). Digital Equipment Corporation.
http://www.cse.wustl.edu/~jain/papers/fairness.htm

Jay, N., Rotman, N. H., Godfrey, B., Schapira, M., & Tamar, A. (2019). A deep
reinforcement learning perspective on Internet congestion control. In
Proceedings of the 36th International Conference on Machine Learning (ICML
2019), PMLR 97 (pp. 3050-3059).
https://proceedings.mlr.press/v97/jay19a.html

Kiarie, L. K., Derakhshani, M., & Kyriakopoulos, K. G. (2025). Design
principles for reinforcement learning in congestion control environments. IEEE
Access, 13, 85217-85230. https://doi.org/10.1109/ACCESS.2025.3569093

Liao, X., Tian, H., Zeng, C., Wan, X., & Chen, K. (2024). Astraea: Towards fair
and efficient learning-based congestion control. In Proceedings of the 19th
European Conference on Computer Systems (EuroSys 2024) (pp. 99-114).
https://doi.org/10.1145/3627703.3650069

Lowe, R., Wu, Y., Tamar, A., Harb, J., Abbeel, P., & Mordatch, I. (2017).
Multi-agent actor-critic for mixed cooperative-competitive environments. In
Advances in Neural Information Processing Systems 30 (NeurIPS 2017) (pp.
6379-6390).
https://proceedings.neurips.cc/paper/2017/hash/68a9750337a418a86fe06c1991a1d64c-Abstract.html

Mahajan, S., Srideviponmalar, P., Harikrishnan, R., & Kotecha, K. (2025).
Reinforcement learning based congestion control technique for wireless mesh
networks. International Journal of Networked and Distributed Computing, 13(1),
Article 20. https://doi.org/10.1007/s44227-025-00061-4

Peng, Z., Zhan, W., Han, M., Chen, X., & Chen, X. (2025). MACC: Multi-agent
reinforcement learning for scalable and fair network congestion control. In
Proceedings of IEEE BigDataSE 2025 (pp. 20-27).
https://doi.org/10.1109/BigDataSE66491.2025.00011

Rajeswaran, A., Kumar, V., Gupta, A., Vezzani, G., Schulman, J., Todorov, E.,
& Levine, S. (2018). Learning complex dexterous manipulation with deep
reinforcement learning and demonstrations. In Proceedings of Robotics: Science
and Systems (RSS 2018). https://doi.org/10.15607/RSS.2018.XIV.049

Raffin, A., Hill, A., Gleave, A., Kanervisto, A., Ernestus, M., & Dormann, N.
(2021). Stable-Baselines3: Reliable reinforcement learning implementations.
Journal of Machine Learning Research, 22(268), 1-8.
https://jmlr.org/papers/v22/20-1364.html

Rashid, T., Samvelyan, M., Schroeder de Witt, C., Farquhar, G., Foerster, J.,
& Whiteson, S. (2018). QMIX: Monotonic value function factorisation for deep
multi-agent reinforcement learning. In Proceedings of the 35th International
Conference on Machine Learning (ICML 2018), PMLR 80 (pp. 4295-4304).
https://proceedings.mlr.press/v80/rashid18a.html

Riley, G. F., & Henderson, T. R. (2010). The ns-3 network simulator. In K.
Wehrle, M. Güneş, & J. Gross (Eds.), Modeling and tools for network simulation
(pp. 15-34). Springer. https://doi.org/10.1007/978-3-642-12331-3_2

Ross, S., Gordon, G. J., & Bagnell, D. (2011). A reduction of imitation
learning and structured prediction to no-regret online learning. In
Proceedings of the 14th International Conference on Artificial Intelligence and
Statistics (AISTATS 2011), PMLR 15 (pp. 627-635).
http://proceedings.mlr.press/v15/ross11a/ross11a.pdf

Sarpkaya, F. B., Srivastava, A., Fund, F., & Panwar, S. S. (2025). BBR's
sharing behavior with CUBIC and Reno. In IFIP Networking Conference 2025.
arXiv:2505.07741. https://arxiv.org/abs/2505.07741

Schulman, J., Wolski, F., Dhariwal, P., Radford, A., & Klimov, O. (2017).
Proximal policy optimization algorithms. arXiv:1707.06347.
https://arxiv.org/abs/1707.06347

Seo, S.-J., & Cho, Y.-Z. (2024). Performance evaluation of DQN-based
congestion control algorithm for TCP. The Journal of Korean Institute of
Communications and Information Sciences, 49(4), 567-580.
https://doi.org/10.7840/kics.2024.49.4.567

Sunehag, P., Lever, G., Gruslys, A., Czarnecki, W. M., Zambaldi, V.,
Jaderberg, M., Lanctot, M., Sonnerat, N., Leibo, J. Z., Tuyls, K., & Graepel,
T. (2018). Value-decomposition networks for cooperative multi-agent learning
based on team reward. In Proceedings of the 17th International Conference on
Autonomous Agents and MultiAgent Systems (AAMAS 2018) (pp. 2085-2087).
https://arxiv.org/abs/1706.05296

Tian, H., Liao, X., Sun, D., Zeng, C., Jin, Y., Zhang, J., Wan, X., Wang, Z.,
Wang, Y., & Chen, K. (2025). Achieving fairness generalizability for
learning-based congestion control with Jury. In Proceedings of the 20th
European Conference on Computer Systems (EuroSys 2025) (pp. 413-427).
https://doi.org/10.1145/3689031.3696065

Tian, H., Liao, X., Zeng, C., Sun, D., Zhang, J., & Chen, K. (2024). Efficient
DRL-based congestion control with ultra-low overhead. IEEE/ACM Transactions on
Networking, 32(3), 1888-1903. https://doi.org/10.1109/TNET.2023.3330737

Tian, H., Liao, X., et al. (2026). Towards fair and efficient congestion
control through multi-agent deep reinforcement learning. IEEE Transactions on
Networking, 34, 2966-2980. https://doi.org/10.1109/TON.2026.3653773

Towers, M., Kwiatkowski, A., Terry, J., Balis, J. U., De Cola, G., Deleu, T.,
Goulão, M., Kallinteris, A., Krimmel, M., KG, A., Perez-Vicente, R., Pierré,
A., Schulhoff, S., Tai, J. J., Tan, H., & Younis, O. G. (2024). Gymnasium: A
standard interface for reinforcement learning environments. arXiv:2407.17032.
https://arxiv.org/abs/2407.17032

Ware, R., Mukerjee, M. K., Seshan, S., & Sherry, J. (2019). Modeling BBR's
interactions with loss-based congestion control. In Proceedings of the Internet
Measurement Conference (IMC 2019) (pp. 137-143).
https://doi.org/10.1145/3355369.3355604

Xiao, K., Mao, S., & Tugnait, J. K. (2019). TCP-Drinc: Smart congestion
control based on deep reinforcement learning. IEEE Access, 7, 11892-11904.
https://doi.org/10.1109/ACCESS.2019.2892046

Xu, L., Ha, S., Rhee, I., Goel, V., & Eggert, L. (Ed.). (2023). CUBIC for fast
and long-distance networks (RFC 9438). IETF. https://doi.org/10.17487/RFC9438

Yan, F. Y., Ma, J., Hill, G. D., Raghavan, D., Wahby, R. S., Levis, P., &
Winstein, K. (2018). Pantheon: The training ground for Internet
congestion-control research. In Proceedings of the 2018 USENIX Annual
Technical Conference (USENIX ATC 2018) (pp. 731-743).
https://www.usenix.org/conference/atc18/presentation/yan-francis

Yu, C., Velu, A., Vinitsky, E., Gao, J., Wang, Y., Bayen, A., & Wu, Y. (2022).
The surprising effectiveness of PPO in cooperative multi-agent games. In
Advances in Neural Information Processing Systems 35 (NeurIPS 2022 Datasets
and Benchmarks Track).
https://proceedings.neurips.cc/paper_files/paper/2022/hash/9c1535a02f0ce079433344e14d910597-Abstract-Datasets_and_Benchmarks.html

Yue, M., Luo, K., Yan, S., & Wu, Z. (2025). Research on BBR fairness in
multiple scenarios. In Proceedings of BDICN 2025 (pp. 662-668).
https://doi.org/10.1145/3727353.3727460
