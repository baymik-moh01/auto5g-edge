const d = db.getSiblingDB("free5gc");

const source = "imsi-001010000000001";

const targets = Array.from({length: 18}, (_, i) =>
    "imsi-" + String(1010000000003 + i).padStart(15, "0")
);

const collections = [
    "policyData.ues.amData",
    "policyData.ues.chargingData",
    "policyData.ues.smData",
    "subscriptionData.authenticationData.authenticationSubscription",
    "subscriptionData.authenticationData.webAuthenticationSubscription",
    "subscriptionData.identityData",
    "subscriptionData.provisionedData.amData",
    "subscriptionData.provisionedData.smData",
    "subscriptionData.provisionedData.smfSelectionSubscriptionData"
];

const plans = [];

for (const name of collections) {
    const c = d.getCollection(name);
    const records = c.find({ueId: source}).toArray();

    assert(records.length > 0, "Missing source: " + name);

    assert(
        c.countDocuments({ueId: {$in: targets}}) === 0,
        "Target already exists: " + name
    );

    for (const target of targets) {
        for (const original of records) {

            const record = EJSON.parse(EJSON.stringify(original));

            delete record._id;
            record.ueId = target;

            if (record.gpsi) {
                record.gpsi = "msisdn-" + target.replace("imsi-", "");
            }

            if (Array.isArray(record.gpsis) && record.gpsis.length) {
                record.gpsis = [
                    "msisdn-" + target.replace("imsi-", "")
                ];
            }

            for (const config of Object.values(
                record.dnnConfigurations || {}
            )) {
                assert(
                    !config.staticIpAddress ||
                    config.staticIpAddress.length === 0,
                    "Unexpected static IP configuration"
                );
            }

            plans.push({name, record});
        }
    }
}

try {
    for (const p of plans) {
        d.getCollection(p.name).insertOne(p.record);
    }
} catch (error) {
    for (const name of collections) {
        d.getCollection(name).deleteMany({
            ueId: {$in: targets}
        });
    }
    throw error;
}

print("PASS: 18 additional subscribers provisioned");

print("Total subscribers: " + d.getCollection(
    "subscriptionData.authenticationData.authenticationSubscription"
).countDocuments({}));

print("Total session profiles: " + d.getCollection(
    "subscriptionData.provisionedData.smData"
).countDocuments({}));
