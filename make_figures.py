#!/usr/bin/env python3
"""
make_figures.py
makes the four analysis figures from simulation_results.csv.
every value plotted comes from the raw cache counters in the csv,
using the timing model of 75 ns per main memory word and 5 ns per cache access.

run with python3 make_figures.py to write the png files into the figures folder.
you can also pass python3 make_figures.py --csv results.csv --outdir figures.

the four figures are as follows.
fig1_cliff_annotated.png shows speedup vs cache size and the cliff.
fig2_hitrate_vs_amat.png shows that hit rate looks fine but amat tells the truth.
fig3_geometry_tradeoff.png shows the block size vs number of blocks tradeoff.
fig4_write_policy_mechanism.png shows why wawb beats wawt through write traffic.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# timing model constants
MEM_TIME = 75.0     # ns per main-memory word access
CACHE_TIME = 5.0    # ns per cache access
ARRAY_WORDS = 3876  # measured length of the sorted array, in 16-bit words


def load(csv_path):
    """load the csv and work out every performance metric."""
    df = pd.read_csv(csv_path)
    df["TotalCPU"] = df["CPUR"] + df["CPUW"]
    df["TotalMem"] = df["NRA"] + df["NWA"]
    df["TotalHit"] = df["NCRH"] + df["NCWH"]
    df["TotalMiss"] = df["NCRM"] + df["NCWM"]
    df["Tcache"] = df["TotalCPU"] * CACHE_TIME + df["TotalMem"] * MEM_TIME
    df["Tnocache"] = df["TotalCPU"] * MEM_TIME
    df["HitRate"] = 100.0 * df["TotalHit"] / df["TotalCPU"]
    df["AMAT"] = df["Tcache"] / df["TotalCPU"]
    df["Speedup"] = df["Tnocache"] / df["Tcache"]
    df["CacheSize"] = df["BIC"] * df["WIB"]
    return df


def kfmt(v):
    """Format a cache size as e.g. 256, 1k, 4k, 64k for tick labels."""
    v = int(round(v))
    if v >= 1024 and v % 1024 == 0:
        return f"{v // 1024}k"
    return str(v)


def style_size_axis(ax, ticks, label):
    """Common styling for a log2 cache-size x-axis."""
    ax.set_xscale("log", base=2)
    ax.set_xticks(ticks)
    ax.set_xticklabels([kfmt(t) for t in ticks])
    ax.set_xlabel(label)
    ax.grid(True, which="major", alpha=0.3)


# figure 1, the performance cliff
def fig1(df, outdir):
    wawb = df[df["WP"] == "WAWB"]
    styles = {
        2:   ("#3b6fb5", "o"),
        8:   ("#d62728", "s"),
        32:  ("#2ca02c", "^"),
        128: ("#8452b5", "D"),
    }

    fig, ax = plt.subplots(figsize=(8.5, 5.0))

    # shaded regions, below the cliff means cache too small and above means it fits
    ax.axvspan(3, ARRAY_WORDS, color="#f6d7d9", alpha=0.5, zorder=0)
    ax.axvspan(ARRAY_WORDS, 120000, color="#d9ecd9", alpha=0.5, zorder=0)

    for wib, (colour, marker) in styles.items():
        sub = wawb[wawb["WIB"] == wib].sort_values("CacheSize")
        ax.plot(sub["CacheSize"], sub["Speedup"], marker=marker, color=colour,
                markersize=6, linewidth=1.8, label=f"WIB = {wib}", zorder=3)

    # no-cache baseline
    ax.axhline(1.0, ls="--", color="0.4", linewidth=1.0, zorder=1)
    ax.text(4.5, 1.35, "no cache baseline", color="0.4", fontsize=9)

    # array-length marker
    ax.axvline(ARRAY_WORDS, ls="--", color="0.4", linewidth=1.0, zorder=1)
    ax.text(1700, 8.2, "array length\n= 3876 words", color="0.25",
            fontsize=9, ha="right")

    # the star marks the best configuration
    best = wawb[(wawb["BIC"] == 512) & (wawb["WIB"] == 8)].iloc[0]
    ax.plot(best["CacheSize"], best["Speedup"], marker="*", markersize=26,
            color="gold", markeredgecolor="#b8860b", zorder=5)
    ax.annotate(
        f"best WAWB configuration\nBIC = 512, WIB = 8\nspeedup = {best['Speedup']:.2f}",
        xy=(best["CacheSize"], best["Speedup"]),
        xytext=(8200, 12.3), fontsize=9,
        arrowprops=dict(arrowstyle="->", color="0.3"))

    # region captions
    ax.text(28, 15.0, "below cliff:\ncache too small",
            color="#c0392b", fontsize=9)
    ax.text(9000, 4.6, "above cliff:\narray fits, extra cache\nbeyond 4k words\ngives no benefit",
            color="#2e7d32", fontsize=9)

    style_size_axis(ax, [4, 16, 64, 256, 1024, 4096, 16384, 65536],
                    "Total cache size in 16 bit words")
    ax.set_ylabel("Speedup over no cache baseline")
    ax.set_xlim(3, 120000)
    ax.set_ylim(0, 16.5)
    ax.set_title("Figure 1. The performance cliff matches the array length, WAWB policy.")
    ax.legend(loc="upper left", framealpha=0.9)

    fig.tight_layout()
    _save(fig, outdir / "fig1_cliff_annotated.png")


# figure 2, hit rate vs amat
def fig2(df, outdir):
    wawb = df[df["WP"] == "WAWB"]
    wibs = [2, 4, 8, 16, 32, 64, 128, 256]
    colours = plt.cm.viridis(np.linspace(0, 1, len(wibs)))

    fig, (axa, axb) = plt.subplots(1, 2, figsize=(12, 5.2))

    for wib, colour in zip(wibs, colours):
        sub = wawb[wawb["WIB"] == wib].sort_values("CacheSize")
        axa.plot(sub["CacheSize"], sub["HitRate"], marker="o", markersize=4,
                 linewidth=1.6, color=colour, label=f"WIB = {wib}")
        axb.plot(sub["CacheSize"], sub["AMAT"], marker="o", markersize=4,
                 linewidth=1.6, color=colour, label=f"WIB = {wib}")

    # panel a, hit rate
    style_size_axis(axa, [4, 64, 1024, 16384], "Total cache size in words")
    axa.set_ylabel("Overall hit rate, percent")
    axa.set_ylim(60, 100.5)
    axa.set_title("(a) Hit rate looks fine almost everywhere")
    axa.legend(loc="lower right", ncol=2, fontsize=8, framealpha=0.9)

    # panel b, amat
    axb.axhline(MEM_TIME, ls="--", color="red", linewidth=1.2)
    axb.text(600, 71, f"no cache AMAT = {int(MEM_TIME)} ns", color="red", fontsize=9)
    style_size_axis(axb, [4, 64, 1024, 16384], "Total cache size in words")
    axb.set_ylabel("Average memory access time, ns")
    axb.set_ylim(0, 108)
    axb.set_title("(b) AMAT tells a different story")
    axb.legend(loc="center", ncol=2, fontsize=8, framealpha=0.9)

    fig.suptitle("Figure 2. The same configurations that look good on hit rate "
                 "can be slower than no cache on AMAT.")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    _save(fig, outdir / "fig2_hitrate_vs_amat.png")


# figure 3, block size vs number of blocks tradeoff at fixed cache size
def fig3(df, outdir):
    wawb = df[df["WP"] == "WAWB"]
    wib_ticks = [2, 4, 8, 16, 32, 64, 128, 256]

    fig, (axa, axb) = plt.subplots(1, 2, figsize=(12, 5.6))

    def plot_panel(ax, sizes, colours, ref_size, ylim, title):
        for size, colour in zip(sizes, colours):
            sub = wawb[wawb["CacheSize"] == size].sort_values("WIB")
            ax.plot(sub["WIB"], sub["Speedup"], marker="o", markersize=6,
                    linewidth=1.8, color=colour, label=f"{kfmt(size)} words")
        ax.axhline(1.0, ls="--", color="0.5", linewidth=1.0)
        style_size_axis(ax, wib_ticks, "Words per block, WIB")
        ax.set_ylabel("Speedup")
        ax.set_ylim(*ylim)
        ax.set_title(title)
        ax.legend(title="Total cache size", loc="lower left", framealpha=0.9)

        # secondary top axis, bic for the reference line where bic = ref_size / wib
        top_ticks = [w for w in wib_ticks if 2 <= ref_size // w <= 512]
        ax2 = ax.twiny()
        ax2.set_xscale("log", base=2)
        ax2.set_xlim(ax.get_xlim())
        ax2.set_xticks(top_ticks)
        ax2.set_xticklabels([str(ref_size // w) for w in top_ticks])
        ax2.set_xlabel(f"Blocks in cache, BIC, for the {kfmt(ref_size)} word line")

    plot_panel(axa, [64, 256, 1024],
               ["#9ecae1", "#4292c6", "#08306b"], ref_size=1024,
               ylim=(0.80, 1.19),
               title="(a) Below the cliff, smaller blocks win")
    axa.text(2.1, 1.02, "no cache baseline", color="0.5", fontsize=9)

    plot_panel(axb, [2048, 4096, 16384],
               ["#fdae6b", "#e6550d", "#7f2704"], ref_size=4096,
               ylim=(0, 16.5),
               title="(b) Above the cliff, block size barely matters")

    fig.suptitle("Figure 3. At fixed total cache size, BIC equals cache size divided by WIB. "
                 "Top axes show BIC for one reference line per panel.")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    _save(fig, outdir / "fig3_geometry_tradeoff.png")


# figure 4, why wawb beats wawt through write traffic, wib = 8
def fig4(df, outdir):
    wib8 = df[df["WIB"] == 8]
    wawb = wib8[wib8["WP"] == "WAWB"].sort_values("CacheSize")
    wawt = wib8[wib8["WP"] == "WAWT"].sort_values("CacheSize")

    fig, (axa, axb) = plt.subplots(1, 2, figsize=(12, 5.2))
    ticks = [16, 64, 256, 1024, 4096]

    # panel a, speedup
    axa.plot(wawb["CacheSize"], wawb["Speedup"], marker="o", color="#1f77b4",
             markersize=6, linewidth=1.8, label="WAWB")
    axa.plot(wawt["CacheSize"], wawt["Speedup"], marker="s", color="#d62728",
             markersize=6, linewidth=1.8, label="WAWT")
    axa.axhline(1.0, ls="--", color="0.5", linewidth=1.0)
    axa.text(17, 1.25, "no cache baseline", color="0.5", fontsize=9)
    style_size_axis(axa, ticks, "Total cache size in words")
    axa.set_ylabel("Speedup")
    axa.set_ylim(0, 16.0)
    axa.set_title("(a) WAWB pulls ahead once the cache works")
    axa.legend(loc="upper left", framealpha=0.9)

    # panel b, main memory write traffic in millions of words
    axb.plot(wawb["CacheSize"], wawb["NWA"] / 1e6, marker="o", color="#1f77b4",
             markersize=6, linewidth=1.8, label="WAWB")
    axb.plot(wawt["CacheSize"], wawt["NWA"] / 1e6, marker="s", color="#d62728",
             markersize=6, linewidth=1.8, label="WAWT")
    axb.text(17, 4.05,
             "WAWT writes one word per CPU write\n= 3.72 million regardless of cache",
             color="#d62728", fontsize=9)
    style_size_axis(axb, ticks, "Total cache size in words")
    axb.set_ylabel("Main memory write traffic, million words")
    axb.set_ylim(-0.3, 6.5)
    axb.set_title("(b) WAWB write traffic collapses to almost zero")
    axb.legend(loc="center right", framealpha=0.9)

    fig.suptitle("Figure 4. Why WAWB beats WAWT, the mechanism is the write traffic. "
                 "Fixed at WIB = 8.")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    _save(fig, outdir / "fig4_write_policy_mechanism.png")


def _save(fig, path):
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"wrote {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default="simulation_results.csv")
    ap.add_argument("--outdir", default="figures")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    df = load(args.csv)
    fig1(df, outdir)
    fig2(df, outdir)
    fig3(df, outdir)
    fig4(df, outdir)
    print(f"All figures written to {outdir}/")


if __name__ == "__main__":
    main()
