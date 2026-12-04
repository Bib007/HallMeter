"""Admin-only mobile calibration. Files and measurement series stay in PC RAM."""
from __future__ import annotations

import secrets
import threading
from flask import Blueprint, request, session, jsonify, render_template_string
from multipoint import MAX_SECONDS, read_csv_bytes, suggest_columns, phone_series, fit_calibration

MAX_UPLOAD = 12_000_000

TEXT = {
    "title": ("Flerpunktkalibrering", "Multipoint calibration"),
    "back": ("Tilbage til måleren", "Back to meter"),
    "intro": ("Kalibrér fra mobilen. HallMeter måler på PC'en, også når du skifter til en anden app.", "Calibrate from your phone. HallMeter records on the PC even when you switch apps."),
    "guide": ("Guide og apps", "Guide and apps"),
    "steps": ("Placér mobilen ved en fast siddeplads. Start PC-målingen her, og start derefter en måling i dB-appen inden for få sekunder. Afspil konstant regnlyd eller pink noise ved mikrofonen. Skift mellem mindst fem behagelige niveauer i uregelmæssig rækkefølge; hold hvert i 10–15 sekunder. Variér testkilden eller fælles mixerindgang, ikke salens master. Mål i 2–10 minutter. Stop telefonens måling og PC-målingen. Eksportér CSV til Filer/Downloads, vend tilbage hertil og upload filen.", "Place the phone at a fixed listening seat. Start PC recording here, then start the sound meter app within a few seconds. Play steady rain sound or pink noise near the microphone. Vary at least five comfortable levels in an irregular sequence; hold each for 10–15 seconds. Adjust the test source or shared mixer input, not the hall master. Record for 2–10 minutes. Stop both measurements. Export the CSV to Files/Downloads, return here and upload it."),
    "note": ("CSV-eksport kan kræve betaling i Decibel X eller SoundMeter X. Vælg tidsserie med løbende dB-tal, ikke en samlet rapport, kumulativ Leq eller lydoptagelse. De konkrete app-formater skal stadig testes.", "CSV export may require payment in Decibel X or SoundMeter X. Export a time series of interval dB readings, not a summary, cumulative Leq or audio recording. Actual app export formats still require testing."),
    "record": ("1 · Mål på PC'en", "1 · Record on PC"),
    "start": ("Start ny måling", "Start new recording"),
    "stop": ("Stop måling", "Stop recording"),
    "upload": ("2 · Upload telefonens CSV", "2 · Upload phone CSV"),
    "send": ("Upload til PC", "Upload to PC"),
    "time": ("Tidskolonne", "Time column"),
    "date": ("Datokolonne (valgfri)", "Date column (optional)"),
    "level": ("dB-kolonne (intervalniveau)", "dB column (interval level)"),
    "format": ("Tidsformat", "Time format"),
    "none": ("Ingen", "None"),
    "seconds": ("Sekunder / Unix", "Seconds / Unix"),
    "milliseconds": ("Millisekunder / Unix", "Milliseconds / Unix"),
    "datetime": ("Dato og klokkeslæt / ISO", "Date and time / ISO"),
    "clock": ("Klokkeslæt / HH:MM:SS", "Time / HH:MM:SS"),
    "compare": ("3 · Sammenlign og godkend", "3 · Compare and apply"),
    "automatic": ("Automatisk synkronisering", "Automatic alignment"),
    "offset": ("Manuel forskydning (sek.)", "Manual offset (sec.)"),
    "calculate": ("Beregn kalibrering", "Calculate calibration"),
    "apply": ("Gem kalibrering", "Apply calibration"),
    "legend": ("Blå: telefon · Grøn: beregnet HallMeter", "Blue: phone · Green: fitted HallMeter"),
    "active": ("Måler", "Recording"),
    "idle": ("Ikke aktiv", "Not recording"),
    "valid": ("gyldige sekunder", "valid seconds"),
    "uploaded": ("CSV modtaget på PC'en", "CSV received on the PC"),
    "good": ("God sammenhæng – kontrollér grafen.", "Good agreement – review the graph."),
    "bad": ("Kalibreringen er ikke god nok til at gemme.", "Calibration is not reliable enough to apply."),
    "ambiguous": ("Tvetydig synkronisering. Kontrollér grafen og prøv manuel forskydning.", "Ambiguous alignment. Inspect the graph and try a manual offset."),
    "stats": ("Stabile par / niveaubånd / forskydning / gennemsnitlig afvigelse", "Stable pairs / level bands / offset / mean absolute error"),
    "confirm": ("Erstat den nuværende kalibrering? Kontrollér bagefter med almindelig tale.", "Replace the current calibration? Verify with normal speech afterwards."),
    "applied": ("Kalibrering sendt til PC'en. Kontrollér niveauet i måleren.", "Calibration sent to the PC. Check the meter reading."),
    "busy": ("Skrivebordets kalibreringsdialog er åben. Luk den først.", "The desktop calibration dialog is open. Close it first."),
    "offline": ("Lydinput mangler eller er ændret. Start en ny måling.", "Audio input is missing or changed. Start a new recording."),
    "record_first": ("Start og stop PC-målingen først.", "Start and stop the PC recording first."),
    "file_first": ("Upload en CSV-fil først.", "Upload a CSV file first."),
    "stale": ("Resultatet er forældet. Beregn igen.", "Result is stale. Calculate again."),
    "missing": ("Vælg en CSV-fil.", "Choose a CSV file."),
    "error": ("Handlingen mislykkedes.", "The action failed."),
    "guide_link": ("Læs hele guiden på GitHub", "Read the full guide on GitHub"),
    "privacy": ("Kun administrator. Måleserier gemmes i PC'ens hukommelse, ikke i skyen. Brug et betroet lokalnet; HTTP er ikke krypteret.", "Administrator only. Measurement series stay in PC memory, not in the cloud. Use a trusted LAN; HTTP is not encrypted."),
}

