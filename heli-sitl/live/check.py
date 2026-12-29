import asyncio, json, time, websockets
async def check(session,gcs,fw):
    async with websockets.connect('ws://127.0.0.1:8765/flight',origin='http://127.0.0.1:8765') as ws:
        start=time.monotonic()
        prev=-1
        started=False
        peaks=[0.,0.,0.]
        max_error=0.
        while time.monotonic()-start<55:
            s=json.loads(await asyncio.wait_for(ws.recv(),4))
            if 'rpm' not in s: continue
            t=s['t']
            if s['hitl'] and t>0:
                peaks=[max(v,abs(a)) for v,a in zip(peaks,s['angles'])]
                max_error=max(max_error,abs(s['angles'][0]-s['estimate'][0]))
            if int(time.monotonic()-start)>prev:
                prev=int(time.monotonic()-start)
                print(prev,*(round(s[k],2) if isinstance(s[k],float) else s[k] for k in ['mode','t','speed','alt','rpm','gcs','panel']),*[round(v,3) for v in s['angles']+s['out']],flush=True)
            if not started and s['panel'] and s['gcs']:
                await ws.send('"motor"')
                started=True
            await ws.send(json.dumps([.15 if 8<t<8.65 else 0,-.13 if 10<t<10.6 else 0,
                .2 if 12<t<12.6 else 0,0 if t<3.5 else .48 if t<6.2 else .44]))
            if t>15:
                print('Peak angles',peaks,'maximum roll error with 30 degree display offset',max_error,flush=True)
                assert s['alt']>.25 and s['armed'] and s['hitl'] and s['gcs']
                assert peaks[0]>3 and peaks[1]>3 and peaks[2]>10 and max_error<5
                await ws.send('"toggle"')
                for _ in range(30):
                    s=json.loads(await asyncio.wait_for(ws.recv(),3))
                    if s['mode']=='Paused': break
                assert s['mode']=='Paused'
                await ws.send('"reset"')
                for _ in range(90):
                    s=json.loads(await asyncio.wait_for(ws.recv(),3))
                    if s['epoch']: break
                assert s['epoch'] and s['rpm']<10 and not s['motor']
                gcs.kill()
                await asyncio.sleep(.6)
                for _ in range(60):
                    s=json.loads(await asyncio.wait_for(ws.recv(),3))
                    if not s['hitl']: break
                assert not s['hitl']
                frozen=s['seq']
                for _ in range(12): s=json.loads(await asyncio.wait_for(ws.recv(),3))
                assert s['seq']==frozen and fw.poll() is None and gcs.poll() is not None
                print('GCS removed, firmware alive, loop frozen at',frozen)
                return
        raise RuntimeError("Flight did not complete")
