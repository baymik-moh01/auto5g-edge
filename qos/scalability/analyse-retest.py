from pathlib import Path
import json
import re
import math
import statistics
import csv

rows = []

for n in [20]:

    d = Path(f"results-retest/{n}UE")

    rates = []
    jitters = []
    udp_lost = udp_total = 0
    rtts = []
    tx = rx = 0
    errors = []

    for i in range(1, n + 1):

        try:
            j = json.loads(
                (d / f"udp-{i}.json").read_text()
            )

            if j.get("error"):
                raise ValueError(j["error"])

            end = j["end"]

            u = end.get("sum_received")

            if u is None:
                u = end["sum"]

            rate = u["bits_per_second"] / 1e6
            jitter = u["jitter_ms"]
            lost = u["lost_packets"]
            total = u["packets"]

            rates.append(rate)
            jitters.append(jitter)

            udp_lost += lost
            udp_total += total

        except Exception as exc:
            errors.append(f"UDP UE-{i}: {exc}")

        ping = (d / f"ping-{i}.txt").read_text()

        rtts.extend(
            float(x) for x in
            re.findall(r"time=([\d.]+)\s*ms", ping)
        )

        m = re.search(
            r"(\d+) packets transmitted, (\d+) received",
            ping
        )

        if m:
            tx += int(m[1])
            rx += int(m[2])
        else:
            errors.append(f"Missing ping summary: UE-{i}")

    rtts.sort()

    row = {
        "UE": n,
        "PDU_sessions": len(
            (d / "interfaces.txt").read_text().splitlines()
        ),
        "UDP_offered_Mbps": n,
        "valid_UDP_flows": len(rates),
        "UDP_received_Mbps": round(sum(rates), 3),
        "UDP_loss_pct": round(
            100 * udp_lost / udp_total, 3
        ) if udp_total else None,
        "UDP_jitter_ms": round(
            statistics.mean(jitters), 3
        ) if jitters else None,
        "Safety_RTT_mean_ms": round(
            statistics.mean(rtts), 3
        ) if rtts else None,
        "Safety_RTT_P95_ms": round(
            rtts[math.ceil(0.95 * len(rtts)) - 1], 3
        ) if rtts else None,
        "Safety_ICMP_loss_pct": round(
            100 * (tx - rx) / tx, 3
        ) if tx else None,
        "errors": len(errors)
    }

    rows.append(row)

    print(f"\n========== {n} UE ==========")

    for key, value in row.items():
        print(f"{key:26s}: {value}")

    for error in errors:
        print("WARNING:", error)

with open("results-retest/summary.csv", "w") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("\nSaved: results-retest/summary.csv")
