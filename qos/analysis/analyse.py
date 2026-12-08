import argparse
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Métriques mesurées en continu (une valeur par échantillon) :
# ce sont les seules où l'on peut retirer la période de chauffe.
SAMPLED = {"rtt_ms", "cpu_pct", "ram_mib"}

# 1. Arguments
parser = argparse.ArgumentParser(description="Statistiques et graphiques QoS")
parser.add_argument("csv_files", nargs="+", help="un ou plusieurs CSV de résultats")
parser.add_argument("--warmup", type=float, default=30,
                    help="secondes retirées au début de chaque essai")
parser.add_argument("--summary", default="summary.csv")
parser.add_argument("--graph", default="rtt_par_essai.png")
args = parser.parse_args()

# 2. Lire et rassembler tous les CSV
df = pd.concat([pd.read_csv(f) for f in args.csv_files], ignore_index=True)
df["value"] = pd.to_numeric(df["value"], errors="coerce")
try:
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True, format="ISO8601")
except (TypeError, ValueError):   # anciennes versions de pandas
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True)

# 3. Retirer la période de chauffe
sampled = df["metric"].isin(SAMPLED)
start = df[sampled].groupby("run_id")["timestamp_utc"].transform("min")
elapsed = (df.loc[sampled, "timestamp_utc"] - start).dt.total_seconds()
warmup_rows = elapsed[elapsed < args.warmup].index
df = df.drop(index=warmup_rows)
print(f"{len(warmup_rows)} mesures retirées (chauffe de {args.warmup:.0f} s)\n")

# 4. Statistiques par essai et par métrique
group_cols = ["run_id", "scenario", "slice", "ue_count", "load_mbps", "metric"]
stats = df.groupby(group_cols)["value"].agg(
    n="count",
    mean="mean",
    p95=lambda v: v.quantile(0.95),
    max="max",
).round(3).reset_index()

print(stats.to_string(index=False))
stats.to_csv(args.summary, index=False)

# 5. Graphique : RTT moyen et p95 pour chaque essai
rtt = stats[stats["metric"] == "rtt_ms"]
if not rtt.empty:
    ax = rtt.plot(x="run_id", y=["mean", "p95"], kind="bar", rot=0)
    ax.set_ylabel("RTT (ms)")
    ax.set_xlabel("Essai")
    ax.set_title(f"RTT moyen et p95 par essai (chauffe de {args.warmup:.0f} s exclue)")
    plt.tight_layout()
    plt.savefig(args.graph, dpi=120)
    print(f"\nGraphique enregistré : {args.graph}")