class MobileCalibration:
    def __init__(self, main):
        self.main = main
        self.lock = threading.RLock()
        self.desktop_open = False
        self.clear()
    def clear(self):
        self.generation = secrets.token_hex(12)
        self.started = False
        self.device = None
        self.headers = []
        self.rows = []
        self.name = ""
        self.result = None
        self.token = None
    def device_key(self):
        return (self.main.current_device_index, self.main.current_device_name, self.main.stream_rate)
    def begin_desktop(self):
        with self.lock:
            if self.desktop_open or (self.started and self.main.recorder.active):
                return False
            self.clear()
            self.desktop_open = True
            return True
    def end_desktop(self):
        with self.lock:
            self.desktop_open = False
    def invalidate(self):
        with self.lock:
            if self.started:
                self.main.recorder.stop()
                self.clear()
    def check(self):
        if self.desktop_open:
            raise ValueError("busy")
        if self.started and (not self.main.connected or self.device != self.device_key()):
            self.invalidate()
            raise ValueError("offline")
    def start(self):
        self.check()
        if not self.main.connected:
            raise ValueError("offline")
        if self.main.recorder.active:
            raise ValueError("record_first")
        self.clear()
        self.device = self.device_key()
        self.main.recorder.start()
        self.started = True
    def state(self):
        self.check()
        r=self.main.recorder
        if self.started and r.active and r.elapsed() >= MAX_SECONDS:
            r.stop()
        return dict(active=self.started and r.active, started=self.started,
                    elapsed=r.elapsed() if self.started else 0,
                    count=len(r.snapshot()) if self.started else 0, maximum=MAX_SECONDS,
                    generation=self.generation, headers=self.headers,
                    file_name=self.name, row_count=len(self.rows),
                    suggestion=suggest_columns(self.headers,self.rows) if self.rows else None)
    def require_stopped(self):
        self.check()
        if not self.started or self.main.recorder.active or len(self.main.recorder.snapshot())<30:
            raise ValueError("record_first")
    def upload(self, raw, filename):
        self.require_stopped()
        headers, rows=read_csv_bytes(raw)
        self.headers,self.rows=headers,rows
        self.name=str(filename).replace("\\","/").rsplit("/",1)[-1][:160]
        self.result=self.token=None
    def analyze(self, data):
        self.require_stopped()
        self.result=self.token=None
        if not self.rows:
            raise ValueError("file_first")
        mode=data.get("mode")
        if mode not in ("seconds","milliseconds","datetime","clock"):
            raise ValueError("CSV_TIME")
        offset=data.get("offset")
        if offset is not None and (type(offset) is not int or not -300<=offset<=300):
            raise ValueError("CSV_TIME")
        series=phone_series(self.rows,data.get("time_col"),data.get("level_col"),mode,data.get("date_col",-1))
        self.result=fit_calibration(self.main.recorder.snapshot(),series,offset)
        self.token=secrets.token_hex(16)
        return dict(self.result, token=self.token)
    def apply(self, token):
        self.require_stopped()
        if not self.result or not self.result["acceptable"] or not isinstance(token,str) or token!=self.token:
            raise ValueError("stale")
        self.main.bridge.calibration_requested.emit(self.result["calibration"])
        self.token=None

