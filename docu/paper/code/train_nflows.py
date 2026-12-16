#!/usr/bin/env python3
"""
train_nflows.py

Train the same shared joint-action PPO policy used in the two-flow paper
experiment for N flows (3 and 4 flows in the paper). The procedure matches the
two-flow policy: collect demonstrations from a BDP-threshold reference
controller, behaviour-clone the policy head on those demonstrations, then
refine with PPO at a low learning rate.

The per-flow target of the reference controller is the fair share of the path
bandwidth-delay product: 50,000 bytes / N for the default 10 Mbps, 40 ms RTT
path.

Usage:
    venv/bin/python rl_agent/train_nflows.py --n-agents 3
    venv/bin/python rl_agent/train_nflows.py --n-agents 4
"""

import argparse
import os
import sys
import warnings

import numpy as np
import torch
import torch.nn.functional as F

warnings.filterwarnings("ignore")

REPO = "/home/ksschkw/Projects/fyp"
SIM_DIR = os.path.join(REPO, "ns-3-dev/contrib/ns3-gym/examples/marl-multi-tcp")
RESULT_DIR = os.path.join(REPO, "docu/paper/results/nflows")
sys.path.insert(0, os.path.join(REPO, "rl_agent"))

os.makedirs(RESULT_DIR, exist_ok=True)
os.chdir(SIM_DIR)

from stable_baselines3 import PPO  # noqa: E402
from marl_multi_env import MarlMultiEnv  # noqa: E402

BASE_BDP_BYTES = 50000.0


def reference_action(raw, n_agents, target):
    """Each agent raises its window by 20 percent while below target, else holds."""
    joint = 0
    for i in range(n_agents):
        if float(raw[4 * i]) < target:
            joint += 3 * (5 ** i)
    return joint


def collect_demos(n_agents, target, episodes, duration, seed, explore_steps, rng):
    env = MarlMultiEnv(port=0, stepTime=0.1, startSim=True, simSeed=seed,
                       debug=False,
                       simArgs={"--nAgents": n_agents, "--flowmon": 0,
                                "--duration": duration})
    obs_list = []
    act_list = []
    cwnd_list = []
    n_actions = 5 ** n_agents
    for ep in range(episodes):
        obs, _ = env.reset()
        done = False
        step = 0
        while not done:
            raw = env.last_raw_obs
            label = reference_action(raw, n_agents, target)
            obs_list.append(np.asarray(obs, dtype=np.float32).copy())
            act_list.append(label)
            cwnd_list.append([float(raw[4 * i]) for i in range(n_agents)])
            if step < explore_steps:
                action = int(rng.integers(0, n_actions))
            else:
                action = label
            obs, _reward, terminated, truncated, _ = env.step(action)
            done = terminated or truncated
            step += 1
        print("  demo episode %d finished" % (ep + 1))
    env.close()
    cwnd_arr = np.asarray(cwnd_list)
    print("  cwnd per-agent min/max: %s / %s"
          % (np.round(cwnd_arr.min(axis=0), 0).tolist(),
             np.round(cwnd_arr.max(axis=0), 0).tolist()))
    obs_arr = np.asarray(obs_list, dtype=np.float32)
    act_arr = np.asarray(act_list, dtype=np.int64)
    return obs_arr, act_arr


