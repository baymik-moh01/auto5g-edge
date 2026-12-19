"""Analyse des essais QoS.

Lit chaque dossier d'essai (run.json + flux CSV + .meta.json + commands.csv) et produit :
  per_run.csv        statistiques par essai et par FLUX (protocole, rôle, VM, UE, slice)
  per_condition.csv  regroupement des répétitions d'une même condition
  commands.csv       taux de livraison et respect du délai des commandes
  isolation.csv      indice d'isolation (charge / sans charge, même configuration)
  rejected.csv       essais ou flux écartés, avec la raison
Règles :
  - jamais de moyenne entre protocoles, rôles, VMs, UEs ou slices différents ;
  - chauffe retirée à partir de l'heure de début ENREGISTRÉE dans run.json ;
  - un essai dont la révision Git n'est pas cohérente est écarté.
"""
import argparse
import glob
import json
import os
import sys

import pandas as pd

SAMPLED = {"rtt_ms", "cpu_pct", "ram_mib"}       # une valeur par échantillon
STREAM_KEYS = ["protocol", "role", "source_vm", "ue_id", "slice"]
RUN_KEYS = ["run_id", "scenario", "git_revision", "ue_count", "load_mbps", "repetition"]
CONDITION_KEYS = ["scenario", "git_revision", "ue_count", "load_mbps"]
ISOLATION_PAIRS = [("SL1", "SL0"), ("SL2", "SL2-NL"), ("SL3", "SL3-NL")]
DEADLINE_MS = 1000


def parse_times(series):
    try:
        return pd.to_datetime(series, utc=True, format="ISO8601")
    except (TypeError, ValueError):               # anciennes versions de pandas
        return pd.to_datetime(series, utc=True)


def load_results(results_dir):
    """Charge tous les essais. Renvoie (mesures, commandes, écartés)."""
    frames, commands, rejected = [], [], []
    for run_path in sorted(glob.glob(os.path.join(results_dir, "*", "run.json"))):
        run_dir = os.path.dirname(run_path)
        with open(run_path) as f:
            run = json.load(f)
        start = pd.Timestamp(run["start_utc"]).tz_convert("UTC")
        win_start = start + pd.Timedelta(seconds=run["warmup_s"])
        win_end = start + pd.Timedelta(seconds=run["duration_s"])

        run_frames, run_ok = [], True
        for meta_path in sorted(glob.glob(os.path.join(run_dir, "*.meta.json"))):
            with open(meta_path) as f:
                meta = json.load(f)
            sid = meta["stream_id"]
            if meta.get("status") == "incomplete":
                rejected.append({"run_id": run["run_id"], "stream_id": sid,
                                 "reason": "statistiques de commandes INCOMPLÈTES : "
                                           + "; ".join(meta.get("incomplete_reasons", []))})
                continue
            if meta.get("role") == "commands" and meta.get("timestamp_resolution") == "s":
                rejected.append({"run_id": run["run_id"], "stream_id": sid,
                                 "reason": "délais de commandes à la seconde près : exclus des "
                                           "statistiques par essai (voir commands.csv)"})
                continue
            if meta.get("status") != "ok":
                rejected.append({"run_id": run["run_id"], "stream_id": sid,
                                 "reason": f"mesure {meta.get('status')} : {meta.get('error')}"})
                continue
            df = pd.read_csv(os.path.join(run_dir, f"{sid}.csv"),
                             dtype={"git_revision": str, "run_id": str})
            # Q10 : les métadonnées de chaque ligne doivent correspondre à run.json
            mismatch = (df["run_id"] != run["run_id"]) | \
                       (df["git_revision"] != str(run["git_revision"])) | \
                       (df["scenario"] != run["scenario"])
            if mismatch.any():
                rejected.append({"run_id": run["run_id"], "stream_id": sid,
                                 "reason": "run_id / scénario / révision Git incohérents avec run.json"})
                run_ok = False
                continue
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
            df["timestamp_utc"] = parse_times(df["timestamp_utc"])
            for key in ["protocol", "role", "source_vm", "ue_id"]:
                df[key] = meta.get(key, "none")
            df["repetition"] = run["repetition"]
            df["stream_id"] = sid
            # Q01 : chauffe retirée pour les métriques échantillonnées
            sampled = df["metric"].isin(SAMPLED)
            in_window = (df["timestamp_utc"] >= win_start) & (df["timestamp_utc"] < win_end)
            df = df[~sampled | in_window]
            run_frames.append(df)

        if not run_ok:
            rejected.append({"run_id": run["run_id"], "stream_id": "*",
                             "reason": "essai entier écarté (révision Git incohérente)"})
            continue
        frames.extend(run_frames)

        cmd_path = os.path.join(run_dir, "commands.csv")
        if os.path.exists(cmd_path):
            cmd = pd.read_csv(cmd_path, dtype=str).fillna("")
            cmd_meta_path = os.path.join(run_dir, "commands-edge.meta.json")
            complete, resolution = False, None   # sans preuve de complétude : non fiable
            if os.path.exists(cmd_meta_path):
                with open(cmd_meta_path) as f:
                    cmd_meta = json.load(f)
                complete = cmd_meta.get("collection_complete", False) is True
                resolution = cmd_meta.get("timestamp_resolution")
            cmd["collection_complete"] = complete
            cmd["timestamp_resolution"] = resolution or "unknown"
            for key in CONDITION_KEYS + ["repetition"]:
                cmd[key] = run[key]
            commands.append(cmd)

    data = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    cmds = pd.concat(commands, ignore_index=True) if commands else pd.DataFrame()
    return data, cmds, pd.DataFrame(rejected, columns=["run_id", "stream_id", "reason"])


