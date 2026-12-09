#!/usr/bin/env python3
"""
Parser and figure generator for PARCO Deliverable 1 (Triangle Counting).
Reads all .out files produced by PBS jobs, computes median and 90th-percentile
statistics, prints per-figure provenance/metrics, and generates 3 publication-ready PNG figures.

Usage:
    python3 scripts/plot_results.py --input-dir results --output-dir figures
    python3 scripts/plot_results.py --input-dir results --output-dir figures --skip-rep1
"""

import argparse
import glob
import os
import sys
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np

# Typography settings tailored for two-column IEEE-style reports (max 4 pages)
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.2,
    "axes.grid": True,
    "grid.linestyle": ":",
    "grid.alpha": 0.55,
    "figure.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.04,
})

INT_KEYS = {"threads_req", "rep", "variant", "orient", "nnz", "threads", "d_max"}
FLOAT_KEYS = {"d_avg", "load_s", "orient_s", "count_s"}

GRAPH_LABELS = {
    "ca-HepTh": "ca-HepTh",
    "ca-CondMat": "ca-CondMat",
    "ca-AstroPh": "ca-AstroPh",
    "com-dblp.ungraph": "com-DBLP",
    "com-dblp": "com-DBLP",
    "facebook_combined": "ego-Facebook",
    "ego-Facebook": "ego-Facebook",
}


def clean_graph_name(raw_path: str) -> str:
    base = os.path.basename(raw_path)
    if base.endswith(".txt"):
        base = base[:-4]
    return GRAPH_LABELS.get(base, base)


def parse_out_files(input_dir: str, skip_rep1: bool = False) -> list[dict]:
    files = sorted(glob.glob(os.path.join(input_dir, "*.out")))
    if not files:
        sys.exit(f"[ERROR] No .out files found in '{input_dir}'.")

    records = []
    for fpath in files:
        with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                # Skip empty lines, '#' comments, and gcc/make/PBS output
                if not line or line.startswith("#") or "count_s=" not in line:
                    continue

                rec = {"_source_file": os.path.basename(fpath)}
                for token in line.split():
                    if "=" not in token:
                        continue
                    k, v = token.split("=", 1)
                    if k in INT_KEYS:
                        rec[k] = int(v)
                    elif k in FLOAT_KEYS:
                        rec[k] = float(v)
                    else:
                        rec[k] = v

                if "graph" not in rec or "count_s" not in rec:
                    continue
                if skip_rep1 and rec.get("rep", 1) == 1:
                    continue

                rec["graph_name"] = clean_graph_name(rec["graph"])
                records.append(rec)

    if not records:
        sys.exit("[ERROR] No valid benchmark records found in .out files.")

    print(f"[INFO] Loaded {len(records)} valid measurements from {len(files)} files in '{input_dir}'.")
    return records


def extract_dataset_info(records: list[dict]) -> dict:
    """Collect structural metadata for each dataset from parsed records."""
    dataset_info = {}
    for r in records:
        gname = r["graph_name"]
        if gname in dataset_info:
            continue
        m_undir = r["nnz"] // 2
        skew = r["d_max"] / r["d_avg"] if r["d_avg"] > 0 else 0.0
        dataset_info[gname] = {"m": m_undir, "skew": skew}
    return dataset_info


def aggregate_stats(records: list[dict]) -> dict:
    """
    Group measurements by (graph_name, variant, orient, sched_req, bind, threads)
    and compute median and 90th-percentile execution times along with source file provenance.
    """
    grouped = defaultdict(list)
    for r in records:
        key = (
            r["graph_name"],
            r["variant"],
            r["orient"],
            r.get("sched_req", "seq"),
            r.get("bind", "none"),
            r["threads"],
        )
        grouped[key].append(r)

    stats = {}
    for key, rows in grouped.items():
        c_arr = np.array([x["count_s"] for x in rows], dtype=float)
        o_arr = np.array([x["orient_s"] for x in rows], dtype=float)
        stats[key] = {
            "n_reps": len(rows),
            "count_med": float(np.percentile(c_arr, 50)),
            "count_p90": float(np.percentile(c_arr, 90)),
            "orient_med": float(np.percentile(o_arr, 50)),
            "orient_p90": float(np.percentile(o_arr, 90)),
            "source_files": sorted({x["_source_file"] for x in rows}),
        }
    return stats