def behaviour_clone(model, obs, acts, n_agents, steps, batch_size=256, lr=1e-2):
    obs_t = torch.as_tensor(obs, dtype=torch.float32)
    act_t = torch.as_tensor(acts, dtype=torch.long)
    optimizer = torch.optim.Adam(model.policy.parameters(), lr=lr)
    n_actions = 5 ** n_agents

    active_idx = np.where(acts != 0)[0]
    hold_idx = np.where(acts == 0)[0]
    print("  demonstration split: %d active, %d hold"
          % (len(active_idx), len(hold_idx)))
    losses = []
    for step in range(steps):
        n_act = batch_size // 2 if len(active_idx) else 0
        n_hold = batch_size - n_act
        parts = []
        if n_act:
            parts.append(rng_choice(active_idx, n_act))
        if n_hold and len(hold_idx):
            parts.append(rng_choice(hold_idx, n_hold))
        idx = torch.as_tensor(np.concatenate(parts), dtype=torch.long)
        features = model.policy.extract_features(obs_t[idx])
        latent_pi, _ = model.policy.mlp_extractor(features)
        logits = model.policy.action_net(latent_pi)
        loss = F.cross_entropy(logits, act_t[idx])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
        if (step + 1) % 500 == 0:
            print("  BC step %5d  mean loss (last 500) %.4f"
                  % (step + 1, np.mean(losses[-500:])))

    with torch.no_grad():
        features = model.policy.extract_features(obs_t)
        latent_pi, _ = model.policy.mlp_extractor(features)
        logits = model.policy.action_net(latent_pi)
        pred = logits.argmax(dim=1).numpy()
    overall = float((pred == acts).mean())
    # Digit-level agreement: compare each agent's action digit separately.
    p = np.asarray(pred).copy()
    a = np.asarray(acts).copy()
    digit_ok = 0
    digit_total = 0
    for _ in range(n_agents):
        digit_ok += int(((p % 5) == (a % 5)).sum())
        digit_total += len(a)
        p = p // 5
        a = a // 5
    digit_acc = float(digit_ok) / float(digit_total)
    print("  BC accuracy: joint %.3f, per-agent digit %.4f" % (overall, digit_acc))
    return overall, digit_acc


def rng_choice(pool, n):
    return np.random.choice(pool, size=n, replace=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-agents", type=int, required=True)
    ap.add_argument("--target-bytes", type=float, default=None)
    ap.add_argument("--demo-episodes", type=int, default=6)
    ap.add_argument("--explore-steps", type=int, default=180)
    ap.add_argument("--demo-duration", type=float, default=60.0)
    ap.add_argument("--bc-steps", type=int, default=4000)
    ap.add_argument("--finetune-steps", type=int, default=3000)
    ap.add_argument("--train-duration", type=float, default=60.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    n = args.n_agents
    target = args.target_bytes if args.target_bytes else BASE_BDP_BYTES / n
    out_name = args.out or ("ppo_marl_n%d" % n)
    demo_path = os.path.join(RESULT_DIR, "bc_demos_n%d.npz" % n)
    print("N=%d, per-flow target %.0f bytes, model %s" % (n, target, out_name))

    if os.path.exists(demo_path) and os.environ.get("REUSE_DEMOS", "1") == "1":
        print("reusing demonstrations", demo_path)
        data = np.load(demo_path)
        obs, acts = data["obs"], data["actions"]
    else:
        rng = np.random.default_rng(args.seed)
        obs, acts = collect_demos(n, target, args.demo_episodes,
                                  args.demo_duration, args.seed,
                                  args.explore_steps, rng)
        np.savez(demo_path, obs=obs, actions=acts)
        print("saved demonstrations to", demo_path)
    print("dataset: %d transitions" % len(acts))

    env = MarlMultiEnv(port=0, stepTime=0.1, startSim=True, simSeed=args.seed,
                       debug=False,
                       simArgs={"--nAgents": n, "--flowmon": 0,
                                "--duration": args.train_duration})
    model = PPO("MlpPolicy", env, verbose=0, learning_rate=3e-4,
                n_steps=2048, batch_size=128, n_epochs=10, gamma=0.99,
                ent_coef=0.01)
    behaviour_clone(model, obs, acts, n, args.bc_steps)
    model.save(out_name + "_bc")
    print("saved behaviour-cloned model", out_name + "_bc.zip")

    if args.finetune_steps > 0:
        print("PPO refinement for %d steps" % args.finetune_steps)
        model.learn(total_timesteps=args.finetune_steps, reset_num_timesteps=True)
        model.save(out_name)
        print("saved refined model", out_name + ".zip")
    env.close()


if __name__ == "__main__":
    main()
