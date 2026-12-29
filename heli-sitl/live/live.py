"""Local flight loop. No hardware interfaces, remote control endpoint or network assets."""
import asyncio, csv, http, json, math, os, queue, socket, struct, subprocess, sys, tempfile, threading, time
from pathlib import Path
from contextlib import ExitStack

HERE = Path(__file__).resolve().parent
LP = Path.home()/'lp-sitl'
LIB = LP/'build/live'
sys.path[:0] = [str(LIB/'usr/lib/python3/dist-packages'), str(HERE.parents[1]/'rotorflight-sim/heli')]
import websockets
from heli_model import euler, load_model

clock = time.monotonic
actions = queue.SimpleQueue()
controls = (0,0,0,0)
heartbeat = 0
client = None
state = {}
stop = threading.Event()
failure = []
live = '--test' not in sys.argv
session = Path(tempfile.mkdtemp(prefix='flight-',dir=HERE))
print("Session",session,flush=True)
DT = .005

def xp9(m, angles, pilot):
    def group(code,*v):
        return struct.pack('<I8f',code,*v,*([0.]*(8-len(v))))
    n,e,d=m.pos
    u,v,w=m.vel
    x,y,z=m.specific_force
    # In the integration test only, corrupt display roll to catch truth feedback.
    display_roll=angles[0] if live else angles[0]+30.
    return (b'DATA\x00'+group(18,angles[1],display_roll,angles[2])+
            group(17,m.rates[1],m.rates[0],m.rates[2])+group(21,e,-d,-n,v,-w,-u)+
            group(4,0,0,0,0,-z/9.80665,x/9.80665,y/9.80665)+group(100,*pilot))

def run():
    global state
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as xp, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as panel, (session/'flight.csv').open('w') as log:
        xp.bind(('127.0.0.1',49000))
        xp.settimeout(.08)
        xp_time=-10
        panel.bind(('127.0.0.1',9022))
        panel.setblocking(False)
        csvout=csv.writer(log)
        csvout.writerow("wall t speed mode rpm alt n e vn ve climb roll pitch yaw stickR stickP stickY stickC outR outP outY outC armed gcs panel fwRoll fwPitch seq".split())
        m=load_model('blade360')
        paused=motor=crashed=False
        t=spool=0.
        count=epoch=0
        panel_time=-10
        speed=0
        origin=goal=last=clock()
        base=0
        for_seq=0
        angles=[0.,0.,0.]
        x=y=z=c=dt=gcs=armed=rx=ys=0
        ready=False
        while not stop.is_set():
            now=clock()
            if now < goal:
                time.sleep(goal-now)
            now=clock()
            if now-goal>.06: goal=now
            goal+=DT
            if now-last>=1:
                speed=(count-base)*DT/(now-last)
                base,last=count,now
                log.flush()
            try:
                msg,addr=panel.recvfrom(64)
                if msg in (b'status',b'toggle',b'reset'):
                    if msg!=b'status': actions.put(msg.decode())
                    panel_time=now
                    label='Paused' if paused else ('Crash' if crashed else 'Sim')
                    panel.sendto(f'{label}  {m.rotor_rpm:.0f} rpm  {max(0,m.altitude):.1f} m'.encode(),addr)
            except BlockingIOError:
                pass
            while not actions.empty():
                a=actions.get()
                if a=='reset':
                    m=load_model('blade360')
                    motor=paused=crashed=False
                    t=spool=0.
                    epoch+=1
                if a=='toggle' and not crashed: paused=not paused
                if a=='pause': paused=True
                if a=='motor' and not crashed and not paused:
                    motor=not motor
            if now-heartbeat>.55 and (motor or m.rotor_rpm>100): paused=True
            if paused or crashed:
                goal=now+.02
            roll,pitch,yaw,coll=controls if motor else (0,0,0,0)
            if not (paused or crashed):
                # A manual throttle channel below zero lets simposix initialise arming.
                throttle=spool*.6634 if spool>0 else -1
                angles=list(map(math.degrees,euler(m.q)))
                pilot=(for_seq,roll,pitch,coll,yaw,throttle,float(motor),epoch)
                xp.sendto(xp9(m,angles,pilot),('127.0.0.1',6756))
                try:
                    packet,peer=xp.recvfrom(128)
                    if peer!=('127.0.0.1',6756) or len(packet)!=60: continue
                    reply=struct.unpack('<15f',packet)
                    if reply[0]!=for_seq: continue
                except socket.timeout:
                    state={**state,'mode':'Waiting for HITL','hitl':False,'speed':0,'t':t,'seq':for_seq}
                    continue
                xp_time=now
                seq,x,y,z,dt,armed,chain,r,p,rr,pr,gcs,rx,c,ys=reply
                if seq!=for_seq or not all(map(math.isfinite,reply)):
                    raise RuntimeError('Invalid simposix reply')
                for_seq=(for_seq+1)%1000000
                count+=1
                ready=armed==2 and chain and abs(dt-5)<.001
                if ready and motor: spool=min(1,spool+DT/3)
                else: spool=0
                # Normalized cyclic travel. ESC is simulated.
                for _ in range(10):
                    m.step(.0005,spool*.6634,x,y,z,c if ready else 0.)
                if motor or m.rotor_rpm>30: t+=DT
                if m.on_ground and (max(abs(angles[0]),abs(angles[1]))>44 or (m.touchdown_speed or 0)>4):
                    crashed=True
                    motor=False
                if count%4 and not crashed: continue
            angles=list(map(math.degrees,euler(m.q)))
            mode='Crash' if crashed else 'Paused' if paused else 'Ready' if not motor else 'Starting' if not ready else 'Spooling' if spool<1 else 'Flying' if not m.on_ground else 'On skids'
            state=dict(t=t,mode=mode,epoch=epoch,motor=motor,rpm=m.rotor_rpm,alt=max(0,m.altitude),pos=m.pos,
                       vel=m.vel,q=m.q,angles=angles,speed=speed,sticks=[roll,pitch,yaw,coll],
                       out=[x,y,z,c],armed=armed==2,gcs=gcs==3,panel=now-panel_time<1.5,
                       dt=dt,heading=angles[2],hitl=now-xp_time<.8,estimate=[rx,ys],seq=for_seq)
            csvout.writerow([round(now-origin,3),round(t,3),round(speed,3),mode,m.rotor_rpm,m.altitude,
                *m.pos[:2],*m.vel[:2],-m.vel[2],*angles,roll,pitch,yaw,coll,x,y,z,c,armed,gcs,state['panel'],rx,ys,for_seq])