def sorted_graphs(dataset_info: dict) -> list[str]:
    """Sort datasets by increasing undirected edge count."""
    return sorted(dataset_info.keys(), key=lambda g: dataset_info[g]["m"])


def print_plot_values(stats: dict, dataset_info: dict, graphs: list[str], target_p: int) -> None:
    """Print per-figure provenance, compared configurations, metrics, and plotted values."""
    def fmt(value: float) -> str:
        return f"{value:.17g}"

    sep = "=" * 76
    print("\n[PLOT VALUES] Full-precision plotted values and configuration provenance")

    # --- Figure 1 ---
    fig1_seq = [v for (_, var, ori, _, _, _), v in stats.items() if var == 0 and ori == 1]
    fig1_omp = [
        (th, v) for (_, var, ori, sched, bind, th), v in stats.items()
        if var == 1 and ori == 1 and sched == "dynamic,64" and bind == "close"
    ]
    fig1_files = sorted({f for v in fig1_seq for f in v["source_files"]} |
                        {f for _, v in fig1_omp for f in v["source_files"]})
    fig1_threads = sorted({th for th, _ in fig1_omp})

    print(f"\n{sep}")
    print("Figure 1 — Strong Scaling & Parallel Efficiency (fig1_strong_scaling.png)")
    print(f"  Source files : {', '.join(fig1_files) if fig1_files else 'N/A'}")
    print("  Baseline     : sequential (variant=0, orient=1)")
    print(f"  Compared     : parallel (variant=1, orient=1, sched=dynamic,64, bind=close, threads={fig1_threads})")
    print("  Metrics      : count_s -> Speedup S(p) = T_seq / T(p), Efficiency E(p) = S(p) / p")
    print(sep)

    print("Panel (a) — strong scaling speedup")
    for g in graphs:
        seq_entries = [v for (gn, var, ori, _, _, _), v in stats.items()
                       if gn == g and var == 0 and ori == 1]
        if not seq_entries:
            continue
        t_seq = seq_entries[0]["count_med"]
        for (gn, var, ori, sched, bind, th), v in sorted(stats.items(), key=lambda item: item[0][5]):
            if gn != g or var != 1 or ori != 1 or sched != "dynamic,64" or bind != "close":
                continue
            speedup = t_seq / v["count_med"]
            print(f"  graph={g} threads={th} speedup={fmt(speedup)}")

    print("Panel (b) — parallel efficiency")
    for g in graphs:
        seq_entries = [v for (gn, var, ori, _, _, _), v in stats.items()
                       if gn == g and var == 0 and ori == 1]
        if not seq_entries:
            continue
        t_seq = seq_entries[0]["count_med"]
        for (gn, var, ori, sched, bind, th), v in sorted(stats.items(), key=lambda item: item[0][5]):
            if gn != g or var != 1 or ori != 1 or sched != "dynamic,64" or bind != "close":
                continue
            print(f"  graph={g} threads={th} efficiency={fmt(t_seq / v['count_med'] / th)}")

    # --- Figure 2 ---
    graphs_by_skew = sorted(graphs, key=lambda g: dataset_info[g]["skew"])
    configs = [
        ("static", "close", "static (close)"),
        ("dynamic,1", "close", "dyn,1 (close)"),
        ("dynamic,64", "close", "dyn,64 (close)"),
        ("dynamic,256", "close", "dyn,256 (close)"),
        ("dynamic,64", "spread", "dyn,64 (spread)"),
    ]
    available_configs = [
        (sched, bind, label) for sched, bind, label in configs
        if any(var == 1 and ori == 1 and th == target_p and sc == sched and bd == bind
               for (_, var, ori, sc, bd, th) in stats)
    ]
    fig2_files = sorted({
        f
        for g in graphs_by_skew
        for sched, bind, _ in available_configs
        for f in stats.get((g, 1, 1, sched, bind, target_p), {}).get("source_files", [])
    })

    print(f"\n{sep}")
    print(f"Figure 2 — Scheduling & Mapping (fig2_scheduling_mapping.png, threads={target_p})")
    print(f"  Source files : {', '.join(fig2_files) if fig2_files else 'N/A'}")
    print(f"  Fixed params : variant=1, orient=1, threads={target_p}")
    print("  Baseline     : static (close)")
    print(f"  Compared     : {', '.join(lbl for _, _, lbl in available_configs)}")
    print("  Metric       : count_s -> Speedup vs. static (T_static / T_cfg)")
    print(sep)

    for g in graphs_by_skew:
        base = stats.get((g, 1, 1, "static", "close", target_p))
        for sched, bind, label in available_configs:
            curr = stats.get((g, 1, 1, sched, bind, target_p))
            if base and curr and curr["count_med"] > 0:
                speedup = base["count_med"] / curr["count_med"]
                print(f"  graph={g} config=\"{label}\" speedup={fmt(speedup)}")

    # --- Figure 3 ---
    fig3_files = sorted({
        f
        for g in graphs
        for ori in (0, 1)
        for f in stats.get((g, 1, ori, "dynamic,64", "close", target_p), {}).get("source_files", [])
    })

    print(f"\n{sep}")
    print(f"Figure 3 — Ablation: ID vs. Degree Ordering (fig3_ablation_ordering.png, threads={target_p})")
    print(f"  Source files : {', '.join(fig3_files) if fig3_files else 'N/A'}")
    print(f"  Fixed params : variant=1, sched=dynamic,64, bind=close, threads={target_p}")
    print("  Compared     : orient=0 (ID ordering) vs. orient=1 (degree ordering)")
    print("  Metrics      : (a) count_s -> T_count,ID / T_count,deg; (b) orient_s + count_s (normalized to ID total)")
    print(sep)

    print("Panel (a) — counting-kernel speedup")
    for g in graphs:
        id_ent = stats.get((g, 1, 0, "dynamic,64", "close", target_p))
        deg_ent = stats.get((g, 1, 1, "dynamic,64", "close", target_p))
        if not id_ent or not deg_ent:
            continue

        speedup = id_ent["count_med"] / deg_ent["count_med"]
        print(f"  graph={g} speedup={fmt(speedup)}")

    print("Panel (b) — normalized time components")
    for g in graphs:
        id_ent = stats.get((g, 1, 0, "dynamic,64", "close", target_p))
        deg_ent = stats.get((g, 1, 1, "dynamic,64", "close", target_p))
        if not id_ent or not deg_ent:
            continue
        id_total = id_ent["orient_med"] + id_ent["count_med"]
        print(
            f"  graph={g} id_orient={fmt(id_ent['orient_med'] / id_total)} "
            f"id_count={fmt(id_ent['count_med'] / id_total)} "
            f"deg_orient={fmt(deg_ent['orient_med'] / id_total)} "
            f"deg_count={fmt(deg_ent['count_med'] / id_total)}"
        )

    # --- Table II Summary (Median & P90 in ms) ---
    print(f"\n{sep}")
    print(f"Table II — Summary Metrics (Degree Ordering, dynamic,64, close, threads={target_p})")
    print(sep)
    for g in graphs:
        seq_entries = [v for (gn, var, ori, _, _, _), v in stats.items()
                       if gn == g and var == 0 and ori == 1]
        omp = stats.get((g, 1, 1, "dynamic,64", "close", target_p))
        if not seq_entries or not omp:
            continue
        seq = seq_entries[0]
        sp = seq["count_med"] / omp["count_med"]
        eff_pct = 100.0 * sp / float(target_p)
        print(
            f"  graph={g} "
            f"T_seq_ms={seq['count_med']*1e3:.3f} (p90={seq['count_p90']*1e3:.3f}) "
            f"T_omp_ms={omp['count_med']*1e3:.3f} p90_ms={omp['count_p90']*1e3:.3f} "
            f"T_orient_ms={omp['orient_med']*1e3:.3f} (p90={omp['orient_p90']*1e3:.3f}) "
            f"S={sp:.2f}x E={eff_pct:.1f}%"
        )

    # --- Full Configuration Breakdown (Median & P90 in ms) ---
    print(f"\n{sep}")
    print("All Configurations — Median and 90th Percentile (ms)")
    print(sep)
    graph_rank = {g: i for i, g in enumerate(graphs)}
    for (gn, var, ori, sched, bind, th), v in sorted(
        stats.items(),
        key=lambda item: (graph_rank.get(item[0][0], 99), item[0][1], item[0][2], item[0][3], item[0][4], item[0][5]),
    ):
        print(
            f"  graph={gn} variant={var} orient={ori} sched={sched} bind={bind} threads={th} "
            f"reps={v['n_reps']} count_med_ms={v['count_med']*1e3:.3f} count_p90_ms={v['count_p90']*1e3:.3f} "
            f"orient_med_ms={v['orient_med']*1e3:.3f} orient_p90_ms={v['orient_p90']*1e3:.3f}"
        )


