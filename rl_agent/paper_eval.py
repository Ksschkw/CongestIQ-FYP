#!/usr/bin/env python3
"""
paper_eval.py

Evaluation harness for the journal-paper experiments. It extends the M5
evaluation with the scenarios needed to close the evidence gaps:

  main      - two-flow comparison (Reno, CUBIC, BBR, learned policy, BDP rule)
  seeds     - repeated runs with start-time jitter for variance estimates
  mixed     - one learned or rule-controlled flow against a legacy TCP flow
  sweep     - buffer size, propagation delay and link capacity sensitivity
  nflows    - learned N-flow models against N-flow baselines
  losscheck - validation of the per-step loss observation

All FlowMonitor XML parsing goes through one function so every table uses the
same metric definitions. Results are written under docu/paper/results/.

Usage:
    venv/bin/python rl_agent/paper_eval.py main
    venv/bin/python rl_agent/paper_eval.py seeds --seeds 1 2 3 4 5 --jitter 0.2
    venv/bin/python rl_agent/paper_eval.py mixed
    venv/bin/python rl_agent/paper_eval.py sweep
    venv/bin/python rl_agent/paper_eval.py losscheck
"""

import argparse
import csv
import json
import os
import subprocess
import sys

import numpy as np
import xml.etree.ElementTree as ET

REPO = "/home/ksschkw/Projects/fyp"
NS3_DIR = os.path.join(REPO, "ns-3-dev")
SIM_DIR = os.path.join(NS3_DIR, "contrib/ns3-gym/examples/marl-multi-tcp")
RL_DIR = os.path.join(REPO, "rl_agent")
OUT_DIR = os.path.join(REPO, "docu/paper/results")

MODEL_2 = os.path.join(SIM_DIR, "ppo_marl_twoflow_v5.zip")

sys.path.insert(0, RL_DIR)

LINK_KBPS = 10000.0          # default 10 Mbps bottleneck
BASE_TARGET_BYTES = 50000    # BDP of the default path: 10 Mbps * 40 ms RTT
RULE_TARGET_2 = 25000        # per-flow target of the reference controller

BASELINE_VARIANTS = {
    "Reno": "TcpNewReno",
    "CUBIC": "TcpCubic",
    "BBR": "TcpBbr",
}

DEFAULTS = {
    "duration": 60.0,
    "bottleneckRate": "10Mbps",
    "bottleneckDelay": "20ms",
    "queueSize": "100p",
    "accessRate": "100Mbps",
    "accessDelay": "1ms",
    "jitter": 0.0,
}


# ----------------------------------------------------------------------------
# FlowMonitor parsing
# ----------------------------------------------------------------------------
def _ns_attr(value):
    if value is None:
        return 0.0
    return float(str(value).replace("+", "").replace("ns", ""))


def parse_flowmon(path, n_flows=2):
    """Return one metric dict per data flow in an ns-3 FlowMonitor XML.

    The classifier maps flowId to the destination port. Data flows end at the
    sink ports 50000, 50001, ...; acknowledgment flows use ephemeral ports and
    are discarded. When every sink port is distinct, the result is ordered by
    port, which matches sender/agent index. Otherwise it is ordered by
    transmitted bytes.
    """
    root = ET.parse(path).getroot()
    classifier = {}
    for fe in root.findall(".//Ipv4FlowClassifier/Flow"):
        classifier[fe.get("flowId")] = {
            "destPort": int(fe.get("destinationPort")),
            "sourceAddress": fe.get("sourceAddress"),
            "destinationAddress": fe.get("destinationAddress"),
        }

    data_ports = {50000 + i for i in range(n_flows)}
    flows = []
    for fe in root.findall("./FlowStats/Flow"):
        fid = fe.get("flowId")
        cls = classifier.get(fid)
        if cls is not None and cls["destPort"] not in data_ports:
            continue
        txb = int(fe.get("txBytes") or 0)
        rxb = int(fe.get("rxBytes") or 0)
        txp = int(fe.get("txPackets") or 0)
        lost = int(fe.get("lostPackets") or 0)

        t0 = _ns_attr(fe.get("timeFirstTxPacket"))
        t1 = _ns_attr(fe.get("timeLastRxPacket"))
        dur = max(t1 - t0, 1.0) / 1e9
        rxp = max(txp - lost, 0)
        throughput_kbps = (rxb * 8) / dur / 1000.0
        delay_ms = (_ns_attr(fe.get("delaySum")) / (rxp * 1e6)) if rxp > 0 else 0.0
        loss_ratio = (lost / txp) if txp > 0 else 0.0

        flows.append({
            "flowId": fid,
            "dest_port": cls["destPort"] if cls else None,
            "sourceAddress": cls["sourceAddress"] if cls else None,
            "txBytes": txb,
            "rxBytes": rxb,
            "txPackets": txp,
            "lostPackets": lost,
            "throughput_kbps": throughput_kbps,
            "mean_delay_ms": delay_ms,
            "loss_ratio": loss_ratio,
        })

    ports = [f["dest_port"] for f in flows]
    if None not in ports and len(set(ports)) == len(ports):
        flows.sort(key=lambda f: f["dest_port"])
    else:
        flows.sort(key=lambda f: f["txBytes"], reverse=True)
    return flows


