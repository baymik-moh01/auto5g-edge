from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[2]
assets = root / "docs/reports/phase-10-assets"
main = pd.read_csv(assets / "evidence/initial-summary.csv")
retest = pd.read_csv(assets / "evidence/retest-summary.csv")

out = assets / "graphs"

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white"
})

labels = ["5 UE", "10 UE", "20 UE"]
x = np.arange(3)

def save(fig, name):
    fig.tight_layout()
    fig.savefig(out / name, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", name)

def bars(ax, x, values, color, label=None, width=0.35):
    b = ax.bar(x, values, width, color=color, label=label)
    ax.bar_label(b, fmt="%.3g", padding=4, fontsize=9)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

# 1. Throughput
fig, ax = plt.subplots(figsize=(9, 5))

bars(ax, x-0.18, main.UDP_offered_Mbps,
     "#2563EB", "Charge offerte nominale")

bars(ax, x+0.18, main.UDP_received_Mbps,
     "#16A34A", "Debit recu")

ax.axhline(10, color="#DC2626", linestyle="--",
           label="Bottleneck : 10 Mbit/s")

ax.set_xticks(x, labels)
ax.set_ylabel("Mbit/s")
ax.set_title("Evolution du debit avec le nombre d'UE")
ax.set_ylim(0, 24)
ax.legend()

save(fig, "01_scalability_throughput.png")

# 2. Loss
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

bars(axes[0], x, main.UDP_loss_pct,
     "#EA580C", width=0.55)

axes[0].set_xticks(x, labels)
axes[0].set_ylabel("%")
axes[0].set_title("Pertes Telemetry UDP")
axes[0].set_ylim(0, 60)

bars(axes[1], x, main.Safety_ICMP_loss_pct,
     "#16A34A", width=0.55)

axes[1].set_xticks(x, labels)
axes[1].set_ylabel("%")
axes[1].set_title("Pertes Safety ICMP")
axes[1].set_ylim(0, 0.065)

save(fig, "02_scalability_loss.png")

# 3. Latency and jitter
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

bars(axes[0], x-0.18, main.Safety_RTT_mean_ms,
     "#2563EB", "RTT moyen")

bars(axes[0], x+0.18, main.Safety_RTT_P95_ms,
     "#16A34A", "RTT P95")

axes[0].set_xticks(x, labels)
axes[0].set_ylabel("ms")
axes[0].set_title("Latence Safety")
axes[0].set_ylim(0, 8)
axes[0].legend()

bars(axes[1], x, main.UDP_jitter_ms,
     "#EA580C", width=0.55)

axes[1].set_xticks(x, labels)
axes[1].set_ylabel("ms")
axes[1].set_title("Gigue Telemetry")
axes[1].set_ylim(0, 10)

save(fig, "03_scalability_latency_jitter.png")

# 4. Sessions PDU
fig, ax = plt.subplots(figsize=(8, 5))

bars(ax, x, main.PDU_sessions,
     "#2563EB", width=0.55)

ax.set_xticks(x, labels)
ax.set_ylabel("Sessions PDU etablies")
ax.set_title("Scalabilite des sessions 5G")
ax.set_ylim(0, 48)

save(fig, "04_pdu_sessions.png")

# 5. Before and after resizing
before = main[main.UE == 20].iloc[0]
after = retest.iloc[0]

fig, axes = plt.subplots(2, 2, figsize=(11, 8))

metrics = [
    ("UDP_received_Mbps", "Debit Telemetry", "Mbit/s"),
    ("UDP_jitter_ms", "Gigue Telemetry", "ms"),
    ("Safety_RTT_P95_ms", "RTT Safety P95", "ms"),
    ("Safety_ICMP_loss_pct", "Pertes Safety ICMP", "%")
]

for ax, (key, title, unit) in zip(axes.flat, metrics):

    values = [before[key], after[key]]

    bars(ax, [0, 1], values,
         ["#EA580C", "#16A34A"], width=0.55)

    ax.set_xticks([0, 1], ["Avant (30 s)", "Apres (60 s)"])
    ax.set_ylabel(unit)
    ax.set_title(title)
    ax.set_ylim(0, max(values)*1.25 if max(values) else 1)

fig.suptitle("20 UE - Avant et apres redimensionnement du SMF")

save(fig, "05_smf_resizing_comparison.png")

print("All graphs generated.")