def plot_fig1_strong_scaling(stats: dict, graphs: list[str], out_dir: str):
    """Figure 1: Strong scaling S(p) and parallel efficiency E(p) (orient=1, dynamic,64, close)."""
    fig, (ax_sp, ax_ef) = plt.subplots(1, 2, figsize=(7.2, 2.75))
    markers = ["o", "s", "^", "D", "v", "P"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]

    all_ps = set()
    all_speedups = []
    all_efficiencies = []
    for idx, g in enumerate(graphs):
        # Sequential baseline with degree ordering (variant=0, orient=1)
        seq_entries = [v for (gn, var, ori, _, _, _), v in stats.items()
                       if gn == g and var == 0 and ori == 1]
        if not seq_entries:
            print(f"[WARN] Missing sequential baseline for {g} (variant=0, orient=1).")
            continue
        t_seq = seq_entries[0]["count_med"]

        # Parallel runs with dynamic,64 and bind=close
        omp_points = {}
        for (gn, var, ori, sched, bind, th), v in stats.items():
            if gn == g and var == 1 and ori == 1 and sched == "dynamic,64" and bind == "close":
                omp_points[th] = v

        if not omp_points:
            continue

        ps = sorted(omp_points.keys())
        all_ps.update(ps)
        speedups = [t_seq / omp_points[p]["count_med"] for p in ps]
        efficiencies = [speedup / p for speedup, p in zip(speedups, ps)]
        all_speedups.extend(speedups)
        all_efficiencies.extend(efficiencies)

        ax_sp.plot(
            ps, speedups,
            label=g, marker=markers[idx % len(markers)],
            color=colors[idx % len(colors)], linewidth=1.3, markersize=4.2
        )
        ax_ef.plot(
            ps, efficiencies,
            label=g, marker=markers[idx % len(markers)],
            color=colors[idx % len(colors)], linewidth=1.3, markersize=4.2
        )

    ideal_p = np.array(sorted(all_ps)) if all_ps else np.array([1, 2, 4, 8, 16])
    ax_sp.plot(ideal_p, ideal_p, "k--", linewidth=1.0, label="Ideal")
    ax_sp.set_title("(a) Strong Scaling Speedup")
    ax_sp.set_xlabel("Threads ($p$)")
    ax_sp.set_ylabel("Speedup $S(p) = T_{\\mathrm{seq}} / T(p)$")
    ax_sp.set_xticks(ideal_p)
    if all_speedups:
        y_min, y_max = min(all_speedups), max(all_speedups)
        y_margin = max((y_max - y_min) * 0.08, abs(y_max) * 0.02, 0.02)
        ax_sp.set_ylim(max(0.0, y_min - y_margin), y_max + y_margin)

    ax_ef.axhline(1.0, color="k", linestyle="--", linewidth=1.0, label="Ideal (1.0)")
    ax_ef.set_title("(b) Parallel Efficiency")
    ax_ef.set_xlabel("Threads ($p$)")
    ax_ef.set_ylabel("Efficiency $E(p) = S(p) / p$")
    ax_ef.set_xticks(ideal_p)
    if all_efficiencies:
        y_min = min(min(all_efficiencies), 1.0)
        y_max = max(max(all_efficiencies), 1.0)
        y_margin = max((y_max - y_min) * 0.08, abs(y_max) * 0.02, 0.02)
        ax_ef.set_ylim(max(0.0, y_min - y_margin), y_max + y_margin)

    handles, labels = ax_sp.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=6, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "fig1_strong_scaling.png"))
    plt.close(fig)