def jain(values):
    values = np.asarray([v for v in values if v > 0], dtype=np.float64)
    if values.size == 0:
        return 0.0
    return float((values.sum() ** 2) / (values.size * (values ** 2).sum()))


def summarise(label, flows, link_kbps=LINK_KBPS):
    n = len(flows)
    thr = [f["throughput_kbps"] for f in flows]
    row = {
        "scenario": label,
        "n_flows": n,
        "total_throughput_kbps": float(np.sum(thr)),
        "utilisation_pct": float(np.sum(thr) / link_kbps * 100.0),
        "mean_delay_ms": float(np.mean([f["mean_delay_ms"] for f in flows])) if n else 0.0,
        "loss_pct": float(np.mean([f["loss_ratio"] for f in flows]) * 100.0) if n else 0.0,
        "jain_fairness": jain(thr),
        "per_flow_throughput_kbps": [round(t, 1) for t in thr],
        "per_flow_delay_ms": [round(f["mean_delay_ms"], 2) for f in flows],
        "per_flow_loss_pct": [round(f["loss_ratio"] * 100.0, 4) for f in flows],
    }
    return row


# ----------------------------------------------------------------------------
# Simulation launch helpers
# ----------------------------------------------------------------------------
def _opts(overrides=None):
    opts = dict(DEFAULTS)
    if overrides:
        opts.update({k: v for k, v in overrides.items() if v is not None})
    return opts


def _marl_sim_args(opts, legacy_index=-1, legacy_type="TcpCubic",
                   flowmon_file=None, n_agents=None, extra=None):
    args = {
        "--duration": str(opts["duration"]),
        "--bottleneckRate": str(opts["bottleneckRate"]),
        "--bottleneckDelay": str(opts["bottleneckDelay"]),
        "--queueSize": str(opts["queueSize"]),
        "--accessRate": str(opts["accessRate"]),
        "--accessDelay": str(opts["accessDelay"]),
        "--jitter": str(opts["jitter"]),
    }
    if flowmon_file is not None:
        args["--flowmonFile"] = str(flowmon_file)
    if legacy_index is not None and int(legacy_index) >= 0:
        args["--legacyIndex"] = str(int(legacy_index))
        args["--legacyType"] = str(legacy_type)
    if n_agents is not None:
        args["--nAgents"] = str(int(n_agents))
    if extra:
        args.update(extra)
    return args


def _baseline_sim_args(opts, tcp, n_flows, flowmon_file, seed):
    return {
        "--tcp": tcp,
        "--nFlows": str(n_flows),
        "--duration": opts["duration"],
        "--bottleneckRate": opts["bottleneckRate"],
        "--bottleneckDelay": opts["bottleneckDelay"],
        "--queueSize": opts["queueSize"],
        "--accessRate": opts["accessRate"],
        "--accessDelay": opts["accessDelay"],
        "--jitter": opts["jitter"],
        "--simSeed": str(seed),
        "--flowmonFile": str(flowmon_file),
    }


def run_baseline(tcp, opts=None, n_flows=2, seed=1, flowmon_file=None,
                 n_agents_label=None):
    opts = _opts(opts)
    if flowmon_file is None:
        flowmon_file = os.path.join(OUT_DIR, "tmp_baseline_%s.flowmon" % tcp)
    os.makedirs(os.path.dirname(flowmon_file), exist_ok=True)
    args = _baseline_sim_args(opts, tcp, n_flows, flowmon_file, seed)
    flags = " ".join("%s=%s" % (k, v) for k, v in args.items())
    cmd = "two-flow-baseline " + flags
    proc = subprocess.run([os.path.join(NS3_DIR, "ns3"), "run", cmd],
                          cwd=NS3_DIR, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout[-4000:])
        print(proc.stderr[-4000:])
        raise RuntimeError("two-flow-baseline failed for %s" % tcp)
    flows = parse_flowmon(flowmon_file, n_flows=n_flows)
    return summarise(n_agents_label or tcp, flows, link_kbps=_link_kbps(opts))