def register_mobile_calibration(app, main):
    bp=Blueprint("mobile_calibration",__name__)
    def lang():
        value=request.args.get("lang") or request.cookies.get("hallmeter_language") or main.language
        return "en" if value=="en" else "da"
    def fail(key,status=400):
        return jsonify(error=key),status
    @bp.before_request
    def admin_only():
        if session.get("role")!="admin":
            return fail("admin_required",403)
    @bp.after_request
    def no_cache(response):
        response.headers["Cache-Control"]="no-store"
        return response
    @bp.get("/calibration/multipoint")
    def page():
        language=lang()
        texts={k:v[language=="en"] for k,v in TEXT.items()}
        from multipoint_dialog import ERRORS
        texts.update({k:v[language=="en"] for k,v in ERRORS.items()})
        return render_template_string(PAGE, t=texts, language=language)
    @bp.get("/api/multipoint/state")
    def state():
        try:
            with main.mobile_calibration.lock:
                return jsonify(main.mobile_calibration.state())
        except ValueError as exc:
            return fail(str(exc))
    @bp.post("/api/multipoint/<action>")
    def action(action):
        c=main.mobile_calibration
        try:
            with c.lock:
                c.check()
                if action=="start":
                    c.start()
                elif action=="stop":
                    if not c.started:raise ValueError("record_first")
                    main.recorder.stop()
                elif action=="upload":
                    f=request.files.get("file")
                    if not f or not f.filename or not f.filename.lower().endswith((".csv",".txt")):
                        raise ValueError("missing")
                    c.upload(f.stream.read(MAX_UPLOAD+1),f.filename)
                elif action=="analyze":
                    return jsonify(c.analyze(request.get_json(silent=True) or {}))
                elif action=="apply":
                    c.apply((request.get_json(silent=True) or {}).get("token"))
                else:
                    return fail("error",404)
                return jsonify(c.state())
        except (ValueError,TypeError,OverflowError) as exc:
            return fail(str(exc))
    app.register_blueprint(bp)

