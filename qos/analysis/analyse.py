import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv_file = sys.argv[1] if len(sys.argv) > 1 else "results.csv"

# 1. Lire le CSV ; les cases vides deviennent NaN (valeur manquante)
df = pd.read_csv(csv_file)
df["value"] = pd.to_numeric(df["value"], errors="coerce")

# 2. Statistiques par essai et par métrique
group_cols = ["run_id", "scenario", "slice", "ue_count", "load_mbps", "metric"]
stats = df.groupby(group_cols)["value"].agg(
    n="count",
    mean="mean",
    p95=lambda v: v.quantile(0.95),
    max="max",
).round(3).reset_index()

print(stats.to_string(index=False))
stats.to_csv("summary.csv", index=False)

# 3. Graphique : RTT moyen et p95 pour chaque essai
rtt = stats[stats["metric"] == "rtt_ms"]
if not rtt.empty:
    ax = rtt.plot(x="run_id", y=["mean", "p95"], kind="bar", rot=0)
    ax.set_ylabel("RTT (ms)")
    ax.set_xlabel("Essai")
    ax.set_title("RTT moyen et p95 par essai")
    plt.tight_layout()
    plt.savefig("rtt_par_essai.png", dpi=120)
    print("\nGraphique enregistré : rtt_par_essai.png")
