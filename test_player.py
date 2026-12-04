"""Local browser test-noise player. No downloaded audio or microphone access."""
import math
import secrets
import threading
import time
from flask import Blueprint, jsonify, request, session, render_template_string

class TestPlayer:
    def __init__(self):
        self.lock=threading.RLock()
        self.owner=None
        self.last=0.
        self.level=0
        self.maximum=30
        self.auto=None
    def stop(self):
        self.level=0
        self.auto=None
    def current(self):
        now=time.monotonic()
        if now-self.last>3:
            self.stop()
            self.owner=None
        if self.auto:
            start,sequence=self.auto
            index=int((now-start)//10)
            if index>=len(sequence):self.stop()
            else:self.level=sequence[index]
        return dict(armed=self.owner is not None, level=self.level, maximum=self.maximum, automatic=self.auto is not None)
    def arm(self,owner):
        self.current()
        if self.owner and self.owner!=owner:raise ValueError("occupied")
        if self.owner!=owner:
            self.stop()
            self.owner=owner
        self.last=time.monotonic()
    def beat(self,owner):
        self.current()
        if self.owner!=owner:raise ValueError("not_armed")
        self.last=time.monotonic()
        return self.current()
    def disarm(self,owner):
        if self.owner==owner:
            self.stop()
            self.owner=None
    def command(self,data):
        state=self.current()
        action=data.get("action")
        if action=="stop":self.stop();return self.current()
        if action=="maximum":
            n=data.get("value")
            if type(n) is not int or not 10<=n<=100:raise ValueError("range")
            self.stop();self.maximum=n;return self.current()
        if not state["armed"]:raise ValueError("not_armed")
        if action=="manual":
            n=data.get("value")
            if type(n) is not int or not 0<=n<=self.maximum:raise ValueError("range")
            self.auto=None;self.level=n
        elif action=="auto":
            # 10% increments, then down; ceiling selected explicitly by admin.
            steps=list(range(10,self.maximum+1,10))
            if steps[-1]!=self.maximum:steps.append(self.maximum)
            self.auto=(time.monotonic(),steps+steps[-2::-1])
            self.level=steps[0]
        else:raise ValueError("action")
        return self.current()

def register_player(app,main):
    bp=Blueprint("test_player",__name__)
    @bp.before_request
    def access():
        if session.get("role") not in ("admin","player"):return jsonify(error="admin_required"),403
    @bp.after_request
    def cache(response):
        response.headers["Cache-Control"]="no-store"
        return response
    def language():
        return (request.args.get("lang") or request.cookies.get("hallmeter_language") or main.language)=="en"
    @bp.get("/player")
    def player():
        if session.get("role")!="player":return jsonify(error="player_required"),403
        return render_template_string(PLAYER,en=language())
    @bp.get("/player/control")
    def control():
        if session.get("role")!="admin":return jsonify(error="admin_required"),403
        return render_template_string(CONTROL,en=language())
    @bp.route("/api/player/<action>",methods=["GET","POST"])
    def api(action):
        p=main.test_player
        role=session.get("role")
        try:
            with p.lock:
                if role=="admin":
                    if action=="state" and request.method=="GET":return jsonify(p.current())
                    if action=="command" and request.method=="POST":return jsonify(p.command(request.get_json(silent=True) or {}))
                if role=="player" and request.method=="POST" and action in ("arm","beat","disarm"):
                    owner=session.get("player_id")
                    data=request.get_json(silent=True) or {}
                    # A unique tab key prevents duplicate players with shared cookies.
                    tab=data.get("tab")
                    if not owner or not isinstance(tab,str) or not 8<=len(tab)<=80:raise ValueError("not_armed")
                    key=owner+":"+tab
                    if action=="arm":p.arm(key);return jsonify(p.current())
                    if action=="beat":return jsonify(p.beat(key))
                    if action=="disarm":p.disarm(key);return jsonify(ok=True)
                return jsonify(error="forbidden"),403
        except ValueError as exc:return jsonify(error=str(exc)),409
    app.register_blueprint(bp)

STYLE="""<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="/logo.svg"><style>body{max-width:620px;margin:20px auto;padding:16px;background:#0d1520;color:#e5edf5;font:16px system-ui}a{color:#8ed8ff}section{background:#172231;border:1px solid #2c4054;border-radius:12px;padding:18px;margin:14px 0}button,input{font:inherit;padding:12px;margin:6px;border-radius:8px}button{background:#2dc79a;color:#08261f;border:none;font-weight:bold}button.stop{background:#f36d75;color:#241114}input[type=range]{width:90%}h1 img{vertical-align:middle;width:44px}#status{white-space:pre-wrap}button:disabled{opacity:.5}</style>"""
PLAYER="""<!doctype html><html><head><title>HallMeter Player</title>"""+STYLE+r"""</head><body>
<h1><img src="/logo.svg"> HallMeter · {{'Player' if en else 'Afspiller'}}</h1>
<section><p>{{'Place this device near the microphone. Set its physical volume low first. Arm locally; the administrator controls the test-noise level.' if en else 'Placér enheden ved mikrofonen. Indstil den fysiske lydstyrke lavt først. Aktivér lokalt; administratoren styrer teststøjens niveau.'}}</p>
<button id="arm">{{'Enable audio' if en else 'Aktivér afspiller'}}</button><button id="stop" class="stop">{{'Emergency stop' if en else 'Stop lyd straks'}}</button><p id="status">0%</p></section><button id="logout">{{'Sign out' if en else 'Log ud'}}</button>
<script>
const $=id=>document.getElementById(id);
let ctx=null,source=null,gain=null,timer=null,armed=false,last=0,polling=false;
const tab=Math.random().toString(36).slice(2)+Date.now().toString(36);
async function api(action){const r=await fetch('/api/player/'+action,{method:'POST',headers:{'Content-Type':'application/json','X-Requested-With':'AudioMeter'},body:JSON.stringify({tab})});if(!r.ok)throw Error('Disconnected / not armed');return r.json()}
function silence(){if(gain&&ctx){gain.gain.cancelScheduledValues(ctx.currentTime);gain.gain.setValueAtTime(0,ctx.currentTime)}}
function stop(){armed=false;silence();if(source){try{source.stop()}catch(e){}source=null}if(timer)clearInterval(timer);timer=null;$('status').textContent='0% · stopped';$('arm').disabled=false;api('disarm').catch(()=>{})}
async function arm(){
 $('arm').disabled=true;
 try{
 ctx=ctx||new (window.AudioContext||window.webkitAudioContext)();await ctx.resume();
 // Original generated pink-ish noise: Paul Kellet-style recursive filtering.
 // Normalized to a conservative digital peak; 100% is not hardware volume.
 const n=ctx.sampleRate*8,buffer=ctx.createBuffer(1,n,ctx.sampleRate),a=buffer.getChannelData(0);
 let b0=0,b1=0,b2=0,b3=0,b4=0,b5=0,b6=0,peak=0;
 for(let i=0;i<n;i++){const w=Math.random()*2-1;b0=.99886*b0+w*.0555179;b1=.99332*b1+w*.0750759;b2=.969*b2+w*.153852;b3=.8665*b3+w*.3104856;b4=.55*b4+w*.5329522;b5=-.7616*b5-w*.016898;a[i]=b0+b1+b2+b3+b4+b5+b6+w*.5362;b6=w*.115926;peak=Math.max(peak,Math.abs(a[i]))}
 for(let i=0;i<n;i++)a[i]*=.35/Math.max(peak,1);
 gain=ctx.createGain();gain.gain.value=0;gain.connect(ctx.destination);source=ctx.createBufferSource();source.buffer=buffer;source.loop=true;source.connect(gain);source.start();
 await api('arm');armed=true;last=performance.now();
 async function poll(){if(!armed||polling)return;polling=true;try{const r=await api('beat');if(!armed)return;last=performance.now();gain.gain.cancelScheduledValues(ctx.currentTime);gain.gain.setTargetAtTime(r.level/100,ctx.currentTime,.12);/* Audio-clock watchdog even if network/JS stalls. */gain.gain.setTargetAtTime(0,ctx.currentTime+2,.06);$('status').textContent=r.level+'%'}catch(e){stop()}finally{polling=false}}
 timer=setInterval(()=>{if(performance.now()-last>2500)stop();else poll()},500);poll()
 }catch(e){stop();$('status').textContent=e.message}
}
$('arm').onclick=arm;$('stop').onclick=stop;
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});window.addEventListener('pagehide',stop);
$('logout').onclick=async()=>{stop();await fetch('/api/logout',{method:'POST',headers:{'Content-Type':'application/json','X-Requested-With':'AudioMeter'},body:'{}'});location.href='/'};
</script></body></html>"""
CONTROL="""<!doctype html><html><head><title>HallMeter Player control</title>"""+STYLE+r"""</head><body>
<a href="/calibration/multipoint">{{'Back to calibration' if en else 'Tilbage til kalibrering'}}</a><h1><img src="/logo.svg"> {{'Test-noise control' if en else 'Styring af teststøj'}}</h1>
<section><p>{{'Log in with the player PIN on the device near the microphone and enable audio locally. Check physical output volume and keep the hall empty if possible. Percentages control the generated signal, not SPL or the device master volume.' if en else 'Log ind med afspiller-PIN på enheden ved mikrofonen og aktivér lyd lokalt. Kontrollér fysisk lydstyrke og test helst i en tom sal. Procent styrer testsignalet, ikke dB SPL eller enhedens mastervolumen.'}}</p><p id="status"></p>
<label>{{'Maximum (%)' if en else 'Maksimum (%)'}} <input id="max" type="number" min="10" max="100" step="1" value="30"></label><button id="setmax">{{'Set maximum' if en else 'Indstil maksimum'}}</button>
<label>{{'Manual level' if en else 'Manuelt niveau'}} <input id="level" type="range" min="0" max="30" value="0"></label><button id="manual">{{'Set level' if en else 'Indstil niveau'}}</button>
<button id="auto">{{'Auto · 10% steps / 10 s' if en else 'Auto · 10% trin / 10 sek.'}}</button><button id="stop" class="stop">STOP</button>
<p>{{'Automatic sequence rises to the selected maximum and returns down, then stops. Set a safe maximum before starting.' if en else 'Automatikken stiger til det valgte maksimum, går ned igen og stopper. Indstil et sikkert maksimum før start.'}}</p></section>
<script>
const $=id=>document.getElementById(id);let state=null,busy=false;
async function api(action,value){const r=await fetch(action?'/api/player/command':'/api/player/state',action?{method:'POST',headers:{'Content-Type':'application/json','X-Requested-With':'AudioMeter'},body:JSON.stringify({action,value})}:{});const j=await r.json();if(!r.ok)throw Error(j.error);return j}
function update(s){state=s;$('status').textContent=(s.armed?'Connected':'Not connected')+' · '+s.level+'% · max '+s.maximum+'%'+(s.automatic?' · AUTO':'');$('level').max=s.maximum;$('manual').disabled=!s.armed;$('auto').disabled=!s.armed}
async function command(action,value){if(busy&&action!=='stop')return;busy=true;try{update(await api(action,value))}catch(e){$('status').textContent=e.message}finally{busy=false}}
$('setmax').onclick=()=>{const v=Number($('max').value);if(v<=30||confirm('Confirm safe output level / Bekræft sikkert lydniveau'))command('maximum',v)};
$('manual').onclick=()=>command('manual',Number($('level').value));$('auto').onclick=()=>{if(confirm('Start automatic noise test / Start automatisk test'))command('auto')};$('stop').onclick=()=>command('stop');
async function refresh(){if(!busy)try{update(await api())}catch(e){$('status').textContent=e.message}}refresh();setInterval(refresh,750);
</script></body></html>"""
