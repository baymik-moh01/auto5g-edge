from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

main = pd.read_csv("qos/analysis-output/per_condition.csv")
tcp = pd.read_csv("qos/analysis-output-tcp/per_condition.csv")
commands = pd.read_csv("qos/analysis-output/commands.csv")
isolation = pd.read_csv("qos/analysis-output/isolation.csv")

out = Path("qos/graphs/final")
out.mkdir(parents=True, exist_ok=True)

versions = ["V1", "V2", "V3"]
no_load = ["SL0", "SL2-NL", "SL3-NL"]
loaded = ["SL1", "SL2", "SL3"]

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white"
})

def val(scenario, protocol, metric, column="mean",
        ue=2, role="probe", vm="vm2", data=main):

    rows = data[
        (data.scenario == scenario) &
        (data.protocol == protocol) &
        (data.metric == metric) &
        (data.ue_count == ue) &
        (data.role == role) &
        (data.source_vm == vm)
    ]

    assert len(rows) == 1, (scenario, protocol, metric, ue)
    return float(rows.iloc[0][column])

def values(scenarios, protocol, metric, **kwargs):
    return [val(s, protocol, metric, **kwargs)
            for s in scenarios]

def bars(ax, labels, series, ylabel, title, log=False):
    x = np.arange(len(labels))
    width = 0.75 / len(series)
    colors = ["#2563EB", "#EA580C", "#16A34A"]

    for i, (label, data) in enumerate(series):
        offset = (i - (len(series) - 1) / 2) * width

        b = ax.bar(
            x + offset, data, width,
            label=label, color=colors[i]
        )

        ax.bar_label(b, fmt="%.3g", padding=4, fontsize=9)

    ax.set_xticks(x, labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    if log:
        ax.set_yscale("log")
        positive = [v for _, data in series for v in data if v > 0]
        ax.set_ylim(min(positive) * 0.5, max(positive) * 2.5)
    else:
        maximum = max(v for _, data in series for v in data)
        ax.set_ylim(0, maximum * 1.25 if maximum else 1)

    if len(series) > 1:
        ax.legend(loc="upper right", fontsize=9)

def save(fig, filename):
    fig.tight_layout()
    fig.savefig(out / filename, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", filename)

# 1. RTT p95
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

for ax, protocol in zip(axes, ["http", "icmp"]):
    bars(ax, versions, [
        ("Sans charge", values(no_load, protocol, "rtt_ms", column="p95")),
        ("Charge 15 Mbit/s", values(loaded, protocol, "rtt_ms", column="p95"))
    ], "RTT p95 (ms)", protocol.upper(), log=True)

fig.suptitle("Latence réseau avec et sans congestion")
save(fig, "01_latency_p95.png")

# 2. Failure / packet loss under congestion
fig, ax = plt.subplots(figsize=(9, 5))

bars(ax, versions, [
    ("ICMP", values(loaded, "icmp", "loss_pct")),
    ("HTTP : échecs", values(loaded, "http", "loss_pct")),
    ("UDP", values(loaded, "udp", "loss_pct"))
], "%", "Pertes et échecs sous congestion — 15 Mbit/s")

save(fig, "02_loss.png")

# 3. UDP throughput and jitter
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

bars(axes[0], versions, [
    ("Sans charge", values(no_load, "udp", "throughput_mbps")),
    ("Avec charge", values(loaded, "udp", "throughput_mbps"))
], "Mbit/s", "Débit UDP de la sonde")

bars(axes[1], versions, [
    ("Sans charge", values(no_load, "udp", "jitter_ms")),
    ("Avec charge", values(loaded, "udp", "jitter_ms"))
], "ms", "Gigue UDP de la sonde")

save(fig, "03_udp_performance.png")

# 4. TCP throughput
fig, ax = plt.subplots(figsize=(8, 5))

bars(ax, versions, [
    ("TCP", values(no_load, "tcp", "throughput_mbps", data=tcp))
], "Mbit/s", "Débit TCP sans charge concurrente")

ax.axhline(10, color="#DC2626", linestyle="--",
           label="Bottleneck : 10 Mbit/s")
ax.legend()

save(fig, "04_tcp_throughput.png")

# 5. Isolation index
fig, ax = plt.subplots(figsize=(9, 5))

series = []

for protocol in ["http", "icmp"]:
    indexes = [
        float(isolation[
            (isolation.loaded == s) &
            (isolation.protocol == protocol)
        ].iloc[0].isolation_index)
        for s in loaded
    ]

    series.append((protocol.upper(), indexes))

bars(ax, versions, series,
     "Indice (échelle logarithmique)",
     "Isolation des performances sous congestion",
     log=True)

ax.axhline(1, linestyle="--", color="gray")
save(fig, "05_isolation.png")

# 6. Safety commands
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

c = commands.set_index("scenario").loc[loaded]

bars(axes[0], versions, [
    ("Réception", c.delivery_rate_pct.tolist()),
    ("Délai respecté", c.deadline_success_pct.tolist())
], "%", "Fiabilité des commandes générées")

bars(axes[1], versions, [
    ("ACK moyen", c.ack_ms_mean.tolist())
], "ms", "Temps de réception des commandes")

axes[1].axhline(1000, linestyle="--", color="#DC2626")

fig.suptitle("Commandes de sécurité — charge 15 Mbit/s")
save(fig, "06_safety_commands.png")

# 7. CPU and RAM for both VMs
fig, axes = plt.subplots(2, 2, figsize=(12, 9))

for row, vm in enumerate(["vm1", "vm2"]):
    for col, (metric, unit) in enumerate([
        ("cpu_pct", "%"), ("ram_mib", "MiB")
    ]):
        bars(axes[row, col], versions, [
            ("Sans charge", values(no_load, "host", metric,
             role="monitor", vm=vm)),
            ("Avec charge", values(loaded, "host", metric,
             role="monitor", vm=vm))
        ], unit, f"{vm.upper()} — {metric}")

save(fig, "07_resources.png")

# 8. Impact of connected objects
fig, axes = plt.subplots(2, 2, figsize=(12, 9))
labels = ["1 UE", "2 UEs"]

bars(axes[0, 0], labels, [
    ("HTTP", [val("SL0", "http", "rtt_ms",
                  column="p95", ue=u) for u in [1, 2]]),
    ("ICMP", [val("SL0", "icmp", "rtt_ms",
                  column="p95", ue=u) for u in [1, 2]])
], "ms", "RTT p95")

for ax, vm, metric, unit in [
    (axes[0, 1], "vm1", "cpu_pct", "%"),
    (axes[1, 0], "vm2", "cpu_pct", "%"),
    (axes[1, 1], "vm2", "ram_mib", "MiB")
]:
    bars(ax, labels, [
        (metric, [val("SL0", "host", metric, ue=u,
                      role="monitor", vm=vm) for u in [1, 2]])
    ], unit, f"{vm.upper()} — {metric}")

fig.suptitle("Impact du nombre d'objets connectés — V1")
save(fig, "08_connected_objects.png")

print("All final graphs generated.")
