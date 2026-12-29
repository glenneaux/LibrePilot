import csv, sys, math
def read(path):
    with open(path) as f:
        return {round(float(r["t"])*100):r for r in csv.DictReader(f)}
rf, lp = map(read,sys.argv[1:3])
print("Controller | roll peak | roll 23s | pitch peak | pitch 25.5s | height 24s")
for name,data in [("Rotorflight",rf),("LibrePilot",lp)]:
    def get(i,key):
        value=float(data[i][key])
        assert math.isfinite(value)
        return value
    values=[max(abs(get(i,"roll_deg")) for i in range(2100,2300,10)),
            get(2300,"roll_deg"),max(abs(get(i,"pitch_deg")) for i in range(2300,2500,10)),
            get(2550,"pitch_deg"),get(2400,"alt_m")]
    print(name, *[round(v,2) for v in values])
assert len(lp)==1350
assert all(float(lp[i]["gcs"])==3 for i in range(1800,2700,2)), "GCS not connected during flight"
with open(sys.argv[3],errors="replace") as f:
    samples=[list(map(float,l.split()[-2:])) for l in f if "HeliSITL attitude" in l]
print("Attitude messages received by GCS",len(samples))
assert samples and max(r for r,p in samples)>5 and min(p for r,p in samples)<-5
print("Verified changing roll and pitch in GCS.")