def plot_fig2_scheduling_mapping(stats: dict, dataset_info: dict, graphs: list[str], target_p: int, out_dir: str):
    """Figure 2: Scheduling and thread-affinity comparison at target_p (speedup over static, close)."""
    graphs_by_skew = sorted(graphs, key=lambda g: dataset_info[g]["skew"])

    configs = [
        ("static", "close", "static (close)"),
        ("dynamic,1", "close", "dyn,1 (close)"),
        ("dynamic,64", "close", "dyn,64 (close)"),
        ("dynamic,256", "close", "dyn,256 (close)"),
        ("dynamic,64", "spread", "dyn,64 (spread)"),
    ]
    available_configs = [
        (sched, bind, lbl) for sched, bind, lbl in configs
        if any(var == 1 and ori == 1 and th == target_p and sc == sched and bd == bind
               for (_, var, ori, sc, bd, th) in stats.keys())
    ]

    if len(available_configs) < 2:
        print(f"[WARN] Fewer than 2 scheduling configurations found at {target_p} threads; skipping Fig. 2.")
        return

    fig, ax = plt.subplots(figsize=(7.2, 2.65))
    x = np.arange(len(graphs_by_skew))
    width = 0.78 / len(available_configs)
    colors = ["#7f7f7f", "#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd"]

    for c_idx, (sched, bind, lbl) in enumerate(available_configs):
        vals = []
        for g in graphs_by_skew:
            base = stats.get((g, 1, 1, "static", "close", target_p))
            curr = stats.get((g, 1, 1, sched, bind, target_p))
            if base and curr and curr["count_med"] > 0:
                sp = base["count_med"] / curr["count_med"]
                vals.append(sp)
            else:
                vals.append(0.0)

        offset = (c_idx - (len(available_configs) - 1) / 2.0) * width
        ax.bar(
            x + offset, vals, width=width * 0.92,
            label=lbl, color=colors[c_idx % len(colors)], edgecolor="black", linewidth=0.4
        )

    ax.axhline(1.0, color="k", linestyle="--", linewidth=0.9)
    xlabels = [f"{g}\n(skew={dataset_info[g]['skew']:.1f})" for g in graphs_by_skew]
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels)
    ax.set_ylabel("Speedup vs. static ($T_{\\mathrm{static}} / T_{\\mathrm{cfg}}$)")
    ax.set_title(f"Impact of OpenMP Scheduling & Thread Affinity ($p={target_p}$, Degree Ordering)")
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07),
        ncol=len(labels), frameon=False
    )
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "fig2_scheduling_mapping.png"))
    plt.close(fig)


