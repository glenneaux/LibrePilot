"""Replay Rotorflight's motor/collective schedule, closing attitude control with simposix."""
import csv, math, os, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "heli"))
from heli_model import euler, load_model
elf = Path(sys.argv[2]).resolve()
with open(sys.argv[3]) as stream:
    rf = list(csv.DictReader(stream))
assert len(rf) >= 270 and float(rf[1]["t"]) == .1
model = load_model("blade360")
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(4)
sock.connect(("127.0.0.1",9015))

def run(proc, writer):
    for i in range(13500):
        t = i * .002
        u = rf[i//50]
        thr, coll = float(u["throttle"]), float(u["mix_coll"])
        roll, pitch = .30 * (21 <= t < 22), -.30 * (23 <= t < 24)
        angles = list(map(math.degrees, euler(model.q)))
        data = (i,*model.q,*angles,*map(math.degrees,model.rates),*model.pos,*model.vel,roll,pitch,coll)
        sock.send(struct.pack("<20f", *data))
        reply = struct.unpack("<13f",sock.recv(128))
        seq,x,y,z,dt,armed,chain,r,p,rr,pr,gcs,rx = reply
        if seq != i or not all(map(math.isfinite, (*data,*reply))):
            raise RuntimeError((i,reply))
        if i % 10 == 0:
            writer.writerow([t,model.altitude,*angles,model.rotor_rpm,x,y,z,dt,armed,chain,r,p,rr,pr,gcs,rx])
        if i % 500 == 0:
            print(round(t),*[round(v,3) for v in [model.altitude,*angles,x,y,z,dt,armed,chain,r,p]],flush=True)
        if t > 18 and (not chain or armed != 2 or abs(dt-2)>.001):
            raise RuntimeError(("stabilization inactive",reply))
        for _ in range(8):
            model.step(.00025,thr,x,y,z,coll)
    if proc.poll() is not None:
        raise RuntimeError("SITL exited")

with tempfile.TemporaryDirectory() as tmp, open(sys.argv[4],"w",newline="") as out:
    writer=csv.writer(out)
    writer.writerow("t,alt_m,roll_deg,pitch_deg,yaw_deg,rotor_rpm,x,y,z,dt_ms,armed,chain,roll_sp,pitch_sp,roll_rate_sp,pitch_rate_sp,gcs,rx".split(","))
    proc=subprocess.Popen([str(elf)],cwd=tmp,env=dict(os.environ,LP_HELI_SITL="1"))
    try:
        time.sleep(2)
        run(proc,writer)
    finally:
        proc.terminate()
        proc.wait(timeout=5)