def _link_kbps(opts):
    """Bottleneck rate in kbps from strings such as '10Mbps' or '500kbps'."""
    s = str(opts["bottleneckRate"]).strip()
    if s.endswith("bps"):
        s = s[:-3]
    mult = 1.0
    if s.endswith("G"):
        mult = 1e6
        s = s[:-1]
    elif s.endswith("M"):
        mult = 1e3
        s = s[:-1]
    elif s.endswith("k"):
        mult = 1.0
        s = s[:-1]
    return float(s) * mult


def _make_env(sim_args, seed):
    from marl_multi_env import MarlMultiEnv
    os.chdir(SIM_DIR)
    return MarlMultiEnv(port=0, stepTime=0.1, startSim=True, simSeed=seed,
                        debug=False, simArgs=sim_args)


def run_env_episode(step_fn, opts=None, seed=1, legacy_index=-1,
                    legacy_type="TcpCubic", flowmon_file=None,
                    n_agents=None, extra_args=None, trace_path=None,
                    raw_trace_path=None):
    """Run one episode through MarlMultiEnv and parse its FlowMonitor file.

    step_fn(obs, raw_obs, step) returns the joint integer action.
    Returns (summary_row, info_dict).
    """
    opts = _opts(opts)
    if flowmon_file is None:
        flowmon_file = os.path.join(OUT_DIR, "tmp_env.flowmon")
    os.makedirs(os.path.dirname(flowmon_file), exist_ok=True)
    sim_args = _marl_sim_args(opts, legacy_index=legacy_index,
                              legacy_type=legacy_type,
                              flowmon_file=flowmon_file,
                              n_agents=n_agents, extra=extra_args)

    env = _make_env(sim_args, seed)
    obs, _ = env.reset()
    n_a = int(env.n_agents)
    trace_rows = []
    raw_rows = []
    total_reward = 0.0
    step = 0
    done = False
    while not done:
        raw = np.asarray(env.last_raw_obs, dtype=np.float64).copy()
        action = int(step_fn(obs, raw, step))
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        total_reward += float(reward)
        if trace_path is not None:
            trace_rows.append([step * 0.1] + [float(raw[4 * i]) for i in range(n_a)])
        if raw_trace_path is not None:
            raw_rows.append([step * 0.1] + list(raw))
        step += 1
    env.close()

    flows = parse_flowmon(flowmon_file, n_flows=n_a)
    row = summarise("episode", flows, link_kbps=_link_kbps(opts))
    row["episode_reward"] = round(total_reward, 2)
    row["steps"] = step

    if trace_path is not None:
        os.makedirs(os.path.dirname(trace_path), exist_ok=True)
        with open(trace_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time_s"] + ["cwnd_agent%d_bytes" % i for i in range(n_a)])
            w.writerows(trace_rows)
    if raw_trace_path is not None:
        os.makedirs(os.path.dirname(raw_trace_path), exist_ok=True)
        header = ["time_s"]
        for i in range(n_a):
            header += ["agent%d_cwnd" % i, "agent%d_srtt_ms" % i,
                       "agent%d_loss" % i, "agent%d_throughput_bps" % i]
        with open(raw_trace_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(raw_rows)
    return row, {"n_agents": n_a, "step": step}


# ----------------------------------------------------------------------------
# Policies
# ----------------------------------------------------------------------------
def learned_policy(model_path):
    from stable_baselines3 import PPO
    model = PPO.load(model_path)

    def pol(obs, raw, step):
        action, _ = model.predict(obs, deterministic=True)
        return int(action)
    return pol


def rule_policy(n_agents=2):
    """The reference BDP-threshold controller used to seed behaviour cloning.

    For two agents this reproduces the original demonstration rule exactly:
    raise both windows by 20 percent while agent 0's window is below 25 KB,
    otherwise hold both. For N agents each agent raises its own window by 20
    percent while its window is below the fair share BDP/N, otherwise holds.
    """
    def pol(obs, raw, step):
        if n_agents == 2:
            return 18 if float(raw[0]) < RULE_TARGET_2 else 0
        target = BASE_TARGET_BYTES / float(n_agents)
        joint = 0
        for i in range(n_agents):
            if float(raw[4 * i]) < target:
                joint += 3 * (5 ** i)
        return joint
    return pol


# ----------------------------------------------------------------------------
# Table writers
# ----------------------------------------------------------------------------
def write_rows(rows, name, out_dir=OUT_DIR):
    os.makedirs(out_dir, exist_ok=True)
    if not rows:
        return
    fields = ["scenario", "n_flows", "total_throughput_kbps", "utilisation_pct",
              "mean_delay_ms", "loss_pct", "jain_fairness",
              "per_flow_throughput_kbps", "per_flow_delay_ms",
              "per_flow_loss_pct"]
    extra = [k for k in rows[0] if k not in fields]
    fields += extra
    with open(os.path.join(out_dir, name + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    with open(os.path.join(out_dir, name + ".json"), "w") as f:
        json.dump(rows, f, indent=2)
    print("[paper_eval] wrote %s.csv and %s.json" % (name, name))


def print_table(rows):
    print("\n%-26s %9s %8s %7s %8s %8s"
          % ("scenario", "thr(kbps)", "delay", "loss%", "jain", "util%"))
    for r in rows:
        print("%-26s %9.1f %8.2f %7.3f %8.4f %8.2f"
              % (r["scenario"], r["total_throughput_kbps"], r["mean_delay_ms"],
                 r["loss_pct"], r["jain_fairness"], r["utilisation_pct"]))


# ----------------------------------------------------------------------------
# Experiments
# ----------------------------------------------------------------------------
def exp_main(args):
    out = os.path.join(OUT_DIR, "main")
    os.makedirs(out, exist_ok=True)
    rows = []
    opts = _opts({"duration": args.duration})
    for label, variant in BASELINE_VARIANTS.items():
        fp = os.path.join(out, "%s.flowmon" % label)
        print("[main] baseline", label)
        rows.append(run_baseline(variant, opts=opts, n_flows=2, seed=1,
                                 flowmon_file=fp, n_agents_label=label))

    print("[main] learned policy")
    fp = os.path.join(out, "learned.flowmon")
    row, _ = run_env_episode(learned_policy(MODEL_2), opts=opts, seed=1,
                             flowmon_file=fp,
                             trace_path=os.path.join(out, "learned_cwnd.csv"))
    row["scenario"] = "Learned policy"
    rows.append(row)

    print("[main] BDP rule")
    fp = os.path.join(out, "rule.flowmon")
    row, _ = run_env_episode(rule_policy(2), opts=opts, seed=1,
                             flowmon_file=fp,
                             trace_path=os.path.join(out, "rule_cwnd.csv"))
    row["scenario"] = "BDP rule"
    rows.append(row)

    write_rows(rows, "main_2flow", out)
    print_table(rows)
    return rows


def exp_seeds(args):
    out = os.path.join(OUT_DIR, "seeds")
    os.makedirs(out, exist_ok=True)
    seeds = [int(s) for s in args.seeds]
    opts = _opts({"duration": args.duration, "jitter": args.jitter})
    rows = []
    for seed in seeds:
        for label, variant in BASELINE_VARIANTS.items():
            fp = os.path.join(out, "%s_seed%d.flowmon" % (label, seed))
            r = run_baseline(variant, opts=opts, n_flows=2, seed=seed,
                             flowmon_file=fp, n_agents_label=label)
            r["seed"] = seed
            rows.append(r)
        fp = os.path.join(out, "learned_seed%d.flowmon" % seed)
        r, _ = run_env_episode(learned_policy(MODEL_2), opts=opts, seed=seed,
                               flowmon_file=fp)
        r["scenario"] = "Learned policy"
        r["seed"] = seed
        rows.append(r)
        fp = os.path.join(out, "rule_seed%d.flowmon" % seed)
        r, _ = run_env_episode(rule_policy(2), opts=opts, seed=seed,
                               flowmon_file=fp)
        r["scenario"] = "BDP rule"
        r["seed"] = seed
        rows.append(r)

    # Aggregate per scenario: mean and std across seeds.
    agg = []
    for scen in ["Reno", "CUBIC", "BBR", "Learned policy", "BDP rule"]:
        sel = [r for r in rows if r["scenario"] == scen]
        if not sel:
            continue
        a = {"scenario": scen, "n_flows": 2, "n_seeds": len(sel)}
        for key in ["total_throughput_kbps", "mean_delay_ms", "loss_pct",
                    "jain_fairness", "utilisation_pct"]:
            vals = [r[key] for r in sel]
            a[key] = float(np.mean(vals))
            a[key + "_std"] = float(np.std(vals))
        agg.append(a)
    write_rows(agg, "seeds_summary", out)
    print_table(agg)
    return agg


def exp_mixed(args):
    out = os.path.join(OUT_DIR, "mixed")
    os.makedirs(out, exist_ok=True)
    opts = _opts({"duration": args.duration})
    rows = []
    for label, variant in BASELINE_VARIANTS.items():
        for ctrl_name, step_fn in [
            ("Learned", learned_policy(MODEL_2)),
            ("BDP rule", rule_policy(2)),
        ]:
            tag = "%s_vs_%s" % (ctrl_name.replace(" ", "_"), label)
            print("[mixed]", tag)
            fp = os.path.join(out, tag + ".flowmon")
            r, _ = run_env_episode(step_fn, opts=opts, seed=1,
                                   legacy_index=1, legacy_type=variant,
                                   flowmon_file=fp)
            r["scenario"] = tag
            r["rl_controller"] = ctrl_name
            r["legacy_type"] = label
            rows.append(r)

    write_rows(rows, "mixed_summary", out)
    print_table(rows)
    for r in rows:
        print("  %-22s per-flow thr (RL, legacy) = %s kbps, per-flow delay = %s ms"
              % (r["scenario"], r["per_flow_throughput_kbps"],
                 r["per_flow_delay_ms"]))
    return rows


def exp_sweep(args):
    out = os.path.join(OUT_DIR, "sweeps")
    os.makedirs(out, exist_ok=True)
    fm_dir = os.path.join(out, "flowmon")
    os.makedirs(fm_dir, exist_ok=True)
    base = _opts({"duration": args.duration})

    configs = []
    for q in args.queue_sizes:
        configs.append(("queue", q, {"queueSize": q}))
    for d in args.delays:
        configs.append(("delay", d, {"bottleneckDelay": d}))
    for r in args.rates:
        configs.append(("rate", r, {"bottleneckRate": r}))

    rows = []
    for axis, value, override in configs:
        opts = dict(base)
        opts.update(override)
        tag = "%s_%s" % (axis, value)
        print("[sweep]", tag)
        for label, variant in [("CUBIC", "TcpCubic"), ("BBR", "TcpBbr")]:
            fp = os.path.join(fm_dir, "%s_%s_%s.flowmon" % (axis, value, label))
            r = run_baseline(variant, opts=opts, n_flows=2, seed=1,
                             flowmon_file=fp, n_agents_label=label)
            r.update({"axis": axis, "value": value, "config": tag})
            rows.append(r)
        fp = os.path.join(fm_dir, "%s_%s_learned.flowmon" % (axis, value))
        r, _ = run_env_episode(learned_policy(MODEL_2), opts=opts, seed=1,
                               flowmon_file=fp)
        r["scenario"] = "Learned policy"
        r.update({"axis": axis, "value": value, "config": tag})
        rows.append(r)
        fp = os.path.join(fm_dir, "%s_%s_rule.flowmon" % (axis, value))
        r, _ = run_env_episode(rule_policy(2), opts=opts, seed=1,
                               flowmon_file=fp)
        r["scenario"] = "BDP rule"
        r.update({"axis": axis, "value": value, "config": tag})
        rows.append(r)
        print_table([x for x in rows if x["config"] == tag])
    write_rows(rows, "sweep_summary", out)
    return rows


def exp_losscheck(args):
    out = os.path.join(OUT_DIR, "losscheck")
    os.makedirs(out, exist_ok=True)
    opts = _opts({"duration": args.duration, "queueSize": args.queue_size,
                  "bottleneckDelay": args.bottleneck_delay})
    fp = os.path.join(out, "lossy.flowmon")
    raw_path = os.path.join(out, "lossy_raw.csv")
    if args.controller == "rule":
        step_fn = rule_policy(2)
    else:
        step_fn = learned_policy(MODEL_2)
    row, info = run_env_episode(step_fn, opts=opts, seed=1,
                                flowmon_file=fp, raw_trace_path=raw_path)
    data = np.genfromtxt(raw_path, delimiter=",", names=True)
    obs_loss0 = float(np.mean(data["agent0_loss"])) if data.size else 0.0
    obs_loss1 = float(np.mean(data["agent1_loss"])) if data.size else 0.0
    out_data = {
        "controller": args.controller,
        "queueSize": args.queue_size,
        "bottleneckDelay": args.bottleneck_delay,
        "flowmon_loss_pct": row["loss_pct"],
        "mean_step_loss_obs_agent0": obs_loss0,
        "mean_step_loss_obs_agent1": obs_loss1,
        "flowmon_per_flow_loss_pct": row["per_flow_loss_pct"],
        "throughput_kbps": row["total_throughput_kbps"],
        "delay_ms": row["mean_delay_ms"],
    }
    with open(os.path.join(out, "losscheck.json"), "w") as f:
        json.dump(out_data, f, indent=2)
    print(json.dumps(out_data, indent=2))
    return out_data


def exp_nflows(args):
    out = os.path.join(OUT_DIR, "nflows")
    os.makedirs(out, exist_ok=True)
    opts = _opts({"duration": args.duration})
    models = {}
    for item in args.models:
        n_str, path = item.split(":", 1)
        models[int(n_str)] = path
    rows = []
    for n_flows in sorted(models):
        model_path = models[n_flows]
        print("[nflows] N=%d" % n_flows)
        if model_path != "none":
            fp = os.path.join(out, "learned_n%d.flowmon" % n_flows)
            r, _ = run_env_episode(learned_policy(model_path), opts=opts,
                                   seed=1, flowmon_file=fp, n_agents=n_flows,
                                   trace_path=os.path.join(out, "learned_n%d_cwnd.csv" % n_flows))
            r["scenario"] = "Learned policy"
        else:
            fp = os.path.join(out, "rule_n%d.flowmon" % n_flows)
            r, _ = run_env_episode(rule_policy(n_flows), opts=opts, seed=1,
                                   flowmon_file=fp, n_agents=n_flows,
                                   trace_path=os.path.join(out, "rule_n%d_cwnd.csv" % n_flows))
            r["scenario"] = "BDP rule"
        r["n_flows"] = n_flows
        rows.append(r)

        for label, variant in BASELINE_VARIANTS.items():
            fp = os.path.join(out, "%s_n%d.flowmon" % (label, n_flows))
            b = run_baseline(variant, opts=opts, n_flows=n_flows, seed=1,
                             flowmon_file=fp, n_agents_label=label)
            b["n_flows"] = n_flows
            rows.append(b)

        fp = os.path.join(out, "rule_n%d.flowmon" % n_flows)
        r2, _ = run_env_episode(rule_policy(n_flows), opts=opts, seed=1,
                                flowmon_file=fp, n_agents=n_flows,
                                trace_path=os.path.join(out, "rule_n%d_cwnd.csv" % n_flows))
        r2["scenario"] = "BDP rule"
        r2["n_flows"] = n_flows
        rows.append(r2)

    write_rows(rows, "nflows_summary", out)
    print_table(rows)
    return rows


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("main")
    p.add_argument("--duration", type=float, default=60.0)
    p.set_defaults(func=exp_main)

    p = sub.add_parser("seeds")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--jitter", type=float, default=0.2)
    p.add_argument("--duration", type=float, default=60.0)
    p.set_defaults(func=exp_seeds)

    p = sub.add_parser("mixed")
    p.add_argument("--duration", type=float, default=60.0)
    p.set_defaults(func=exp_mixed)

    p = sub.add_parser("sweep")
    p.add_argument("--duration", type=float, default=60.0)
    p.add_argument("--queue-sizes", nargs="+", default=["25p", "50p", "100p", "200p"])
    p.add_argument("--delays", nargs="+", default=["10ms", "20ms", "40ms"])
    p.add_argument("--rates", nargs="+", default=["5Mbps", "10Mbps", "20Mbps"])
    p.set_defaults(func=exp_sweep)

    p = sub.add_parser("losscheck")
    p.add_argument("--duration", type=float, default=20.0)
    p.add_argument("--queue-size", default="10p")
    p.add_argument("--bottleneck-delay", default="10ms")
    p.add_argument("--controller", choices=["learned", "rule"], default="learned")
    p.set_defaults(func=exp_losscheck)

    p = sub.add_parser("nflows")
    p.add_argument("--duration", type=float, default=60.0)
    p.add_argument("--models", nargs="*", default=[],
                   help="Items of the form N:model_path or N:none for the rule")
    p.set_defaults(func=exp_nflows)

    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    args.func(args)


if __name__ == "__main__":
    main()