def plot_fig3_ablation_ordering(stats: dict, graphs: list[str], target_p: int, out_dir: str):
    """
    Figure 3: Ablation comparing ID ordering (orient=0) vs. degree ordering (orient=1) at target_p.
    Panel (a): Counting-kernel speedup (count_s only).
    Panel (b): End-to-end compute time (orient_s + count_s) normalized to ID ordering.
    """
    fig, (ax_k, ax_tot) = plt.subplots(1, 2, figsize=(7.2, 2.7))
    x = np.arange(len(graphs))

    kernel_sp = []
    norm_id_orient, norm_id_count = [], []
    norm_deg_orient, norm_deg_count = [], []

    for g in graphs:
        id_ent = stats.get((g, 1, 0, "dynamic,64", "close", target_p))
        deg_ent = stats.get((g, 1, 1, "dynamic,64", "close", target_p))
        if not id_ent or not deg_ent:
            kernel_sp.append(0.0)
            norm_id_orient.append(0.0)
            norm_id_count.append(0.0)
            norm_deg_orient.append(0.0)
            norm_deg_count.append(0.0)
            continue

        sp = id_ent["count_med"] / deg_ent["count_med"]
        kernel_sp.append(sp)

        id_tot = id_ent["orient_med"] + id_ent["count_med"]
        norm_id_orient.append(id_ent["orient_med"] / id_tot)
        norm_id_count.append(id_ent["count_med"] / id_tot)
        norm_deg_orient.append(deg_ent["orient_med"] / id_tot)
        norm_deg_count.append(deg_ent["count_med"] / id_tot)

    # Panel (a): counting kernel only
    ax_k.bar(
        x, kernel_sp, width=0.52,
        color="#2ca02c", edgecolor="black", linewidth=0.5
    )
    ax_k.axhline(1.0, color="k", linestyle="--", linewidth=0.9, label="Break-even (1.0x)")
    ax_k.set_xticks(x)
    ax_k.set_xticklabels(graphs, rotation=18, ha="right")
    ax_k.set_ylabel("Kernel Speedup ($T_{\\mathrm{count,ID}} / T_{\\mathrm{count,deg}}$)")
    ax_k.set_title(f"(a) Counting Kernel Only ($p={target_p}$)")
    ax_k.legend(loc="upper left", frameon=False)

    # Panel (b): normalized preprocessing + counting time
    w = 0.36
    ax_tot.bar(x - w / 2, norm_id_orient, width=w, color="#aec7e8", edgecolor="black", linewidth=0.4, label="ID: orient")
    ax_tot.bar(x - w / 2, norm_id_count, width=w, bottom=norm_id_orient, color="#1f77b4", edgecolor="black", linewidth=0.4, label="ID: count")
    ax_tot.bar(x + w / 2, norm_deg_orient, width=w, color="#ffbb78", edgecolor="black", linewidth=0.4, label="Deg: orient")
    ax_tot.bar(x + w / 2, norm_deg_count, width=w, bottom=norm_deg_orient, color="#ff7f0e", edgecolor="black", linewidth=0.4, label="Deg: count")
    ax_tot.axhline(1.0, color="k", linestyle="--", linewidth=0.9)
    ax_tot.set_xticks(x)
    ax_tot.set_xticklabels(graphs, rotation=18, ha="right")
    ax_tot.set_ylabel("Normalized Time (vs. ID Total)")
    ax_tot.set_title(f"(b) Preprocessing + Counting ($p={target_p}$)")
    handles, labels = ax_tot.get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07),
        ncol=len(labels), frameon=False
    )

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "fig3_ablation_ordering.png"))
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Generate figures from PBS benchmark logs.")
    parser.add_argument("--input-dir", default="results", help="Directory containing .out log files")
    parser.add_argument("--output-dir", default="figures", help="Directory where figures will be saved")
    parser.add_argument("--skip-rep1", action="store_true", help="Discard rep=1 if used as a warm-up run")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    records = parse_out_files(args.input_dir, skip_rep1=args.skip_rep1)
    dataset_info = extract_dataset_info(records)
    stats = aggregate_stats(records)
    graphs = sorted_graphs(dataset_info)

    omp_threads = [th for (_, var, _, _, _, th) in stats.keys() if var == 1]
    target_p = max(omp_threads) if omp_threads else 16

    print_plot_values(stats, dataset_info, graphs, target_p)
    plot_fig1_strong_scaling(stats, graphs, args.output_dir)
    plot_fig2_scheduling_mapping(stats, dataset_info, graphs, target_p, args.output_dir)
    plot_fig3_ablation_ordering(stats, graphs, target_p, args.output_dir)
    print(f"\n[OK] Figures saved to '{args.output_dir}/' (.png).")


if __name__ == "__main__":
    main()