def p95(values):
    values = values.dropna()
    return values.quantile(0.95) if len(values) else float("nan")


def per_run_stats(data):
    keys = RUN_KEYS + STREAM_KEYS + ["metric", "unit"]
    return data.groupby(keys, dropna=False)["value"].agg(
        n="count", n_missing=lambda v: v.isna().sum(),
        mean="mean", p95=p95, max="max").round(3).reset_index()


def per_condition_stats(data):
    """Regroupe les répétitions : p95 sur toutes les mesures brutes, écart entre essais."""
    keys = CONDITION_KEYS + STREAM_KEYS + ["metric", "unit"]
    grouped = data.groupby(keys, dropna=False)
    stats = grouped["value"].agg(n="count", n_missing=lambda v: v.isna().sum(),
                                 mean="mean", p95=p95, max="max")
    stats["repetitions"] = grouped["run_id"].nunique()
    run_means = data.groupby(keys + ["run_id"], dropna=False)["value"].mean()
    stats["std_between_runs"] = run_means.groupby(level=list(range(len(keys)))).std()
    return stats.round(3).reset_index()


def command_stats(cmds):
    """Taux de livraison et respect du délai, dénominateur = toutes les commandes générées."""
    if cmds.empty:
        return pd.DataFrame()
    cmds = cmds.copy()
    created = parse_times(cmds["created_at"])
    received = parse_times(cmds["received_ack_at"].where(cmds["received_ack_at"] != ""))
    completed = parse_times(cmds["completed_ack_at"].where(cmds["completed_ack_at"] != ""))
    cmds["ack_ms"] = (received - created).dt.total_seconds() * 1000
    cmds["complete_ms"] = (completed - created).dt.total_seconds() * 1000
    cmds["delivered"] = cmds["ack_ms"].notna()
    cmds["on_time"] = cmds["ack_ms"] <= DEADLINE_MS
    cmds["incomplete_run"] = cmds["run_id"].where(~cmds["collection_complete"].astype(bool))
    if "timestamp_resolution" not in cmds:
        cmds["timestamp_resolution"] = "unknown"
    cmds["low_res_run"] = cmds["run_id"].where(cmds["timestamp_resolution"] == "s")
    out = cmds.groupby(CONDITION_KEYS, dropna=False).agg(
        repetitions=("repetition", "nunique"), generated=("command_id", "count"),
        delivered=("delivered", "sum"), on_time=("on_time", "sum"),
        ack_ms_mean=("ack_ms", "mean"), complete_ms_mean=("complete_ms", "mean"),
        incomplete_runs=("incomplete_run", "nunique"),
        low_resolution_runs=("low_res_run", "nunique"))
    out["delivery_rate_pct"] = 100 * out["delivered"] / out["generated"]
    out["deadline_success_pct"] = 100 * out["on_time"] / out["generated"]
    # Horodatages à la seconde : l'échéance de 1000 ms n'est pas mesurable
    out.loc[out["low_resolution_runs"] > 0, "deadline_success_pct"] = float("nan")

    def reliability(r):
        flags = []
        if r["incomplete_runs"]:
            flags.append(f"INCOMPLETE ({r['incomplete_runs']} run(s))")
        if r["low_resolution_runs"]:
            flags.append(f"LOW_RESOLUTION 1 s ({r['low_resolution_runs']} run(s))")
        return "; ".join(flags) or "complete"

    out["reliability"] = out.apply(reliability, axis=1)
    return out.round(1).reset_index()