def worker():
    try: run()
    except Exception as e:
        failure.append(e)
        stop.set()

async def browser(ws,path):
    global controls,heartbeat,client
    if path!='/flight' or client is not None:
        await ws.close(4000,'Close the other flight tab')
        return
    client=ws
    async def feed():
        while not stop.is_set():
            if state: await ws.send(json.dumps(state,allow_nan=False))
            await asyncio.sleep(.019)
    task=asyncio.create_task(feed())
    try:
        async for msg in ws:
            u=json.loads(msg)
            if isinstance(u,list) and len(u)==4 and all(type(k) in (float,int) and abs(k)<=1 for k in u):
                controls=tuple(u)
                heartbeat=clock()
            elif u in ('reset','motor','pause','toggle'):
                actions.put(u)
    except (ValueError,websockets.ConnectionClosed): pass
    finally:
        task.cancel()
        if state.get('motor'): actions.put('pause')
        controls=(0,0,0,0)
        client=None

async def page(path,headers):
    if headers.get('Host') not in ('localhost:8765','127.0.0.1:8765'):
        return http.HTTPStatus.FORBIDDEN,[],b''
    if path=='/flight': return None
    files={'/':HERE/'index.html','/view.js':HERE/'view.js','/three.js':LIB/'package/build/three.module.min.js'}
    if path not in files: return http.HTTPStatus.NOT_FOUND,[],b''
    return http.HTTPStatus.OK,[('Content-Type','text/html; charset=utf-8' if path=='/' else 'text/javascript'),
        ('Cache-Control','no-store'),('X-Frame-Options','DENY')],files[path].read_bytes()

def terminate(proc):
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(3)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()

async def main():
    env=dict(os.environ,LP_HELI_SITL='1',LP_LIVE_3D='1')
    async with websockets.serve(browser,'127.0.0.1',8765,origins=['http://localhost:8765','http://127.0.0.1:8765'],process_request=page,max_size=256,compression=None):
        with ExitStack() as stack:
            def launch(command,name):
                stream=stack.enter_context((session/name).open('w'))
                proc=subprocess.Popen(command,env=env,cwd=tmp,stdout=stream,stderr=subprocess.STDOUT)
                stack.callback(terminate,proc)
                return proc
            tmp=stack.enter_context(tempfile.TemporaryDirectory())
            fw=launch([LP/'build/firmware/fw_simposix/fw_simposix.elf'],'firmware.log')
            await asyncio.sleep(1.4)
            if not live: env['QT_QPA_PLATFORM']='offscreen'
            gcs=launch(['bash',HERE.parent/'gcs.sh'],'gcs.log')
            th=threading.Thread(target=worker,daemon=True)
            th.start()
            try:
                print('http://localhost:8765  |  Close the live GCS to stop',flush=True)
                if not live:
                    from check import check
                    await check(session,gcs,fw)
                while live and not stop.is_set() and gcs.poll() is None and fw.poll() is None:
                    await asyncio.sleep(.25)
            finally:
                stop.set()
                th.join(2)
            if failure: raise failure[0]
if __name__=='__main__':
    try: asyncio.run(main())
    except KeyboardInterrupt: pass
