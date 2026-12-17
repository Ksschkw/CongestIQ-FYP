#!/usr/bin/env python3
"""
retrain_twoflow_corrected.py

Retrain the two-flow policy on the corrected DropTail topology with the
measured loss observation active during training.

The delivered two-flow model in the original report was trained before the
default FqCoDel queue disc was disabled and with a zero loss placeholder. This
script repeats the same procedure (collect demonstrations from the BDP
threshold rule, behaviour-clone the policy head, refine with PPO) in the
corrected environment. A subset of demonstration episodes uses a small queue
so that states with nonzero measured loss are present in the imitation data.

Usage:
    venv/bin/python rl_agent/retrain_twoflow_corrected.py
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
RL_DIR = os.path.join(REPO, "rl_agent")
RESULT_DIR = os.path.join(REPO, "docu/paper/results/retrain")

os.makedirs(RESULT_DIR, exist_ok=True)
sys.path.insert(0, RL_DIR)
os.chdir(SIM_DIR)

from stable_baselines3 import PPO  # noqa: E402
from marl_multi_env import MarlMultiEnv  # noqa: E402

INCREASE_BOTH = 18
HOLD_BOTH = 0
TARGET_CWND_BYTES = 25000


def reference_action(raw):
    return INCREASE_BOTH if float(raw[0]) < TARGET_CWND_BYTES else HOLD_BOTH


def collect_demonstrations(args, rng):
    obs_list = []
    act_list = []
    cwnd_list = []
    loss_list = []
    ep_idx = 0
    episodes = ([("100p", args.default_episodes)] +
                [("15p", args.lossy_episodes)])
    for queue_size, count in episodes:
        for _ in range(count):
            env = MarlMultiEnv(port=0, stepTime=0.1, startSim=True,
                               simSeed=args.seed, debug=False,
                               simArgs={"--flowmon": 0,
                                        "--queueSize": queue_size})
            obs, _ = env.reset()
            done = False
            step = 0
            max_loss = 0.0
            while not done:
                raw = env.last_raw_obs
                label = reference_action(raw)
                obs_list.append(np.asarray(obs, dtype=np.float32).copy())
                act_list.append(label)
                cwnd_list.append(float(raw[0]))
                loss_list.append(float(raw[2]))
                max_loss = max(max_loss, float(raw[2]))
                if step < args.explore_steps:
                    action = int(rng.integers(0, 25))
                else:
                    action = label
                obs, _rew, term, trunc, _info = env.step(action)
                done = term or trunc
                step += 1
            env.close()
            ep_idx += 1
            print("  demo episode %d (%s) max loss obs %.4f"
                  % (ep_idx, queue_size, max_loss))
    obs_arr = np.asarray(obs_list, dtype=np.float32)
    act_arr = np.asarray(act_list, dtype=np.int64)
    cwnd_arr = np.asarray(cwnd_list)
    loss_arr = np.asarray(loss_list)
    print("  cwnd coverage: min %.0f, median %.0f, max %.0f"
          % (cwnd_arr.min(), np.median(cwnd_arr), cwnd_arr.max()))
    print("  loss obs coverage: nonzero %d of %d, max %.4f"
          % (int((loss_arr > 0).sum()), len(loss_arr), loss_arr.max()))
    np.savez(os.path.join(RESULT_DIR, "bc_demos_v5.npz"),
             obs=obs_arr, actions=act_arr, cwnd=cwnd_arr, loss=loss_arr)
    return obs_arr, act_arr


def behaviour_clone(model, obs, acts, steps, batch_size=128, lr=1e-2):
    obs_t = torch.as_tensor(obs, dtype=torch.float32)
    act_t = torch.as_tensor(acts, dtype=torch.long)
    optimizer = torch.optim.Adam(model.policy.parameters(), lr=lr)
    inc_idx = np.where(acts == INCREASE_BOTH)[0]
    hold_idx = np.where(acts != INCREASE_BOTH)[0]
    print("  demonstration split: %d increase, %d hold"
          % (len(inc_idx), len(hold_idx)))
    losses = []
    for step in range(steps):
        n_inc = batch_size // 2
        n_hold = batch_size - n_inc
        inc_batch = np.random.choice(inc_idx, size=n_inc, replace=True)
        hold_batch = np.random.choice(hold_idx, size=n_hold, replace=True)
        idx = torch.as_tensor(np.concatenate([inc_batch, hold_batch]),
                              dtype=torch.long)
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
        pred = model.policy.action_net(latent_pi).argmax(dim=1).numpy()
    inc_acc = (float((pred[inc_idx] == acts[inc_idx]).mean())
               if len(inc_idx) else 0.0)
    overall = float((pred == acts).mean())
    print("  BC accuracy: overall %.3f, increase transitions %.3f"
          % (overall, inc_acc))
    return overall, inc_acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--default-episodes", type=int, default=6)
    ap.add_argument("--lossy-episodes", type=int, default=4)
    ap.add_argument("--explore-steps", type=int, default=220)
    ap.add_argument("--bc-steps", type=int, default=3000)
    ap.add_argument("--finetune-steps", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)

    demo_path = os.path.join(RESULT_DIR, "bc_demos_v5.npz")
    if os.path.exists(demo_path) and os.environ.get("REUSE_DEMOS", "1") == "1":
        print("reusing demonstrations", demo_path)
        data = np.load(demo_path)
        obs, acts = data["obs"], data["actions"]
    else:
        print("collecting demonstrations in the corrected environment")
        obs, acts = collect_demonstrations(args, rng)
    print("dataset: %d transitions" % len(acts))

    env = MarlMultiEnv(port=0, stepTime=0.1, startSim=True, simSeed=args.seed,
                       debug=False, simArgs={"--flowmon": 0})
    model = PPO("MlpPolicy", env, verbose=0, ent_coef=0.02,
                tensorboard_log=None)
    behaviour_clone(model, obs, acts, args.bc_steps)
    model.save("ppo_marl_twoflow_v5_bc")
    print("saved behaviour-cloned model ppo_marl_twoflow_v5_bc.zip")

    if args.finetune_steps > 0:
        model.learning_rate = 5e-5
        model.ent_coef = 0.002
        print("PPO refinement for %d steps with measured loss observations"
              % args.finetune_steps)
        model.learn(total_timesteps=args.finetune_steps,
                    reset_num_timesteps=True)
        model.save("ppo_marl_twoflow_v5")
        print("saved refined model ppo_marl_twoflow_v5.zip")
    env.close()


if __name__ == "__main__":
    main()
