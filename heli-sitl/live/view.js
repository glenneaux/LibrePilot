import * as T from '/three.js'
const $=id=>document.getElementById(id), pi=Math.PI, clamp=(x,a=-1,b=1)=>Math.min(b,Math.max(a,x))
let renderer
try {renderer=new T.WebGLRenderer({antialias:true})} catch(e) {
  $('err').textContent='WebGL unavailable. Enable hardware acceleration and reload.';throw e
}
document.body.prepend(renderer.domElement)
const scene=new T.Scene(), camera=new T.PerspectiveCamera(38,1,.01,550)
function resize(){
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.5))
  renderer.setSize(innerWidth,innerHeight)
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix()
}
onresize=resize;resize()
scene.background=new T.Color(0x91cff2)
scene.fog=new T.FogExp2(0xd8edf0,.010)
scene.add(new T.HemisphereLight(0xfffaff,0x84946e,2))
const sun=new T.DirectionalLight(0xffefd3,2.1)
sun.position.set(5,8,3);scene.add(sun)
const V=T.Vector3
function mesh(parent,geometry,color,x,y,z){
  const m=new T.Mesh(geometry,color.isMaterial?color:new T.MeshStandardMaterial({color}))
  m.position.set(x,y,z);parent.add(m);return m
}
const box=(p,c,x,y,z,w,h,d)=>mesh(p,new T.BoxGeometry(w,h,d),c,x,y,z)
function oval(p,c,x,y,z,w,h,d){
  const m=mesh(p,new T.SphereGeometry(1,28,16),c,x,y,z)
  m.scale.set(w,h,d);return m
}
function rod(p,c,r,from,to){
  const a=new V(...from),b=new V(...to),mid=a.clone().lerp(b,.5)
  const m=mesh(p,new T.CylinderGeometry(r,r,a.distanceTo(b),10),c,...mid)
  m.quaternion.setFromUnitVectors(new V(0,1,0),b.sub(a).normalize());return m
}
function disc(p,c,r,y,inner=0){
  const m=mesh(p,new T.RingGeometry(inner,r,80),c,0,y,0)
  m.rotation.x=-pi/2;return m
}
const cream=0xfff8d9,orange=0xff5408,black=0x171f26,steel=0x9faeb5
box(scene,0x78954a,0,-.06,0,800,.1,800)
box(scene,0x546168,0,-.03,0,4,.05,28)
for(let i=-13;i<=13;i++) if(Math.abs(i)>1) box(scene,cream,0,-.004,i,.04,.001,.5)
for(let s of [-1,1])box(scene,cream,1.9*s,-.004,0,.045,.001,28)
disc(scene,0x37444a,1.1,-.003)
disc(scene,0xffc33a,1.06,-.002,.99)
disc(scene,cream,.65,-.002,.63)
for(let s of [-1,1])box(scene,cream,s*.19,-.001,0,.08,.001,.66)
box(scene,cream,0,-.001,0,.36,.001,.08)
let seed=123
const rand=()=>((seed=seed*16807%2147483647)/2147483647)
for(let i=0;i<45;i++){
  const a=i*2.4,r=65+rand()*55,h=10+rand()*26
  mesh(scene,new T.ConeGeometry(18+rand()*25,h,8),i%2?0x587b83:0x4f7269,r*Math.sin(a),h/2-1,r*Math.cos(a))
}
const trees=new T.InstancedMesh(new T.ConeGeometry(1,1,7),new T.MeshStandardMaterial(),350)
for(let i=0;i<350;i++){
  const a=i*2.4,r=21+rand()*42,h=2+rand()*7
  trees.setMatrixAt(i,new T.Matrix4().makeScale(h*.22,h,h*.22).setPosition(r*Math.sin(a),h/2,r*Math.cos(a)))
  trees.setColorAt(i,new T.Color(i%2?0x2c5644:0x406849))
}
scene.add(trees)
for(let i=0;i<3;i++){
  box(scene,0xabb7af,-14,1.55,i*7-9,6,3.1,6)
  box(scene,0x425968,-10.98,1.3,i*7-9,.05,2.6,4.9)
  box(scene,0x455767,-14,3.2,i*7-9,6.5,.2,6.5)
}
rod(scene,steel,.038,[4,0,-4],[4,3,-4])
for(let i=0;i<6;i++)rod(scene,i%2?cream:orange,.18-i*.018,[4+i*.19,3-i*.04,-4],[4.19+i*.19,2.96-i*.04,-4])
const heli=new T.Group(), rotor=new T.Group(),tail=new T.Group()
scene.add(heli);heli.add(rotor,tail)
const glass=new T.MeshStandardMaterial({color:0x152f47,metalness:.42,roughness:.16})
oval(heli,orange,0,0,-.053,.069,.075,.17)
oval(heli,glass,0,.023,-.106,.065,.059,.119)
oval(heli,black,0,-.033,-.035,.062,.042,.129)
box(heli,black,0,.01,.048,.068,.067,.116)
rod(heli,black,.009,[0,.016,.05],[0,.041,.485])
rod(heli,steel,.005,[0,.038,0],[0,.127,0])
rod(heli,black,.023,[0,.077,0],[0,.084,0])
rod(heli,orange,.012,[0,.115,0],[0,.13,0])
box(heli,orange,0,.054,.457,.007,.15,.046).rotation.x=.33
box(heli,orange,0,.04,.356,.137,.005,.038)
for(let s of [-1,1]){
  rod(heli,cream,.004,[.068*s,-.014,-.078],[.068*s,.012,-.01])
  rod(heli,cream,.004,[.068*s,.012,-.01],[.051*s,.023,.055])
  rod(heli,black,.004,[.045*s,-.046,.064],[0,.03,.31])
  rod(heli,steel,.002,[.019*s,.06,0],[.009*s,.12,0])
  rod(heli,black,.005,[s*.066,-.103,.109],[s*.066,-.103,-.134])
  rod(heli,black,.005,[s*.066,-.103,-.134],[s*.066,-.088,-.16])
  for(let z of [.063,-.084])rod(heli,cream,.006,[s*.066,-.103,z],[s*.02,-.029,z])
  box(rotor,black,s*.18,0,0,.36,.004,.032)
  box(rotor,cream,s*.336,.0001,0,.046,.005,.033)
  box(rotor,orange,s*.297,0,0,.014,.006,.033)
  box(tail,black,0,s*.036,0,.004,.072,.014)
  box(tail,orange,0,s*.064,0,.005,.015,.015)
}
rotor.position.y=.123;tail.position.set(.024,.042,.471)
const blur=disc(heli,new T.MeshBasicMaterial({transparent:true,opacity:0,side:T.DoubleSide,depthWrite:false,color:0xeaf2ff}),.36,.122,.04)
const shadow=disc(scene,new T.MeshBasicMaterial({color:0x07111b,transparent:true,opacity:.44}),.24,.001)
shadow.scale.x=.5
let state,keys={},sticks=[0,0,0,0],held=[false,false],view=0,zoom=1,az=1.05,el=.29
const ws=new WebSocket('ws://'+location.host+'/flight')
function send(v){if(ws.readyState===1)ws.send(JSON.stringify(v))}
function reset(){sticks.fill(0);keys={};send('reset')}
function change(v){view=v;$('cam').textContent=['Pilot','Chase','Orbit'][v];zoom=1}
$('cam').onclick=()=>change((view+1)%3)
$('reset').onclick=reset
$('motor').onclick=()=>send('motor')
$('pause').onclick=()=>send('toggle')
const shortcut={Space:'motor',KeyP:'pause',KeyC:'cam',KeyR:'reset'}
onkeydown=e=>{
  if(e.code in shortcut||e.code.startsWith('Arrow'))e.preventDefault()
  if(e.repeat)return
  keys[e.code]=true
  if(shortcut[e.code])$(shortcut[e.code]).click()
  if(e.code==='KeyH')sticks[3]=.43
}
onkeyup=e=>keys[e.code]=false
onblur=()=>{keys={};sticks.fill(0,0,3);if(state?.motor)send('pause')}
const axis=(a,b)=>Number(!!keys[a])-Number(!!keys[b])
for(const [i,id] of [[0,'right'],[2,'left']]){
  const node=$(id)
  function move(e){
    if(!node.hasPointerCapture(e.pointerId))return
    const r=node.getBoundingClientRect()
    sticks[i]=clamp((e.clientX-r.left)*2/r.width-1)
    sticks[i+1]=clamp(((e.clientY-r.top)*2/r.height-1)*(i?-1:1))
  }
  node.onpointerdown=e=>{held[i/2]=true;node.setPointerCapture(e.pointerId);move(e)}
  node.onpointermove=move
  node.onlostpointercapture=()=>held[i/2]=false
}
const canvas=renderer.domElement
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);if(view!==2)change(2)}
canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){az-=e.movementX*.008;el=clamp(el+e.movementY*.006,-1.3,1.4)}}
canvas.onwheel=e=>zoom=clamp(zoom*Math.exp(e.deltaY*.001),.45,4)
setInterval(()=>{
  if(!held[0]){
    sticks[0]+=(axis('ArrowRight','ArrowLeft')*.32-sticks[0])*.23
    sticks[1]+=(axis('ArrowDown','ArrowUp')*.32-sticks[1])*.23
  }
  if(!held[1]){
    sticks[2]+=(axis('KeyD','KeyA')*.36-sticks[2])*.3
    sticks[3]=clamp(sticks[3]+axis('KeyW','KeyS')*.005)
  }
  for(const [i,id] of [[0,'right'],[2,'left']]){
    const dot=$(id).firstElementChild
    dot.style.left=50+49*sticks[i]+'%'
    dot.style.top=50+(i?-49:49)*sticks[i+1]+'%'
  }
  $('coll').textContent=Math.round(100*sticks[3])+'%'
  send(sticks)
},25)
ws.onclose=e=>{$('link').textContent=e.reason||'Disconnected • reload to reconnect';$('motor').disabled=true;state=null}
ws.onmessage=e=>{
  const s=JSON.parse(e.data)
  $('mode').textContent=s.mode
  $('link').textContent=(s.hitl?'HITL live':s.mode==='Paused'?'HITL paused':'HITL idle')+(s.gcs?'  •  UAVTalk connected':'  •  Waiting for telemetry')
  $('motor').disabled=!s.hitl||!s.gcs||['Paused','Crash'].includes(s.mode)
  if(!s.pos)return
  if(state&&state.epoch!==s.epoch)sticks.fill(0)
  state=s
  $('motor').textContent=s.motor?'Cut motor':'Start motor'
  $('pause').textContent=s.mode==='Paused'?'Resume':'Pause'
  $('guide').textContent=s.mode==='Crash'?'Press R to restart':s.motor?'Try 46–48% to lift, then trim near 43%':'Start motor, then raise collective slowly'
  $('rpm').textContent=Math.round(s.rpm)
  $('alt').textContent=s.alt.toFixed(2)
  $('vz').textContent=(-s.vel[2]).toFixed(2)
  $('dials').innerHTML='<small>Roll / pitch °</small>True '+s.angles.slice(0,2).map(x=>x.toFixed(1)).join(' / ')+'<br>FW '+s.estimate.map(x=>x.toFixed(1)).join(' / ')+'<br>'+s.speed.toFixed(2)+'×  •  '+s.t.toFixed(1)+' s'
}
let last=0
function render(now){
  requestAnimationFrame(render)
  const dt=Math.min(.05,(now-last)/1000);last=now
  const s=state
  if(s){
    heli.position.set(s.pos[1],s.alt+.108,-s.pos[0])
    heli.quaternion.set(s.q[2],-s.q[3],-s.q[1],s.q[0])
    if(s.hitl&&s.mode!=='Paused'&&s.mode!=='Crash'){
      rotor.rotation.y-=dt*s.rpm*pi/30
      tail.rotation.x+=dt*s.rpm*pi/7
    }
    blur.material.opacity=.15*clamp(s.rpm/1400,0,1)
    shadow.position.set(heli.position.x,.001,heli.position.z)
    shadow.rotation.z=heli.rotation.y
    shadow.material.opacity=.5/(1+s.alt*.72)
  }
  const target=heli.position.clone()
  if(view===0){
    camera.position.set(1.32,.31,.91)
    target.z+=.09
    camera.fov=clamp(46*zoom*Math.max(1,1.4/camera.aspect)/camera.position.distanceTo(target),5,85)
  }else{
    const a=view===1?-(s?.heading||0)*pi/180:az,h=view===1?.22:el
    camera.position.set(Math.sin(a)*Math.cos(h),Math.sin(h),Math.cos(a)*Math.cos(h)).multiplyScalar(zoom*(view===1?2:1.36)).add(target)
    camera.position.y=Math.max(.04,camera.position.y)
    camera.fov=38
  }
  camera.updateProjectionMatrix();camera.lookAt(target);renderer.render(scene,camera)
}
requestAnimationFrame(render)