PAGE = r"""<!doctype html>
<html lang="{{language}}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HallMeter · {{t.title}}</title><link rel="icon" href="/logo.svg"><link rel="apple-touch-icon" href="/logo.png">
<style>
*{box-sizing:border-box}body{max-width:680px;margin:auto;padding:16px;background:#0d1520;color:#e5edf5;font:16px system-ui,sans-serif}
h1{font-size:23px;margin:12px 0;display:flex;align-items:center;gap:12px}h1 img{width:44px;height:44px}h2{font-size:18px;margin:0 0 12px}p,li{line-height:1.55;color:#b9c9d8}a{color:#8ed8ff}section,details{background:#172231;border:1px solid #2c4054;border-radius:12px;padding:15px;margin:14px 0}summary{font-weight:bold;cursor:pointer}button,input,select{font:inherit;max-width:100%;margin:5px 0;border-radius:7px;padding:10px;border:1px solid #405a70;color:#edf5ff;background:#101b28}button{background:#2dc79a;color:#08261f;font-weight:700;cursor:pointer}button.secondary{background:#263b50;color:#edf5ff}button:disabled{opacity:.45;cursor:default}label{display:block;color:#c4d2e0;margin:8px 0}select,input[type=file],input[type=number]{width:100%}input[type=checkbox]{width:auto}progress{width:100%;height:12px;accent-color:#2dc79a}canvas{width:100%;height:210px;background:#101b28;border-radius:8px}#message{white-space:pre-wrap;overflow-wrap:anywhere;min-height:22px}#report{white-space:pre-wrap;overflow-wrap:anywhere}.apps a{display:inline-block;margin:4px 8px 4px 0}.muted{font-size:.85rem}nav{display:flex;justify-content:space-between}
</style></head><body>
<nav><a href="/">{{t.back}}</a><span><a href="?lang=da">Dansk</a> · <a href="?lang=en">English</a></span></nav>
<h1><img src="/logo.svg" alt="">HallMeter · {{t.title}}</h1><p>{{t.intro}}</p>
<details open><summary>{{t.guide}}</summary><p>{{t.steps}}</p>
<div class="apps"><strong>NoiseLedger</strong><br><a href="https://apps.apple.com/dk/app/id6450401003" target="_blank" rel="noopener">iPhone / App Store</a><a href="https://play.google.com/store/apps/details?id=cz.lapnito.noiseledger" target="_blank" rel="noopener">Android / Google Play</a></div>
<div class="apps"><strong>Decibel X</strong><br><a href="https://apps.apple.com/dk/app/decibel-x-db-sound-level-meter/id448155923" target="_blank" rel="noopener">iPhone / App Store</a><a href="https://play.google.com/store/apps/details?id=com.skypaw.decibel" target="_blank" rel="noopener">Android / Google Play</a></div>
<div class="apps"><strong>SoundMeter X</strong><br><a href="https://apps.apple.com/dk/app/soundmeter-x/id1348050232" target="_blank" rel="noopener">iPhone / App Store</a></div>
<p class="muted">{{t.note}}</p><a href="https://github.com/Bib007/HallMeter/blob/feature/multipoint-calibration/docs/multipoint.{{language}}.md" target="_blank" rel="noopener">{{t.guide_link}}</a></details>
<section><h2>{{t.record}}</h2><p id="state" aria-live="polite"></p><progress id="progress" max="600" value="0"></progress><button id="start">{{t.start}}</button> <button class="secondary" id="stop" disabled>{{t.stop}}</button></section>
<section><h2>{{t.upload}}</h2><input id="file" type="file" accept=".csv,.txt,text/csv,text/plain"><button id="send" disabled>{{t.send}}</button><p id="uploaded"></p>
<div id="columns" hidden>
<label>{{t.time}}<select id="time"></select></label><label>{{t.date}}<select id="date"></select></label>
<label>{{t.format}}<select id="format"><option value="seconds">{{t.seconds}}</option><option value="milliseconds">{{t.milliseconds}}</option><option value="datetime">{{t.datetime}}</option><option value="clock">{{t.clock}}</option></select></label>
<label>{{t.level}}<select id="level"></select></label></div></section>
<section><h2>{{t.compare}}</h2><label><input id="auto" type="checkbox" checked> {{t.automatic}}</label><label>{{t.offset}}<input id="offset" type="number" min="-300" max="300" step="1" value="0" disabled></label>
<button id="calculate" disabled>{{t.calculate}}</button><p id="report"></p><canvas id="graph" aria-label="{{t.legend}}"></canvas><p class="muted">{{t.legend}}</p><button id="apply" disabled>{{t.apply}}</button></section>
<p id="message" role="status"></p><p class="muted">{{t.privacy}}</p>
<script>
const t={{t|tojson}}, $=id=>document.getElementById(id);
let state=null,signature='',token=null,points=[],pending=false,sequence=0;
function message(s){$('message').textContent=t[s]||s}
async function api(action,data,form=false){
 const options=data===undefined?{}:{method:'POST',headers:{'X-Requested-With':'AudioMeter'},body:form?data:JSON.stringify(data)};
 if(data!==undefined&&!form)options.headers['Content-Type']='application/json';
 const response=await fetch('/api/multipoint/'+action,options);
 if(response.status===401||response.status===403){location.href='/';throw Error('admin_required')}
 const json=await response.json();if(!response.ok)throw Error(json.error||'error');return json;
}
function invalidate(){token=null;points=[];$('report').textContent='';$('apply').disabled=true;draw()}
function options(el,headers,optional=false){el.replaceChildren();if(optional)el.add(new Option(t.none,'-1'));headers.forEach((h,i)=>el.add(new Option(h,String(i))))}
function update(s){
 state=s;const sig=s.generation+':'+s.file_name+':'+s.row_count+':'+JSON.stringify(s.headers);
 if(sig!==signature){signature=sig;invalidate();$('columns').hidden=!s.headers.length;
 if(s.suggestion){options($('time'),s.headers);options($('level'),s.headers);options($('date'),s.headers,true);
 $('time').value=s.suggestion.time_col;$('level').value=s.suggestion.level_col;$('date').value=s.suggestion.date_col;$('format').value=s.suggestion.mode;}}
 $('state').textContent=(s.active?t.active:t.idle)+' · '+s.elapsed+' / '+s.maximum+' s · '+s.count+' '+t.valid;
 $('progress').max=s.maximum;$('progress').value=s.elapsed;
 $('uploaded').textContent=s.file_name?t.uploaded+': '+s.file_name+' ('+s.row_count+')':'';
 buttons();
}
function buttons(){
 const ready=state&&state.started&&!state.active&&state.count>=30;
 $('start').disabled=pending||!state||state.active;$('stop').disabled=pending||!state||!state.active;
 $('send').disabled=pending||!ready||!$('file').files.length;
 $('calculate').disabled=pending||!ready||!state.headers.length;$('apply').disabled=pending||!token;
}
async function run(fn){if(pending)return;pending=true;sequence++;buttons();try{await fn();message('')}catch(e){message(e.message)}finally{pending=false;buttons()}}
async function refresh(){if(pending)return;const id=sequence;try{const s=await api('state');if(id===sequence&&!pending)update(s)}catch(e){if(id===sequence&&!pending){state=null;buttons();message(e.message)}}}
$('start').onclick=()=>run(async()=>{update(await api('start',{}));$('file').value='';invalidate()});
$('stop').onclick=()=>run(async()=>update(await api('stop',{})));
$('file').onchange=buttons;
$('send').onclick=()=>run(async()=>{const f=new FormData();f.append('file',$('file').files[0]);invalidate();update(await api('upload',f,true))});
$('auto').onchange=()=>{$('offset').disabled=$('auto').checked;invalidate()};
for(const id of ['time','date','format','level','offset'])$(id).onchange=invalidate;
$('calculate').onclick=()=>run(async()=>{invalidate();const r=await api('analyze',{time_col:Number($('time').value),date_col:Number($('date').value),level_col:Number($('level').value),mode:$('format').value,offset:$('auto').checked?null:Number($('offset').value)});
 points=r.preview;token=r.acceptable?r.token:null;
 $('report').textContent=(r.acceptable?t.good:t.bad)+'\n'+t.stats+'\n'+r.stable_count+'/'+r.matched_count+' · '+r.bands+' · '+r.lag+' s · '+r.mae.toFixed(1)+' dB · r='+r.correlation.toFixed(2)+(r.ambiguous?'\n'+t.ambiguous:'');draw()});
$('apply').onclick=()=>{if(token&&confirm(t.confirm))run(async()=>{update(await api('apply',{token}));token=null;$('report').textContent=t.applied;buttons()})};
function draw(){const c=$('graph'),w=c.clientWidth,h=c.clientHeight,d=Math.min(devicePixelRatio||1,2);c.width=w*d;c.height=h*d;const g=c.getContext('2d');g.scale(d,d);if(!points.length||w<50)return;const first=points[0][0],last=points[points.length-1][0],lo=Math.max(0,Math.floor(Math.min(...points.flatMap(p=>p.slice(1)))/10)*10),hi=Math.max(lo+10,Math.ceil(Math.max(...points.flatMap(p=>p.slice(1)))/10)*10);const x=v=>35+(v-first)/Math.max(1,last-first)*(w-45),y=v=>8+(hi-v)/(hi-lo)*(h-32);
 g.font='11px system-ui';for(let v=lo;v<=hi;v+=10){g.strokeStyle='#2b4054';g.beginPath();g.moveTo(35,y(v));g.lineTo(w-10,y(v));g.stroke();g.fillStyle='#a5b7c8';g.fillText(v,4,y(v)+4)}
 for(const [i,color] of [[1,'#61bbff'],[2,'#39d8a6']]){g.strokeStyle=color;g.lineWidth=2;g.beginPath();let prev=null;for(const p of points){if(prev===null||p[0]-prev>2)g.moveTo(x(p[0]),y(p[i]));else g.lineTo(x(p[0]),y(p[i]));prev=p[0]}g.stroke()}
 g.fillStyle='#a5b7c8';g.fillText(first+' s',35,h-5);g.textAlign='right';g.fillText(last+' s',w-10,h-5)}
window.addEventListener('resize',draw);document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});refresh();setInterval(refresh,2000);
</script></body></html>"""