IDENTITY = ["git_revision", "ue_count", "ue_id", "source_vm", "protocol", "slice"]


def isolation_index(data):
    """Indice d'isolation = p95 RTT sous charge / p95 RTT sans charge.

    Un indice par charge offerte ET par identité de sonde critique : même révision Git,
    même nombre d'UE, même UE, même VM source, même protocole et même slice que la
    référence sans charge. Sinon : N/A.
    """
    rtt = data[(data["metric"] == "rtt_ms") & (data["role"] == "probe")]
    rows = []
    for loaded, unloaded in ISOLATION_PAIRS:
        critical = "baseline" if loaded == "SL1" else "safety"
        sel = rtt[rtt["slice"] == critical]
        load_runs = sel[sel["scenario"] == loaded]
        ref_runs = sel[sel["scenario"] == unloaded]
        for keys, grp in load_runs.groupby(IDENTITY + ["load_mbps"], dropna=False):
            ident = dict(zip(IDENTITY + ["load_mbps"], keys))
            match = ref_runs
            for k in IDENTITY:
                match = match[match[k] == ident[k]]
            row = {"loaded": loaded, "no_load": unloaded, **ident,
                   "runs_load": grp["run_id"].nunique(), "runs_no_load": match["run_id"].nunique(),
                   "p95_load_ms": None, "p95_no_load_ms": None,
                   "isolation_index": "N/A", "note": ""}
            if grp["value"].notna().any():
                row["p95_load_ms"] = round(p95(grp["value"]), 3)
            if match["value"].notna().any():
                row["p95_no_load_ms"] = round(p95(match["value"]), 3)
            if row["p95_load_ms"] is None:
                row["note"] = "aucune mesure sous charge"
            elif row["p95_no_load_ms"] is None:
                row["note"] = "pas de référence sans charge avec la même identité de sonde"
            elif row["p95_no_load_ms"] == 0:
                row["note"] = "dénominateur nul"
            else:
                row["isolation_index"] = round(row["p95_load_ms"] / row["p95_no_load_ms"], 3)
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description="Analyse des essais QoS")
    parser.add_argument("--results-dir", default="qos/results")
    parser.add_argument("--out-dir", default="qos/analysis/output")
    parser.add_argument("--graph", default=None, help="ex. qos/graphs/rtt_p95.png")
    args = parser.parse_args()

    data, cmds, rejected = load_results(args.results_dir)
    os.makedirs(args.out_dir, exist_ok=True)
    rejected.to_csv(os.path.join(args.out_dir, "rejected.csv"), index=False)
    if not rejected.empty:
        print("Écarté :\n" + rejected.to_string(index=False) + "\n")
    if data.empty:
        print("Aucune mesure valide trouvée.")
        sys.exit(1)

    outputs = {"per_run.csv": per_run_stats(data),
               "per_condition.csv": per_condition_stats(data),
               "commands.csv": command_stats(cmds),
               "isolation.csv": isolation_index(data)}
    for name, table in outputs.items():
        table.to_csv(os.path.join(args.out_dir, name), index=False)
        print(f"=== {name} ===")
        print(table.to_string(index=False) if not table.empty else "(vide)")
        print()

    if args.graph:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        cond = outputs["per_condition.csv"]
        rtt = cond[(cond["metric"] == "rtt_ms") & (cond["role"] == "probe")]
        if not rtt.empty:
            labels = rtt["scenario"] + " " + rtt["protocol"].str.upper() + " " + rtt["slice"] + \
                     " " + rtt["ue_id"] + " (" + rtt["ue_count"].astype(str) + " UE)"
            ax = rtt.assign(label=labels).plot(x="label", y=["mean", "p95"], kind="bar", rot=30)
            ax.set_ylabel("RTT (ms)")
            ax.set_xlabel("")
            ax.set_title("RTT de la sonde (ICMP / HTTP), chauffe exclue")
            plt.tight_layout()
            plt.savefig(args.graph, dpi=120)
            print(f"Graphique : {args.graph}")


if __name__ == "__main__":
    main()
