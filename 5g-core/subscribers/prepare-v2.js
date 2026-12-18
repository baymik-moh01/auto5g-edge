const d = db.getSiblingDB("free5gc");

const subscribers = [
    "imsi-001010000000001",
    "imsi-001010000000002"
];

const telemetry = { sst: 1, sd: "000001" };
const safety = { sst: 2, sd: "000002" };

const tKey = "01000001";
const sKey = "02000002";

const tDnn = "auto5g-telemetry";
const sDnn = "auto5g-safety";

const am = d.getCollection(
    "subscriptionData.provisionedData.amData"
);

const sm = d.getCollection(
    "subscriptionData.provisionedData.smData"
);

const selection = d.getCollection(
    "subscriptionData.provisionedData.smfSelectionSubscriptionData"
);

const policy = d.getCollection(
    "policyData.ues.smData"
);

const charging = d.getCollection(
    "policyData.ues.chargingData"
);

const plans = [];

for (const ueId of subscribers) {
    const q = { ueId, servingPlmnId: "00101" };

    const a = am.findOne(q);
    const m = sm.findOne({
        ...q,
        "singleNssai.sst": 1,
        "singleNssai.sd": "000001"
    });
    const s = selection.findOne(q);
    const p = policy.findOne({ ueId });

    assert(a && m && s && p, "Missing baseline: " + ueId);
    assert(m.dnnConfigurations[tDnn]);
    assert(s.subscribedSnssaiInfos[tKey]);
    assert(p.smPolicySnssaiData[tKey]);

    assert(!m.dnnConfigurations[tDnn].staticIpAddress,
        "Unexpected static IP configuration");

    const records = charging.find({
        ...q,
        snssai: tKey,
        dnn: "",
        filter: ""
    }).toArray();

    assert(records.length > 0, "Missing charging configuration");

    const configs = records.map(r => {
        const c = {
            ...q,
            snssai: sKey,
            dnn: "",
            filter: ""
        };

        for (const k of [
            "chargingMethod", "quota", "unitCost", "qosRef"
        ]) {
            if (r[k] !== undefined) c[k] = r[k];
        }

        return c;
    });

    assert(configs.every(c =>
        EJSON.stringify(c) === EJSON.stringify(configs[0])
    ), "Ambiguous charging configuration: " + ueId);

    const newSession = {
        ...m,
        singleNssai: safety,
        dnnConfigurations: {
            [sDnn]: m.dnnConfigurations[tDnn]
        }
    };

    delete newSession._id;

    plans.push({
        ueId, q, a, s, p, newSession,
        chargingConfig: configs[0]
    });
}

print("PASS: Preflight validation for both subscribers");

for (const x of plans) {
    am.updateOne(
        { _id: x.a._id },
        { $addToSet: { "nssai.singleNssais": safety } }
    );

    sm.updateOne(
        {
            ...x.q,
            "singleNssai.sst": 2,
            "singleNssai.sd": "000002"
        },
        { $setOnInsert: x.newSession },
        { upsert: true }
    );

    selection.updateOne(
        { _id: x.s._id },
        {
            $set: {
                ["subscribedSnssaiInfos." + sKey]: {
                    dnnInfos: [{ dnn: sDnn }]
                }
            }
        }
    );

    policy.updateOne(
        { _id: x.p._id },
        {
            $set: {
                ["smPolicySnssaiData." + sKey]: {
                    snssai: safety,
                    smPolicyDnnData: {
                        [sDnn]: { dnn: sDnn }
                    }
                }
            }
        }
    );

    charging.updateOne(
        { ...x.q, snssai: sKey, dnn: "", filter: "" },
        { $setOnInsert: x.chargingConfig },
        { upsert: true }
    );

    print("PASS: V2 provisioning for " + x.ueId);
}
