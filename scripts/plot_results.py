#!/usr/bin/env python3
"""
Parser and figure generator for PARCO Deliverable 1 (Triangle Counting).
Reads all .out files produced by PBS jobs, computes median and 90th-percentile
statistics, and generates 3 publication-ready PNG figures.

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
    and compute median and 90th-percentile execution times.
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
            "count_med": float(np.percentile(c_arr, 50)),
            "count_p90": float(np.percentile(c_arr, 90)),
            "orient_med": float(np.percentile(o_arr, 50)),
        }
    return stats


def sorted_graphs(dataset_info: dict) -> list[str]:
    """Sort datasets by increasing undirected edge count."""
    return sorted(dataset_info.keys(), key=lambda g: dataset_info[g]["m"])


def print_plot_values(stats: dict, dataset_info: dict, graphs: list[str], target_p: int) -> None:
    """Print plotted series values, excluding intermediate timing measurements."""
    def fmt(value: float) -> str:
        return f"{value:.17g}"

    print("\n[PLOT VALUES] Full-precision plotted values")

    print("\nFigure 1a — strong scaling speedup")
    for g in graphs:
        seq_entries = [v for (gn, var, ori, _, _, _), v in stats.items()
                       if gn == g and var == 0 and ori == 1]
        if not seq_entries:
            continue
        t_seq = seq_entries[0]["count_med"]
        for (gn, var, ori, sched, bind, th), v in stats.items():
            if gn != g or var != 1 or ori != 1 or sched != "dynamic,64" or bind != "close":
                continue
            speedup = t_seq / v["count_med"]
            lower = t_seq / v["count_p90"]
            print(
                f"  graph={g} threads={th} speedup={fmt(speedup)} "
                f"lower_errorbar_bound={fmt(lower)}"
            )

    print("\nFigure 1b — parallel efficiency")
    for g in graphs:
        seq_entries = [v for (gn, var, ori, _, _, _), v in stats.items()
                       if gn == g and var == 0 and ori == 1]
        if not seq_entries:
            continue
        t_seq = seq_entries[0]["count_med"]
        for (gn, var, ori, sched, bind, th), v in stats.items():
            if gn != g or var != 1 or ori != 1 or sched != "dynamic,64" or bind != "close":
                continue
            print(f"  graph={g} threads={th} efficiency={fmt(t_seq / v['count_med'] / th)}")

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

    print(f"\nFigure 2 — scheduling and mapping speedup (threads={target_p})")
    for g in graphs_by_skew:
        base = stats.get((g, 1, 1, "static", "close", target_p))
        for sched, bind, label in available_configs:
            curr = stats.get((g, 1, 1, sched, bind, target_p))
            if base and curr and curr["count_med"] > 0:
                speedup = base["count_med"] / curr["count_med"]
                lower = base["count_med"] / curr["count_p90"]
                print(
                    f"  graph={g} config=\"{label}\" speedup={fmt(speedup)} "
                    f"lower_errorbar_bound={fmt(lower)}"
                )

    print(f"\nFigure 3a — counting-kernel speedup (threads={target_p})")
    for g in graphs:
        id_ent = stats.get((g, 1, 0, "dynamic,64", "close", target_p))
        deg_ent = stats.get((g, 1, 1, "dynamic,64", "close", target_p))
        if not id_ent or not deg_ent:
            continue

        speedup = id_ent["count_med"] / deg_ent["count_med"]
        lower = id_ent["count_med"] / deg_ent["count_p90"]
        print(
            f"  graph={g} speedup={fmt(speedup)} "
            f"lower_errorbar_bound={fmt(lower)}"
        )

    print("Figure 3b — normalized time components")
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


def plot_fig1_strong_scaling(stats: dict, graphs: list[str], out_dir: str):
    """Figure 1: Strong scaling S(p) and parallel efficiency E(p) (orient=1, dynamic,64, close)."""
    fig, (ax_sp, ax_ef) = plt.subplots(1, 2, figsize=(7.2, 2.75))
    markers = ["o", "s", "^", "D", "v", "P"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]

    all_ps = set()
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
        sp_med = [t_seq / omp_points[p]["count_med"] for p in ps]
        # 90th-percentile runtime corresponds to the lower bound on speedup
        sp_p90 = [t_seq / omp_points[p]["count_p90"] for p in ps]
        yerr_low = [max(0.0, m - low) for m, low in zip(sp_med, sp_p90)]
        yerr_high = [0.0] * len(ps)

        eff_med = [s / p for s, p in zip(sp_med, ps)]

        ax_sp.errorbar(
            ps, sp_med, yerr=[yerr_low, yerr_high],
            label=g, marker=markers[idx % len(markers)],
            color=colors[idx % len(colors)], linewidth=1.3, markersize=4.2, capsize=2
        )
        ax_ef.plot(
            ps, eff_med,
            label=g, marker=markers[idx % len(markers)],
            color=colors[idx % len(colors)], linewidth=1.3, markersize=4.2
        )

    ideal_p = np.array(sorted(all_ps)) if all_ps else np.array([1, 2, 4, 8, 16])
    ax_sp.plot(ideal_p, ideal_p, "k--", linewidth=1.0, label="Ideal")
    ax_sp.set_title("(a) Strong Scaling Speedup")
    ax_sp.set_xlabel("Threads ($p$)")
    ax_sp.set_ylabel("Speedup $S(p) = T_{\\mathrm{seq}} / T(p)$")
    ax_sp.set_xticks(ideal_p)
    ax_sp.set_ylim(bottom=0)

    ax_ef.axhline(1.0, color="k", linestyle="--", linewidth=1.0, label="Ideal (1.0)")
    ax_ef.set_title("(b) Parallel Efficiency")
    ax_ef.set_xlabel("Threads ($p$)")
    ax_ef.set_ylabel("Efficiency $E(p) = S(p) / p$")
    ax_ef.set_xticks(ideal_p)
    ax_ef.set_ylim(0, 1.15)

    handles, labels = ax_sp.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=6, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "fig1_strong_scaling.png"))
    plt.close(fig)


def plot_fig2_scheduling_mapping(stats: dict, dataset_info: dict, graphs: list[str], target_p: int, out_dir: str):
    """Figure 2: Scheduling and thread-affinity comparison at target_p (speedup over static, close)."""
    # Sort graphs by increasing degree skew (d_max / d_avg) to highlight load-imbalance effects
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
        errs = []
        for g in graphs_by_skew:
            base = stats.get((g, 1, 1, "static", "close", target_p))
            curr = stats.get((g, 1, 1, sched, bind, target_p))
            if base and curr and curr["count_med"] > 0:
                sp = base["count_med"] / curr["count_med"]
                sp_low = base["count_med"] / curr["count_p90"]
                vals.append(sp)
                errs.append(max(0.0, sp - sp_low))
            else:
                vals.append(0.0)
                errs.append(0.0)

        offset = (c_idx - (len(available_configs) - 1) / 2.0) * width
        ax.bar(
            x + offset, vals, width=width * 0.92,
            yerr=[errs, [0.0] * len(vals)], capsize=1.8,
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
    kernel_err = []
    norm_id_orient, norm_id_count = [], []
    norm_deg_orient, norm_deg_count = [], []

    for g in graphs:
        id_ent = stats.get((g, 1, 0, "dynamic,64", "close", target_p))
        deg_ent = stats.get((g, 1, 1, "dynamic,64", "close", target_p))
        if not id_ent or not deg_ent:
            kernel_sp.append(0.0)
            kernel_err.append(0.0)
            norm_id_orient.append(0.0)
            norm_id_count.append(0.0)
            norm_deg_orient.append(0.0)
            norm_deg_count.append(0.0)
            continue

        sp = id_ent["count_med"] / deg_ent["count_med"]
        sp_low = id_ent["count_med"] / deg_ent["count_p90"]
        kernel_sp.append(sp)
        kernel_err.append(max(0.0, sp - sp_low))

        id_tot = id_ent["orient_med"] + id_ent["count_med"]
        norm_id_orient.append(id_ent["orient_med"] / id_tot)
        norm_id_count.append(id_ent["count_med"] / id_tot)
        norm_deg_orient.append(deg_ent["orient_med"] / id_tot)
        norm_deg_count.append(deg_ent["count_med"] / id_tot)

    # Panel (a): counting kernel only
    ax_k.bar(
        x, kernel_sp, width=0.52,
        yerr=[kernel_err, [0.0] * len(x)], capsize=2.5,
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
    print(f"[OK] Figures saved to '{args.output_dir}/' (.png).")

if __name__ == "__main__":
    main()