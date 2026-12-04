"""HallMeter. Relative level guide, not a calibrated dB SPL instrument."""
from __future__ import annotations

import hmac
import json
import math
import time
import statistics
from collections import deque
from datetime import timedelta
import secrets
import socket
import sys
import threading
import re
import urllib.request
from pathlib import Path

import numpy as np
import sounddevice as sd
from flask import Flask, jsonify, request, session, send_file, make_response
from PyQt6.QtCore import Qt, QObject, QTimer, pyqtSignal, QRectF, QUrl
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QIcon, QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFormLayout, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QSpinBox, QDoubleSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QHeaderView,
    QSystemTrayIcon, QMenu, QCheckBox, QSizeGrip, QSizePolicy, QToolButton,
)
from audio_levels import LevelHistory, LevelProcessor, clamp, status_for, validate_calibration

from version import VERSION
from localization import read_language, translate, web_page
from multipoint import LevelRecorder
from multipoint_dialog import MultipointDialog
from mobile_calibration import MobileCalibration, register_mobile_calibration
from test_player import TestPlayer, register_player

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
SETTINGS_FILE = APP_DIR / "settings.json"
ASSET_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "assets"
RELEASES_URL = "https://github.com/Bib007/HallMeter/releases/latest"
LANGUAGE = read_language(SETTINGS_FILE)

def tr(text):
    return translate(text, LANGUAGE)


def app_icon():
    png = ASSET_DIR / "logo.png"
    return QIcon(str(png if png.exists() else ASSET_DIR / "logo.svg"))

def stable_version(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", value.strip())
    return tuple(map(int, match.groups())) if match else None



WEB_HTML = r"""<!DOCTYPE html>
<html lang="da"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>HallMeter</title><link rel="icon" href="/logo.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/logo.png">
<style>
:root{font-family:system-ui,'Segoe UI',sans-serif;color:#f0f4f8;background:#101419;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;padding:18px;max-width:650px;margin-inline:auto}
h1{font-size:1.45rem;margin:0 0 6px;display:flex;align-items:center;gap:10px}h1 img{width:37px;height:37px;border-radius:9px}h2{font-size:1.02rem;margin:0 0 12px;color:#bdcbd5}
p{color:#aab7c5;font-size:.88rem} .card{background:#1b232c;padding:17px;margin:14px 0;border:1px solid #35414d;border-radius:14px}
.status{font-size:2rem;font-weight:850;text-align:center;margin-top:6px}.number{text-align:center;font-size:4rem;font-variant-numeric:tabular-nums;font-weight:750}
.track{height:24px;border-radius:9px;overflow:hidden;background:#11161b;position:relative;border:1px solid #485563}
.band{position:absolute;top:0;bottom:0}.low{background:#c08b25}.good{background:#19a76b}.high{background:#c9434b}
.current{position:absolute;top:0;bottom:0;width:4px;background:white;box-shadow:0 0 0 2px #101419,0 0 10px #fff}
.legend{display:flex;justify-content:space-between;margin-top:8px;gap:8px;font-size:.8rem;color:#d8e0e7}
input{border:1px solid #4d5c68;border-radius:7px;background:#111820;color:#f4f5f7;padding:9px;font:inherit;min-width:0;width:100%}
button{border:0;background:#45c6e5;color:#07141a;border-radius:7px;padding:9px 12px;font-weight:750;cursor:pointer}
button.secondary{background:#334251;color:white} button.danger{background:#a6363d;color:white}
.row{display:flex;gap:9px;align-items:center;margin:7px 0}.row>*{flex:1}.row>button{flex:0 0 auto}
.marker{display:flex;justify-content:space-between;align-items:center;margin:5px 0;padding:8px 10px;background:#121921;border-radius:8px;gap:10px}
.marker strong{font-weight:650}.marker button{font-size:.8rem}
.small{font-size:.77rem;color:#9babb8}#panel{display:none}#login-error,#problem{color:#ff9da3}
.graph-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}
.graph-head h2{margin:0}.graph-head select{background:#111820;color:#eaf1f7;border:1px solid #4d5c68;border-radius:7px;padding:7px 8px;font:inherit;max-width:135px}
.graph-box{width:100%;height:220px}#history-canvas{display:block;width:100%;height:100%}
.graph-help{margin:9px 0 0;font-size:.76rem;color:#9babb8}
label{display:block;margin-top:10px;margin-bottom:5px;color:#c7d6e0;font-size:.88rem}
input[type=checkbox]{width:auto;accent-color:#45c6e5}.remember{display:flex;align-items:center;gap:8px}
.remember input{width:auto}#waiting,#admin-bar,#admin-only{display:none}
.info{font-size:.8rem;color:#afbdca;line-height:1.45}.hint{border-left:3px solid #45c6e5;padding-left:9px}
fieldset{border:1px solid #35414d;border-radius:10px;margin-top:10px;padding:10px}
legend{padding:0 5px;color:#d3e7f5;font-weight:700}.sample{font-size:.81rem;color:#a8d5e8;margin:5px 0}
.topbar{display:flex;justify-content:space-between;align-items:center;gap:8px}
</style></head><body>
<h1><img src="/logo.svg" alt="">HallMeter</h1><p>Vejledende lydniveau · ikke en rigtig dB-måler</p>
<div class="card" id="login"><h2>Adgang til lydmåleren</h2>
<p>Bruger-PIN viser måleren. Admin-PIN styrer kalibrering. Afspiller-PIN åbner teststøj.</p>
<form id="login-form" autocomplete="on">
<input type="text" name="username" autocomplete="username" value="HallMeter" style="position:absolute;left:-9999px" tabindex="-1">
<div class="row"><input id="pin" name="password" type="password" inputmode="text" placeholder="Bruger-, admin- eller afspiller-PIN" autocomplete="current-password" required><button type="submit">Log ind</button></div>
<label class="remember"><input type="checkbox" id="remember" checked> Husk denne mobil i 30 dage</label>
</form><p id="login-error"></p></div>
<div id="panel">
<div class="card" id="waiting"><h2>Måleren klargøres</h2><p>Visningen er midlertidigt skjult, mens lydansvarlig kalibrerer. Siden åbner automatisk, når måleren frigives.</p><button class="secondary" onclick="logout()">Log ud</button></div>
<div id="dashboard"><div class="card" id="admin-bar">
<div class="topbar"><strong id="publish-state">Webvisning er skjult</strong><button id="publish-button" onclick="togglePublish()">Frigiv til andre</button></div>
<p class="info">Du ser administrator-forhåndsvisningen, også mens andre ikke kan se måleren.</p></div>
<div class="card">
<div class="status" id="status">VENTER...</div><div class="number" id="number">0</div><p id="unit-label" class="small" style="text-align:center;margin:0 0 12px">Relativ skala 0–100</p>
<div class="track"><div class="band low" id="band-low"></div><div class="band good" id="band-good"></div><div class="band high" id="band-high"></div><div class="current" id="current"></div></div>
<div class="legend"><span>FOR LAVT</span><span>PASSENDE</span><span>FOR HØJT</span></div>
<p id="problem"></p><div id="targets"></div></div>
<div class="card"><div class="graph-head"><h2>Lydhistorik</h2>
<select id="history-range" aria-label="Grafens tidsinterval"><option value="2">Seneste 2 min.</option><option value="5">Seneste 5 min.</option><option value="10">Seneste 10 min.</option></select></div>
<div class="graph-box"><canvas id="history-canvas" role="img" aria-label="Lydniveau på 0 til 100 over tid"></canvas></div>
<p class="graph-help">Blå: målt niveau · grå: pause · stiplet: markører. Afbrudt lydinput giver hul i kurven.</p></div>
<div id="admin-only"><div class="card"><h2>Flerpunktkalibrering</h2><p>Optag i op til 10 minutter, upload telefonens CSV og sammenlign niveauerne direkte fra mobilen.</p><a style="display:block;padding:12px;background:#2dc79a;color:#08261f;border-radius:8px;font-weight:bold;text-decoration:none;text-align:center" href="/calibration/multipoint">Åbn kalibreringsstudiet</a></div><div class="card"><h2>Markører</h2><div id="markers"></div>
<div class="row"><input type="number" min="0" max="100" id="marklevel" placeholder="Niveau 0–100" style="max-width:125px">
<input id="markname" maxlength="40" placeholder="F.eks. Podium"></div><button onclick="addMarker()">Tilføj markør</button></div>
<div class="card"><h2>Telefonkalibrering · 2 punkter</h2>
<p class="info hint">Hold et stabilt lavere niveau i mindst 5 sekunder med tale, regnlyd eller pink noise. Aflæs telefonens dB og fang digitalniveauet. Gentag ved et tydeligt højere niveau. Behold samme placering af telefon, lydkilde og mikrofon.</p>
<p><a style="color:#9eddeb" href="https://github.com/Bib007/HallMeter/blob/main/docs/calibration.da.md" target="_blank" rel="noopener noreferrer">Kalibreringsguide</a></p><p><strong id="cal-state">Ikke kalibreret</strong></p>
<fieldset><legend>1 · Lavere lydniveau</legend>
<label for="phone-low">Telefonens aflæsning (dB)</label><input id="phone-low" type="number" min="20" max="100" step="0.1" placeholder="F.eks. 55">
<p><button onclick="captureSample('low')">Fang lyd fra de sidste 5 sek.</button></p>
<p class="sample" id="sample-low">Intet lydniveau fanget</p></fieldset>
<fieldset><legend>2 · Højere lydniveau</legend>
<label for="phone-high">Telefonens aflæsning (dB)</label><input id="phone-high" type="number" min="20" max="100" step="0.1" placeholder="F.eks. 75">
<p><button onclick="captureSample('high')">Fang lyd fra de sidste 5 sek.</button></p>
<p class="sample" id="sample-high">Intet lydniveau fanget</p></fieldset>
<p><button onclick="saveCalibration()">Gem 2-punktskalibrering</button> <button class="secondary" onclick="resetCalibration()">Nulstil</button></p>
<p class="small" id="cal-info"></p></div>
<details class="card"><summary>Grænser og tidligere kalibreringsmetode</summary><p>Kalibreringsværdi bruges kun, når 2-punktskalibreringen ikke er aktiv.</p>
<label>Gammel kalibreringsværdi (reserve)</label><div class="row"><input id="gain" type="number" min="1" max="10000" step="1"><button onclick="saveGain()">Gem</button></div>
<label>For lavt under</label><input id="lower" type="number" min="1" max="98">
<label>For højt fra</label><input id="upper" type="number" min="2" max="99">
<p><button onclick="saveLimits()">Gem grænser</button></p><p id="save-info" class="small"></p></details>
</div><!-- admin-only -->
<div class="card"><div class="topbar"><p class="small">Vejledende salniveau · ikke certificeret dB SPL</p><button class="secondary" onclick="logout()">Log ud</button></div></div>
</div><!-- dashboard -->
</div><!-- panel -->
<script>
const $=id=>document.getElementById(id);let authorized=false;let role=null;let editing=false;
let publicView=false;let captured={low:null,high:null};let shownCalStamp=null;let historyPoints=[];let historyMinutes=2;
let graphState={lower:46,upper:82,markers:[]};
async function api(url,data){let options=data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Requested-With':'AudioMeter'},body:JSON.stringify(data)};
 let r=await fetch(url,options);if(r.status===401){authorized=false;$('panel').style.display='none';$('login').style.display='block';throw Error('Log ind igen')};let j=await r.json();if(!r.ok)throw Error(j.error||'Fejl');return j}
async function login(){try{let result=await api('/api/login',{pin:$('pin').value,remember:$('remember').checked});authorized=true;role=result.role;if(role==='player'){location.href='/player';return}
 $('login').style.display='none';$('panel').style.display='block';$('pin').value='';$('login-error').textContent='';await refresh();await refreshHistory();
 }catch(e){$('login-error').textContent=e.message}}
async function logout(){try{await api('/api/logout',{})}catch(e){} location.reload()}
async function togglePublish(){try{await api('/api/publish',{enabled:!publicView});await refresh()}catch(e){alert(e.message)}}
async function captureSample(which){try{const r=await api('/api/calibration/sample',{});captured[which]=r.sample_dbfs;
 $('sample-'+which).textContent='Lydsignal fanget: '+r.sample_dbfs.toFixed(1)+' dBFS';
 }catch(e){$('cal-info').textContent=e.message}}
async function saveCalibration(){try{if(captured.low===null||captured.high===null)throw Error('Fang begge lydniveauer først.');
 const phoneLow=Number($('phone-low').value),phoneHigh=Number($('phone-high').value);
 if(!$('phone-low').value||!$('phone-high').value)throw Error('Angiv telefonens dB-tal for begge niveauer.');
 await api('/api/calibration/apply',{dbfs_low:captured.low,dbfs_high:captured.high,phone_low:phoneLow,phone_high:phoneHigh});
 $('cal-info').textContent='Kalibreringen er gemt. Vent et øjeblik, og kontrollér resultatet.';captured={low:null,high:null};
 }catch(e){$('cal-info').textContent=e.message}}
async function resetCalibration(){try{await api('/api/calibration/reset',{});captured={low:null,high:null};shownCalStamp=null;
 $('phone-low').value='';$('phone-high').value='';
 $('sample-low').textContent='Intet lydniveau fanget';$('sample-high').textContent='Intet lydniveau fanget';
 $('cal-info').textContent='Tilbage til den gamle relative 0–100-skala.'}catch(e){alert(e.message)}}
function renderTargets(markers){let root=$('targets');root.replaceChildren();markers.sort((a,b)=>b.level-a.level).forEach(m=>{
 let d=document.createElement('div');d.className='marker';let l=document.createElement('strong');l.textContent=m.name;
 let r=document.createElement('span');r.textContent='ca. '+m.level+' / 100';d.append(l,r);root.append(d)})}
function renderMarkers(markers){let root=$('markers');root.replaceChildren();markers.sort((a,b)=>b.level-a.level).forEach(m=>{
 let line=document.createElement('div');line.className='marker';let name=document.createElement('input');name.value=m.name;name.maxLength=40;
 let val=document.createElement('input');val.type='number';val.min=0;val.max=100;val.value=m.level;val.style.maxWidth='80px';
 let save=document.createElement('button');save.textContent='Gem';save.onclick=async()=>{try{await api('/api/marker/update',{id:m.id,level:Number(val.value),name:name.value});editing=false;refresh()}catch(e){alert(e.message)}};
 let del=document.createElement('button');del.className='danger';del.textContent='Slet';del.onclick=async()=>{try{await api('/api/marker/delete',{id:m.id});refresh()}catch(e){alert(e.message)}};
 for(const input of [name,val]){input.onfocus=()=>{editing=true};input.onblur=()=>{setTimeout(()=>editing=false,350)}}
 line.append(val,name,save,del);root.append(line)})}
async function refresh(){if(!authorized)return;try{let s=await api('/api/state');role=s.role;
 $('login').style.display='none';$('panel').style.display='block';
 $('waiting').style.display=s.ready?'none':'block';$('dashboard').style.display=s.ready?'block':'none';
 if(!s.ready)return;
 publicView=s.public_view;
 $('admin-bar').style.display=role==='admin'?'block':'none';
 $('admin-only').style.display=role==='admin'?'block':'none';
 if(role==='admin'){
   $('publish-state').textContent=publicView?'Visningen er frigivet':'Visningen er skjult for andre';
   $('publish-button').textContent=publicView?'Skjul for andre':'Frigiv til andre';
   $('cal-state').textContent=s.calibrated?'Aktiv: vejledende mobilkalibrering':'Ikke kalibreret endnu (gammel 0–100-skala)';
   if(s.calibration){
    const stamp=JSON.stringify(s.calibration);
    if(stamp!==shownCalStamp){
      if(document.activeElement!==$('phone-low'))$('phone-low').value=s.calibration.phone_low;
      if(document.activeElement!==$('phone-high'))$('phone-high').value=s.calibration.phone_high;
      shownCalStamp=stamp;
    }
   } else {shownCalStamp=null;}
 }
 let x=Math.max(0,Math.min(100,s.level));
 $('number').textContent=Math.round(x);$('unit-label').textContent=s.calibrated?'ca. dB (telefonkalibreret)':'Relativ skala 0–100';let colors={low:'#efbc50',good:'#32df9b',high:'#ff6c72',quiet:'#aab7c5',error:'#ff9da3'};
 let band=s.connected? s.state:'error';$('status').textContent=s.connected?s.status:'INGEN LYDMÅLING';$('status').style.color=colors[band];
 $('current').style.left=`calc(${x}% - 2px)`;$('band-low').style.left=0;$('band-low').style.width=s.lower+'%';
 $('band-good').style.left=s.lower+'%';$('band-good').style.width=(s.upper-s.lower)+'%';
 $('band-high').style.left=s.upper+'%';$('band-high').style.width=(100-s.upper)+'%';
 $('problem').textContent=s.connected?'':(s.error||'Kontrollér lydinput på PC’en');
 graphState={lower:s.lower,upper:s.upper,markers:s.markers};drawHistory();
 renderTargets(s.markers);
 if(role==='admin'){
  if(!editing)renderMarkers(s.markers);
  if(document.activeElement!==$('gain'))$('gain').value=s.gain;
  if(document.activeElement!==$('lower'))$('lower').value=s.lower;
  if(document.activeElement!==$('upper'))$('upper').value=s.upper;
 }
 }catch(e){$('problem').textContent=e.message}}
// Canvas-grafen bruger kun almindelig JavaScript (intet CDN eller ekstra pakker).
function drawHistory(){
 const c=$('history-canvas');if(!c||!authorized)return;
 const rect=c.getBoundingClientRect(),w=rect.width,h=rect.height;
 if(w<40||h<40)return;
 const dpr=Math.min(window.devicePixelRatio||1,2);
 c.width=Math.round(w*dpr);c.height=Math.round(h*dpr);
 const g=c.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);
 const L=31,R=12,T=12,B=29,pw=w-L-R,ph=h-T-B;
 const now=Date.now(),start=now-historyMinutes*60000;
 const xx=t=>L+(t-start)/(historyMinutes*60000)*pw;
 const yy=v=>T+(100-Math.max(0,Math.min(100,v)))/100*ph;
 g.fillStyle='#121921';g.fillRect(0,0,w,h);
 const lower=graphState.lower,upper=graphState.upper;
 const regions=[[0,lower,'rgba(192,139,37,.10)'],[lower,upper,'rgba(25,167,107,.08)'],[upper,100,'rgba(201,67,75,.09)']];
 for(const [from,to,color] of regions){g.fillStyle=color;g.fillRect(L,yy(to),pw,yy(from)-yy(to))}
 g.font='11px system-ui,Segoe UI,sans-serif';g.lineWidth=1;
 for(const level of [0,25,50,75,100]){
  const y=yy(level);g.strokeStyle='#344350';g.beginPath();g.moveTo(L,y);g.lineTo(w-R,y);g.stroke();
  g.fillStyle='#9aafbd';g.textAlign='right';g.fillText(String(level),L-7,Math.min(h-B-2,Math.max(T+10,y+4)));
 }
 for(let i=0;i<=4;i++){
  const x=L+i*pw/4,t=start+i*historyMinutes*60000/4;
  g.strokeStyle='rgba(110,134,154,.20)';g.beginPath();g.moveTo(x,T);g.lineTo(x,h-B);g.stroke();
  const dt=new Date(t);g.fillStyle='#9aafbd';g.textAlign=i===0?'left':i===4?'right':'center';
  g.fillText(dt.toLocaleTimeString('da-DK',{hour:'2-digit',minute:'2-digit',second:historyMinutes===2?'2-digit':undefined}),x,h-7);
 }
 // Samme grænser som den store statusindikator.
 for(const [level,color] of [[lower,'#b18c4b'],[upper,'#c7646c']]){
  g.setLineDash([3,4]);g.strokeStyle=color;g.beginPath();g.moveTo(L,yy(level));g.lineTo(w-R,yy(level));g.stroke();
 }
 // Hjælpelinjer for podium/svar etc. Begræns etiketter for at undgå overlappende tekst.
 g.textAlign='right';g.font='10px system-ui,Segoe UI,sans-serif';
 for(const mark of (graphState.markers||[]).slice(0,8)){
  const level=Number(mark.level);if(!Number.isFinite(level)||level<0||level>100)continue;
  const y=yy(level);g.setLineDash([5,5]);g.strokeStyle='#7ba3d1';g.beginPath();g.moveTo(L,y);g.lineTo(w-R,y);g.stroke();
  // Ved to markører som typisk er nok i salen er navnene også synlige.
  if(graphState.markers.length<=3){g.fillStyle='#d4e7ff';g.fillText(String(mark.name).slice(0,18),w-R-4,Math.max(T+10,y-3))}
 }
 g.setLineDash([]);
 const visible=historyPoints.filter(p=>Array.isArray(p)&&p[0]>=start&&p[0]<=now);
 let previous=null,hasValue=false;
 for(const point of visible){
  const [time,level,quiet]=point;
  if(level===null||level===undefined||!Number.isFinite(level)){previous=null;continue}
  hasValue=true;
  const x=xx(time),y=yy(level);
  if(previous){g.lineWidth=2.25;g.lineCap='round';g.lineJoin='round';g.strokeStyle=(quiet||previous.quiet)?'#8394a5':'#4bd4f2';
    g.beginPath();g.moveTo(previous.x,previous.y);g.lineTo(x,y);g.stroke();}
  previous={x,y,quiet};
 }
 if(!hasValue){g.fillStyle='#aab7c5';g.textAlign='center';g.font='12px system-ui,sans-serif';g.fillText('Indsamler lydhistorik ...',L+pw/2,T+ph/2)}
}
async function refreshHistory(){if(!authorized)return;try{const s=await api('/api/history');historyPoints=s.points||[];drawHistory();}catch(e){/* Statuskortet viser evt. forbindelsesfejl. */}}
$('history-range').addEventListener('change',e=>{historyMinutes=Number(e.target.value)||2;drawHistory()});
window.addEventListener('resize',drawHistory);
setInterval(refreshHistory,1250);
async function saveGain(){try{await api('/api/gain',{gain:Number($('gain').value)});$('save-info').textContent='Kalibrering gemt'}catch(e){alert(e.message)}}
async function saveLimits(){try{await api('/api/limits',{lower:Number($('lower').value),upper:Number($('upper').value)});$('save-info').textContent='Grænser gemt'}catch(e){alert(e.message)}}
async function addMarker(){try{await api('/api/marker/add',{level:Number($('marklevel').value),name:$('markname').value});$('marklevel').value='';$('markname').value='';refresh()}catch(e){alert(e.message)}}
setInterval(refresh,700);
$('login-form').addEventListener('submit',e=>{e.preventDefault();login()});
api('/api/state').then(s=>{authorized=true;role=s.role;if(role==='player'){location.href='/player';return}$('login').style.display='none';$('panel').style.display='block';refresh();refreshHistory()}).catch(()=>{});
</script></body></html>"""


class Bridge(QObject):
    level_changed = pyqtSignal(float, bool)
    audio_error = pyqtSignal(str)
    audio_warning = pyqtSignal(str)
    gain_requested = pyqtSignal(float)
    limits_requested = pyqtSignal(int, int)
    marker_requested = pyqtSignal(object)
    calibration_requested = pyqtSignal(object)
    publish_requested = pyqtSignal(bool)
    update_result = pyqtSignal(str, str)


def local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            return sock.getsockname()[0]
    except OSError:
        return "PC-IP"


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "AudioMeterSal"


def autostart_command():
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}" --autostart'
    binary = Path(sys.executable)
    pythonw = binary.with_name("pythonw.exe")
    if pythonw.exists():
        binary = pythonw
    return f'"{binary}" "{Path(__file__).resolve()}" --autostart'


def is_autostart_enabled():
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, RUN_VALUE)
        return value == autostart_command()
    except OSError:
        return False


def set_autostart_enabled(enabled: bool):
    if sys.platform != "win32":
        raise OSError("Autostart kan kun ændres på Windows")
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, RUN_VALUE, 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(key, RUN_VALUE)
            except FileNotFoundError:
                pass


def normalize_markers(raw) -> list[dict]:
    result = []
    for entry in raw if isinstance(raw, list) else []:
        try:
            if isinstance(entry, dict):
                level, name = entry["level"], entry["name"]
                uid = str(entry.get("id") or secrets.token_hex(4))
            else:
                level, name = entry[:2]
                uid = secrets.token_hex(4)
            value = int(level)
            if not 0 <= value <= 100:
                continue
            result.append({"id": uid, "level": value, "name": str(name)[:40]})
        except (TypeError, ValueError, KeyError):
            continue
    return result[:40]


def create_app(main):
    app = Flask(__name__)
    app.secret_key = main.session_secret  # opbevares på pc, så login overlever genstart
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["MAX_CONTENT_LENGTH"] = 4096
    attempts = {}  # enkel IP-baseret begrænsning mod PIN-gæt på lokalnet
    attempts_lock = threading.Lock()

    @app.before_request
    def check_access():
        # Only the admin CSV route may read more than the normal JSON limit.
        upload = request.path == "/api/multipoint/upload" and request.method == "POST"
        request.max_content_length = 12_065_536 if upload else 4096
        if request.path in ("/", "/api/login", "/favicon.ico", "/logo.svg", "/logo.png"):
            return None
        role = session.get("role")
        if role not in ("admin", "viewer", "player"):
            return jsonify(error="Web-PIN kræves"), 401
        if role=="player" and not (request.path=="/player" or request.path.startswith("/api/player/") or request.path=="/api/logout" or request.path=="/api/state"):
            return jsonify(error="Kun administrator må ændre indstillinger"),403
        if request.method == "POST":
            correct_body = request.mimetype == "multipart/form-data" if upload else request.is_json
            if request.headers.get("X-Requested-With") != "AudioMeter" or not correct_body:
                return jsonify(error="Ugyldig forespørgsel"), 400
            if role != "admin" and request.path != "/api/logout" and not (role=="player" and request.path.startswith("/api/player/")):
                return jsonify(error="Kun administrator må ændre indstillinger"), 403
        return None

    @app.route("/")
    def index():
        lang = request.args.get("lang") or request.cookies.get("hallmeter_language") or main.language
        if lang not in ("da", "en"):
            lang = main.language
        response = make_response(web_page(WEB_HTML, lang))
        response.set_cookie("hallmeter_language", lang, max_age=31536000, samesite="Lax", httponly=True)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.route("/logo.svg")
    @app.route("/favicon.ico")
    def logo_svg():
        return send_file(ASSET_DIR / "logo.svg", mimetype="image/svg+xml")

    @app.route("/logo.png")
    def logo_png():
        path = ASSET_DIR / "logo.png"
        return send_file(path, mimetype="image/png") if path.exists() else logo_svg()

    @app.route("/api/login", methods=["POST"])
    def login():
        data = request.get_json(silent=True) or {}
        who = request.remote_addr or "unknown"
        now = time.monotonic()
        with attempts_lock:
            recent = [t for t in attempts.get(who, []) if now-t < 300]
            if len(recent) >= 10:
                attempts[who] = recent
                return jsonify(error="For mange forsøg. Prøv igen om nogle minutter."), 429
            attempts[who] = recent
        pin = str(data.get("pin", ""))
        if hmac.compare_digest(pin, main.admin_pin):
            role = "admin"
        elif hmac.compare_digest(pin, getattr(main,"player_pin","__disabled__")) and hasattr(main,"player_pin"):
            role = "player"
        elif hmac.compare_digest(pin, main.web_pin):
            role = "viewer"
        else:
            with attempts_lock:
                attempts[who].append(now)
            return jsonify(error="Forkert PIN"), 403
        session.clear()
        session["role"] = role
        if role=="player":session["player_id"]=secrets.token_hex(16)
        session.permanent = bool(data.get("remember", True))
        with attempts_lock:
            attempts.pop(who, None)
        return jsonify(ok=True, role=role)

    @app.route("/api/logout", methods=["POST"])
    def logout():
        session.clear()
        return jsonify(ok=True)

    @app.route("/api/state")
    def state():
        role = session.get("role")
        if role=="player":return jsonify(ready=False,role=role,public_view=False)
        ready = bool(main.public_view or role == "admin")
        if not ready:
            return jsonify(ready=False, role=role, public_view=False)
        level = main.meter.level
        status, cls = status_for(level, main.lower_limit, main.upper_limit)
        if main.quiet:
            status, cls = "PAUSE", "quiet"
        return jsonify(ready=True, role=role, public_view=main.public_view,
                       level=round(level, 2), lower=main.lower_limit, upper=main.upper_limit,
                       gain=main.processor.gain, calibrated=main.processor.calibration is not None,
                       calibration=main.processor.calibration if role == "admin" else None,
                       markers=main.markers, status=status, state=cls,
                       connected=main.connected, error=main.audio_error_text)

    @app.route("/api/history")
    def history():
        if not main.public_view and session.get("role") != "admin":
            return jsonify(points=[])
        return jsonify(points=main.history.snapshot())

    @app.route("/api/calibration/sample", methods=["POST"])
    def calibration_sample():
        try:
            sample = main.get_recent_input()
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        return jsonify(sample_dbfs=sample)

    @app.route("/api/calibration/apply", methods=["POST"])
    def calibration_apply():
        try:
            cal = validate_calibration(request.get_json(silent=True) or {})
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        with main.mobile_calibration.lock:
            if main.mobile_calibration.started and not main.mobile_calibration.applied:
                return jsonify(error="Afslut eller kassér flerpunktkalibreringen først."),409
            main.mobile_calibration.invalidate()
            main.bridge.calibration_requested.emit(cal)
        return jsonify(ok=True)

    @app.route("/api/calibration/reset", methods=["POST"])
    def calibration_reset():
        with main.mobile_calibration.lock:
            if main.mobile_calibration.started and not main.mobile_calibration.applied:
                return jsonify(error="Afslut eller kassér flerpunktkalibreringen først."),409
            main.mobile_calibration.invalidate()
            main.bridge.calibration_requested.emit(None)
        return jsonify(ok=True)

    @app.route("/api/publish", methods=["POST"])
    def publish():
        enabled = request.json.get("enabled")
        if not isinstance(enabled, bool):
            return jsonify(error="Angiv sand/falsk"), 400
        main.bridge.publish_requested.emit(enabled)
        return jsonify(ok=True)

    @app.route("/api/gain", methods=["POST"])
    def gain():
        try:
            value = float(request.json["gain"])
            if not math.isfinite(value) or not (1 <= value <= 10000):
                raise ValueError()
        except (TypeError, ValueError, KeyError):
            return jsonify(error="Kalibrering skal være 1–10000"), 400
        main.bridge.gain_requested.emit(value)
        return jsonify(ok=True)

    @app.route("/api/limits", methods=["POST"])
    def limits():
        try:
            lo, hi = int(request.json["lower"]), int(request.json["upper"])
            if not (1 <= lo < hi <= 99):
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            return jsonify(error="Grænser skal opfylde 1 ≤ lav < høj ≤ 99"), 400
        main.bridge.limits_requested.emit(lo, hi)
        return jsonify(ok=True)

    @app.route("/api/marker/<action>", methods=["POST"])
    def marker(action):
        if action not in ("add", "update", "delete"):
            return jsonify(error="Ukendt handling"), 404
        data = request.get_json(silent=True) or {}
        uid = str(data.get("id", ""))[:64]
        if action != "add" and not any(m["id"] == uid for m in main.markers):
            return jsonify(error="Markør findes ikke"), 404
        if action != "delete":
            try:
                level = int(data["level"])
                name = str(data["name"]).strip()
                if not 0 <= level <= 100 or not 1 <= len(name) <= 40:
                    raise ValueError()
            except (ValueError, TypeError, KeyError):
                return jsonify(error="Angiv niveau 0–100 og et navn"), 400
            if action == "add" and len(main.markers) >= 40:
                return jsonify(error="Højst 40 markører"), 400
        else:
            level, name = 0, ""
        main.bridge.marker_requested.emit({"action": action, "id": uid, "level": level, "name": name})
        return jsonify(ok=True)

    register_mobile_calibration(app, main)
    register_player(app,main)
    @app.errorhandler(413)
    def too_large(error):
        return jsonify(error="CSV_TOO_LARGE"), 413
    return app


def create_server(main):
    create_app(main).run(host="0.0.0.0", port=5000, use_reloader=False, threaded=True)


class MeterWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.level = 0.0
        self.lower = 46
        self.upper = 82
        self.markers = []
        self.connected = False
        self.quiet = False
        self.calibrated = False
        self.setMinimumHeight(310)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        compact = w < 126
        barw = min(40, max(24, w - 46))
        x = max(28, (w - barw) // 2) if compact else 36
        y0, barh = 48, max(100, h-138)
        status, category = status_for(self.level, self.lower, self.upper)
        if self.quiet:
            status, category = "PAUSE", "quiet"
        if not self.connected:
            status, category = "INGEN LYD", "error"
        colors = {"low": QColor("#efbc50"), "good": QColor("#32df9b"),
                  "high": QColor("#ff6c72"), "quiet": QColor("#9eabb9"),
                  "error": QColor("#ff9da3")}
        p.setPen(colors[category]); p.setFont(QFont("Segoe UI", 9 if compact else 12, QFont.Weight.Bold))
        status = p.fontMetrics().elidedText(tr(status), Qt.TextElideMode.ElideRight, max(0, w-6))
        p.drawText(3, 4, w-6, 34, Qt.AlignmentFlag.AlignCenter, status)
        for start, end, color in ((0,self.lower,"#c08b25"),(self.lower,self.upper,"#168c61"),(self.upper,100,"#a53640")):
            top = y0 + barh*(1-end/100)
            height = barh*(end-start)/100
            p.fillRect(QRectF(x,top,barw,height),QColor(color))
        fill_top = y0 + barh*(1-clamp(self.level,0,100)/100)
        p.setPen(QPen(QColor("#fafcff"),3))
        p.drawLine(x-4,int(fill_top),x+barw+4,int(fill_top))
        p.setPen(QColor("#d0d9e2")); p.setFont(QFont("Segoe UI",8))
        for tick in (0,25,50,75,100):
            yt=int(y0+barh*(1-tick/100))
            p.drawText(1,yt-8,x-9,16,Qt.AlignmentFlag.AlignRight,str(tick))
        for m in sorted(self.markers,key=lambda z:z["level"],reverse=True):
            yt=int(y0+barh*(1-m["level"]/100))
            p.setPen(QPen(QColor("#d3e5f5"),1,Qt.PenStyle.DashLine))
            p.drawLine(x,yt,w-5,yt)
            p.setPen(QColor("#ffffff"));p.setFont(QFont("Segoe UI",9))
            available = w - x - barw - 12
            if not compact and available >= 36:
                label = f'{m["name"]} ({m["level"]})'
                label = p.fontMetrics().elidedText(label, Qt.TextElideMode.ElideRight, available)
                p.drawText(x+barw+8,yt-19,available,18,Qt.AlignmentFlag.AlignLeft,label)
        p.setPen(colors[category]);p.setFont(QFont("Segoe UI",20,QFont.Weight.Bold))
        p.drawText(4,h-76,w-8,45,Qt.AlignmentFlag.AlignCenter,str(round(self.level)))
        p.setPen(QColor("#9eabb9"));p.setFont(QFont("Segoe UI",8))
        label = tr("ca. dB · mobilkalibreret") if getattr(self, "calibrated", False) else tr("Relativt niveau · 0–100")
        if compact:
            label = tr("ca. dB") if self.calibrated else "0–100"
        label = p.fontMetrics().elidedText(label, Qt.TextElideMode.ElideRight, max(0, w-8))
        p.drawText(4,h-31,w-8,22,Qt.AlignmentFlag.AlignCenter,label)
        p.end()


class SettingsDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(f"HallMeter · {tr('Indstillinger')} · {VERSION}")
        self.setWindowIcon(app_icon())
        self.resize(550,730)
        self.setMinimumSize(470,540)
        layout = QVBoxLayout(self)
        header=QHBoxLayout()
        logo=QLabel();logo.setPixmap(app_icon().pixmap(44,44));header.addWidget(logo)
        title=QLabel("HallMeter  ·  "+VERSION);title.setStyleSheet("font-size:20px;font-weight:700;color:#e8f4ff");header.addWidget(title,1)
        layout.addLayout(header)
        form = QFormLayout()
        self.device = QComboBox()
        self.populate_devices()
        form.addRow(tr("Lydinput:"),self.device)
        self.autostart=QCheckBox(tr("Start med Windows (skjult i systembakken)"))
        self.autostart.setChecked(is_autostart_enabled())
        form.addRow(tr("Autostart:"),self.autostart)
        self.gain = QDoubleSpinBox();self.gain.setRange(1,10000);self.gain.setDecimals(0)
        self.gain.setValue(main.processor.gain);form.addRow(tr("Reserve-gain (ældre metode):"),self.gain)
        self.lower = QSpinBox();self.lower.setRange(1,98);self.lower.setValue(main.lower_limit)
        self.upper = QSpinBox();self.upper.setRange(2,99);self.upper.setValue(main.upper_limit)
        form.addRow(tr("For lavt under:"),self.lower);form.addRow(tr("For højt fra:"),self.upper)
        layout.addLayout(form)
        hint = QLabel(tr("Kalibrér med TO målepunkter på mobilens administratorvisning. Appen starter skjult, og webmåleren skal frigives manuelt efter opstart."))
        hint.setWordWrap(True);layout.addWidget(hint)
        layout.addWidget(QLabel("CSV: Flerpunktkalibrering findes i hovedmenuen." if LANGUAGE=="da" else "CSV: Multipoint calibration is available in the main menu."))
        layout.addWidget(QLabel(tr("<b>Markører (ca.-mål for forskellige mikrofoner)</b>")))
        self.table=QTableWidget(0,2);self.table.setHorizontalHeaderLabels([tr("Niveau"),tr("Navn")])
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        for m in main.markers:
            row=self.table.rowCount();self.table.insertRow(row)
            self.table.setItem(row,0,QTableWidgetItem(str(m["level"])))
            name=QTableWidgetItem(m["name"]);name.setData(Qt.ItemDataRole.UserRole,m["id"])
            self.table.setItem(row,1,name)
        layout.addWidget(self.table)
        btnrow=QHBoxLayout();add=QPushButton(tr("Tilføj markør"));rem=QPushButton(tr("Slet markeret"))
        add.clicked.connect(self.add_row);rem.clicked.connect(self.remove_row)
        btnrow.addWidget(add);btnrow.addWidget(rem);layout.addLayout(btnrow)
        pinlabel=QLabel(f'<b>{tr("Webpanel:")}</b> http://{local_ip()}:5000  <b>{tr("Bruger-PIN:")}</b> {main.web_pin}  <b>Admin-PIN:</b> {main.admin_pin}<br><b>{"Player PIN" if LANGUAGE=="en" else "Afspiller-PIN"}:</b> {main.player_pin}')
        pinlabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        pinlabel.setWordWrap(True);layout.addWidget(pinlabel)
        layout.addWidget(QLabel(tr("Administrator kan kalibrere på mobilen og frigive visning. Bruger-PIN kan kun se måleren.")))
        self.publish=QCheckBox(tr("Frigiv webmåleren til andre nu"))
        self.publish.setChecked(main.public_view)
        layout.addWidget(self.publish)
        layout.addWidget(QLabel(tr("Kun på betroet lokalnet/VPN. PIN og session sendes ikke krypteret uden HTTPS.")))
        btns=QHBoxLayout();save=QPushButton(tr("Gem indstillinger"));close=QPushButton(tr("Annuller"))
        save.clicked.connect(self.save);close.clicked.connect(self.reject)
        btns.addWidget(save);btns.addWidget(close);layout.addLayout(btns)

    def populate_devices(self):
        self.device.addItem(tr("Vælg lydinput..."),None)
        try:
            for i,d in enumerate(sd.query_devices()):
                if d.get("max_input_channels",0)>0:
                    self.device.addItem(f'{d["name"]}',i)
                    if i==self.main.current_device_index:
                        self.device.setCurrentIndex(self.device.count()-1)
        except Exception:
            pass

    def add_row(self):
        row=self.table.rowCount();self.table.insertRow(row)
        self.table.setItem(row,0,QTableWidgetItem("50"))
        self.table.setItem(row,1,QTableWidgetItem(tr("Ny markør")))

    def remove_row(self):
        row=self.table.currentRow()
        if row>=0:self.table.removeRow(row)

    def save(self):
        lo,hi=self.lower.value(),self.upper.value()
        if lo>=hi:
            QMessageBox.warning(self,tr("Ugyldige grænser"),tr("'For lavt' skal være under 'For højt'."))
            return
        markers=[]
        for row in range(self.table.rowCount()):
            val_item=self.table.item(row,0);name_item=self.table.item(row,1)
            try:
                level=int(val_item.text());name=name_item.text().strip()
                if not 0<=level<=100 or not 1<=len(name)<=40:raise ValueError()
            except (ValueError,TypeError,AttributeError):
                QMessageBox.warning(self,tr("Ugyldig markør"),tr("Tjek markøren på række {row}.").format(row=row+1))
                return
            uid=name_item.data(Qt.ItemDataRole.UserRole) or secrets.token_hex(4)
            markers.append({"id":str(uid),"level":level,"name":name})
        if len(markers)>40:
            QMessageBox.warning(self,tr("For mange markører"),tr("Højst 40 markører."));return
        try:
            set_autostart_enabled(self.autostart.isChecked())
        except OSError as exc:
            QMessageBox.warning(self,tr("Autostart kunne ikke ændres"),str(exc))
            return
        self.main.set_public_view(self.publish.isChecked())
        self.main.set_gain(self.gain.value())
        self.main.set_limits(lo,hi)
        self.main.markers=markers;self.main.meter.markers=markers
        chosen=self.device.currentData()
        if chosen is not None and chosen!=self.main.current_device_index:
            self.main.current_device_index=chosen
            self.main.current_device_name=sd.query_devices(chosen)["name"]
            self.main.start_audio_stream()
        self.main.save_settings();self.main.meter.update();self.accept()


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.language = LANGUAGE
        self.setWindowTitle("HallMeter")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,True)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint,True)
        self.setStyleSheet("QWidget{background:#0d1520;color:#eaf1f7;font-family:Segoe UI;} QPushButton,QToolButton{background:#213449;border:1px solid #38526a;border-radius:7px;padding:6px;} QPushButton:hover,QToolButton:hover{background:#344f68;} QMenu{background:#182636;border:1px solid #3c5269;padding:5px;} QMenu::item{padding:7px 25px 7px 10px;border-radius:4px;} QMenu::item:selected{background:#28516a;} QMenu::item:disabled{color:#738596;} QComboBox,QSpinBox,QDoubleSpinBox,QTableWidget{background:#142232;color:#eaf1f7;border:1px solid #3a526a;border-radius:6px;padding:4px;} QHeaderView::section{background:#213449;color:#eaf1f7;padding:5px;border:none;}")
        self.resize(250,640);self.setMinimumWidth(100)
        self.setMouseTracking(True)
        self.setWindowIcon(app_icon())
        self.drag_pos=None
        self._resize_start=None
        self._resize_side=None
        self.locked=False
        self.processor=LevelProcessor()
        self.recorder=LevelRecorder()
        self.mobile_calibration=MobileCalibration(self)
        self.test_player=TestPlayer()
        self.history=LevelHistory(max_points=605)
        self.lower_limit=46;self.upper_limit=82
        self.markers=normalize_markers([[60,tr("Podium")],[50,tr("Svar fra salen")]])
        self.current_device_index=None;self.current_device_name=""
        self.web_pin=secrets.token_hex(3).upper()
        self.admin_pin=secrets.token_hex(5).upper()
        self.player_pin=secrets.token_hex(4).upper()
        self.session_secret=secrets.token_hex(32)
        self.public_view=False  # frigives manuelt HVER gang programmet startes
        self.calibration_samples=deque(maxlen=150)
        self.calibration_samples_lock=threading.Lock()
        self.last_sample_at=0.0
        self._exit_requested=False
        self.audio_error_text=tr("Intet lydinput valgt")
        self.connected=False;self.quiet=False;self.stream=None;self.stream_rate=44100
        self.bridge=Bridge();self.bridge.level_changed.connect(self.receive_level)
        self.bridge.audio_error.connect(self.receive_audio_error)
        self.bridge.audio_warning.connect(self.receive_audio_warning)
        self.bridge.gain_requested.connect(self.set_gain)
        self.bridge.limits_requested.connect(self.set_limits)
        self.bridge.marker_requested.connect(self.change_marker)
        self.bridge.calibration_requested.connect(self.set_calibration)
        self.bridge.publish_requested.connect(self.set_public_view)
        self.bridge.update_result.connect(self.show_update_result)

        self.meter=MeterWidget()
        layout=QVBoxLayout(self);layout.setContentsMargins(8,8,8,8);layout.setSpacing(5)
        row=QHBoxLayout();row.setSpacing(4)
        logo=QLabel();logo.setPixmap(app_icon().pixmap(24,24));logo.setFixedSize(24,24)
        row.addWidget(logo)
        self.brand_label=QLabel("HallMeter");self.brand_label.setStyleSheet("font-weight:700;font-size:15px;color:#e8f4ff")
        self.brand_label.setMinimumWidth(0);self.brand_label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        row.addWidget(self.brand_label,1)
        self.menu_button=QToolButton();self.menu_button.setText("☰");self.menu_button.setToolTip(tr("Menu · lås, indstillinger, skjul og afslut"))
        self.menu_button.setFixedSize(32,28)
        self.menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        controls=QMenu(self.menu_button)
        self.lock_action=controls.addAction(tr("Lås"),self.toggle_lock)
        self.top_action=controls.addAction(tr("Altid øverst"),self.toggle_on_top);self.top_action.setCheckable(True);self.top_action.setChecked(True)
        self.hide_action=controls.addAction(tr("Skjul"),self.hide)
        self.settings_action=controls.addAction(tr("Indstillinger"),self.open_settings)
        self.calibration_action=controls.addAction(app_icon(), "Multipoint calibration" if LANGUAGE=="en" else "Flerpunktkalibrering", self.open_multipoint)
        self.add_language_menu(controls)
        controls.addAction(tr("Kontrollér opdateringer"),self.check_for_updates)
        self.close_action=controls.addAction(tr("Afslut helt"),self.quit_app)
        self.menu_button.setMenu(controls);row.addWidget(self.menu_button)
        layout.addLayout(row)
        layout.addWidget(self.meter,1)
        self.input_label=QLabel(tr("Starter lydinput..."));self.input_label.setWordWrap(True)
        self.input_label.setMinimumWidth(0);self.input_label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.input_label.setStyleSheet("color:#a9bac6;font-size:10px")
        footer=QHBoxLayout();footer.setSpacing(2);footer.addWidget(self.input_label,1)
        self.size_grip=QSizeGrip(self);self.size_grip.setFixedSize(14,14);self.size_grip.setToolTip(tr("Træk for at ændre vinduets størrelse"))
        footer.addWidget(self.size_grip,0,Qt.AlignmentFlag.AlignBottom);layout.addLayout(footer)
        self.tray=QSystemTrayIcon(self);self.tray.setToolTip("HallMeter")
        menu=QMenu(self);menu.addAction(tr("Vis måleren"),self.showNormal)
        menu.addAction(tr("Indstillinger"), self.open_settings)
        menu.addAction(app_icon(), "Multipoint calibration" if LANGUAGE=="en" else "Flerpunktkalibrering", self.open_multipoint)
        self.add_language_menu(menu)
        menu.addAction(tr("Kontrollér opdateringer"),self.check_for_updates)
        self.public_action=menu.addAction(tr("Frigiv webvisning"),self.toggle_public_view)
        menu.addSeparator();menu.addAction(tr("Afslut helt"),self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.setIcon(app_icon())
        self.tray.show()
        self.tray.activated.connect(self.tray_activated)
        self.load_settings()
        self._resize_save_timer=QTimer(self)
        self._resize_save_timer.setSingleShot(True)
        self._resize_save_timer.setInterval(500)
        self._resize_save_timer.timeout.connect(self.save_settings)
        self.start_audio_stream()
        # A fixed sampling interval keeps memory bounded and is independent of
        # the audio hardware's callback block size. No disk/audio recordings.
        self.history_timer=QTimer(self)
        self.history_timer.setInterval(1000)
        self.history_timer.timeout.connect(self.sample_history)
        self.history_timer.start()
        threading.Thread(target=create_server,args=(self,),daemon=True).start()

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.showNormal()
            self.raise_()

    def quit_app(self):
        self._exit_requested=True
        self.close()
        QApplication.instance().quit()

    def toggle_public_view(self):
        self.set_public_view(not self.public_view)

    def set_public_view(self, value):
        self.public_view=bool(value)
        self.public_action.setText(tr("Skjul webvisning") if self.public_view else tr("Frigiv webvisning"))
        self.input_label.setText(tr("Webvisning frigivet") if self.public_view else tr("Webvisning skjult for brugere"))

    def get_recent_input(self):
        if not self.connected:
            raise ValueError("Intet aktivt lydinput. Vælg lydkilde på PC'en.")
        now=time.monotonic()
        with self.calibration_samples_lock:
            readings=[(t,v) for t,v in self.calibration_samples if now-t <= 5.0]
        if len(readings) < 15 or readings[-1][0]-readings[0][0] < 2.0:
            raise ValueError("Der skal være et stabilt signal i mindst 3 sekunder før aflæsning.")
        values=[v for t,v in readings]
        if statistics.median(values) < -55:
            raise ValueError("Signalet er for svagt. Tal i mikrofonen og prøv igen.")
        return round(statistics.median(values), 3)

    def set_calibration(self, calibration):
        try:
            self.processor.calibration=validate_calibration(calibration) if calibration else None
            self.meter.calibrated = self.processor.calibration is not None
            self.processor.reset()
            self.save_settings()
            self.history=LevelHistory(max_points=605)
        except ValueError as exc:
            self.input_label.setText(tr("Kalibrering afvist: ")+tr(str(exc)))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"input_label"):
            self.brand_label.setVisible(self.width() >= 165)
            self.input_label.setVisible(self.width() >= 155)
        if hasattr(self,"_resize_save_timer"):
            self._resize_save_timer.start()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            x=event.position().x()
            if x <= 7 or x >= self.width()-7:
                self._resize_side = "left" if x <= 7 else "right"
                self._resize_start = (event.globalPosition().toPoint(), self.geometry())
                self.drag_pos = None
            else:
                self.drag_pos=event.globalPosition().toPoint()-self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self,event):
        if event.buttons() & Qt.MouseButton.LeftButton and self._resize_start:
            origin,rect=self._resize_start
            dx=event.globalPosition().toPoint().x()-origin.x()
            width=max(self.minimumWidth(),rect.width() + (dx if self._resize_side=="right" else -dx))
            left=rect.x() if self._resize_side=="right" else rect.x()+rect.width()-width
            self.setGeometry(left,rect.y(),width,rect.height());event.accept()
        elif event.buttons() & Qt.MouseButton.LeftButton and self.drag_pos is not None:
            self.move(event.globalPosition().toPoint()-self.drag_pos);event.accept()
        else:
            x=event.position().x()
            self.setCursor(Qt.CursorShape.SizeHorCursor if x <= 7 or x >= self.width()-7 else Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self,event):
        if self._resize_start:
            self.save_settings()
        self._resize_start=None;self._resize_side=None;self.drag_pos=None
        event.accept()

    def toggle_lock(self):
        self.locked=not self.locked
        self.lock_action.setText(tr("Lås op") if self.locked else tr("Lås"))
        for action in (self.hide_action,self.settings_action,self.calibration_action,self.close_action):
            action.setEnabled(not self.locked)

    def toggle_on_top(self):
        active=bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,not active)
        self.top_action.setChecked(not active)
        self.show()

    def check_for_updates(self):
        def check():
            try:
                req=urllib.request.Request("https://api.github.com/repos/Bib007/HallMeter/releases/latest",headers={"User-Agent":"HallMeter/"+VERSION,"Accept":"application/vnd.github+json"})
                with urllib.request.urlopen(req,timeout=8) as response:
                    latest=str(json.load(response)["tag_name"])
                remote,current=stable_version(latest),stable_version(VERSION)
                if remote and current and remote>current:
                    self.bridge.update_result.emit("available",latest)
                else:
                    self.bridge.update_result.emit("current",latest)
            except Exception:
                self.bridge.update_result.emit("error", "")
        threading.Thread(target=check,daemon=True).start()

    def show_update_result(self,status,latest):
        if status=="available":
            choice=QMessageBox.question(self,"HallMeter",tr("En ny version ({latest}) er tilgængelig. Åbn downloadsiden?").format(latest=latest))
            if choice==QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl(RELEASES_URL))
        elif status=="current":
            QMessageBox.information(self,"HallMeter",tr("Installeret version: {version}. Seneste stabile version: {latest}.").format(version=VERSION,latest=latest))
        else:
            QMessageBox.warning(self,"HallMeter",tr("Kunne ikke kontrollere opdateringer. Se GitHub Releases manuelt."))

    def add_language_menu(self, menu):
        submenu = menu.addMenu(tr("Sprog / Language"))
        submenu.addAction("Dansk", lambda: self.choose_language("da"))
        submenu.addAction("English", lambda: self.choose_language("en"))

    def choose_language(self, language):
        self.language = language
        self.save_settings()
        QMessageBox.information(self, "HallMeter", translate("Sprog gemt. Genstart HallMeter for at anvende det.", language))

    def open_multipoint(self):
        # Both PC and phone use the same local server session. No competing native recorder.
        QDesktopServices.openUrl(QUrl("http://127.0.0.1:5000/?lang="+LANGUAGE))

    def open_settings(self):
        SettingsDialog(self).exec()

    def select_device(self):
        try:
            devices=sd.query_devices()
            if self.current_device_index is not None and 0<=self.current_device_index<len(devices):
                d=devices[self.current_device_index]
                if d["max_input_channels"]>0 and (not self.current_device_name or d["name"].startswith(self.current_device_name)):
                    return self.current_device_index
            for index,d in enumerate(devices):
                if d["max_input_channels"]>0 and self.current_device_name and d["name"].startswith(self.current_device_name):
                    return index
            default=int(sd.default.device[0])
            if 0<=default<len(devices) and devices[default]["max_input_channels"]>0:
                return default
        except Exception as exc:
            self.receive_audio_error(tr("Kan ikke hente inputenheder: {error}").format(error=exc))
        return None

    def start_audio_stream(self):
        self.mobile_calibration.invalidate()
        with self.test_player.lock:self.test_player.stop()
        if self.stream is not None:
            try:self.stream.stop();self.stream.close()
            except Exception:pass
            self.stream=None
        self.connected=False;self.quiet=False;self.meter.connected=False;self.processor.reset()
        with self.calibration_samples_lock:
            self.calibration_samples.clear()
        self.meter.level=0
        dev=self.select_device()
        if dev is None:
            self.receive_audio_error(tr("Ingen brugbar inputenhed. Vælg lydinput under Indstil."))
            return
        self.current_device_index=dev
        try:
            d=sd.query_devices(dev);self.current_device_name=d["name"]
            channels=min(2,int(d["max_input_channels"]))
            rates=[]
            for rate in (int(d["default_samplerate"]),48000,44100):
                if rate>0 and rate not in rates:rates.append(rate)
            last_error=""
            for rate in rates:
                try:
                    sd.check_input_settings(device=dev,channels=channels,samplerate=rate)
                    self.stream=sd.InputStream(device=dev,callback=self.audio_callback,channels=channels,
                                               samplerate=rate,blocksize=0,dtype="float32")
                    self.stream.start();self.stream_rate=rate;break
                except Exception as exc:
                    last_error=str(exc)
                    if self.stream is not None:
                        try:self.stream.close()
                        except Exception:pass
                        self.stream=None
            if self.stream is None:
                raise RuntimeError(last_error or tr("Input kunne ikke åbnes"))
            self.connected=True;self.meter.connected=True;self.audio_error_text=""
            self.input_label.setText(tr("Lydinput: {name} · {rate} Hz").format(name=self.current_device_name,rate=self.stream_rate))
            self.save_settings()
        except Exception as exc:
            self.receive_audio_error(f"Lydinput kunne ikke startes: {exc}")

    def audio_callback(self,indata,frames,time_info,status):
        if status and getattr(status,"input_overflow",False):
            self.bridge.audio_warning.emit("Advarsel: kort lydudfald i input.")
        try:
            value=self.processor.process(indata,self.stream_rate)
            if self.recorder.active:
                peak=float(np.max(np.abs(indata))) if indata.size else 0.0
                self.recorder.feed(self.processor.raw_dbfs, peak, frames/self.stream_rate, bool(status))
            self.bridge.level_changed.emit(value, self.processor.quiet)
        except Exception as exc:
            self.bridge.audio_error.emit(tr("Fejl under lydmåling: {error}").format(error=exc))

    def sample_history(self):
        self.history.add(self.meter.level if self.connected else None, self.quiet)

    def receive_level(self,value,quiet):
        now=time.monotonic()
        if now-self.last_sample_at >= 0.10:
            self.last_sample_at=now
            with self.calibration_samples_lock:
                self.calibration_samples.append((now,self.processor.raw_dbfs))
        self.meter.level=value
        self.quiet=quiet;self.meter.quiet=quiet
        self.meter.update()

    def receive_audio_warning(self,message):
        # Transient overflow: warn, but do not falsely claim the stream is closed.
        self.input_label.setText(tr(message))

    def receive_audio_error(self,message):
        self.mobile_calibration.invalidate()
        with self.test_player.lock:self.test_player.stop()
        self.audio_error_text=message
        self.connected=False;self.meter.connected=False
        self.input_label.setText(tr("FEJL: {error}").format(error=tr(message)))
        self.meter.update()

    def set_gain(self,value):
        self.processor.gain=clamp(value,1,10000)
        self.save_settings()

    def set_limits(self,low,high):
        if not (1<=low<high<=99):return
        self.lower_limit=low;self.upper_limit=high
        self.meter.lower=low;self.meter.upper=high
        self.meter.update();self.save_settings()

    def change_marker(self,cmd):
        action=cmd["action"]
        if action=="add":
            self.markers.append({"id":secrets.token_hex(4),"level":cmd["level"],"name":cmd["name"]})
        elif action=="update":
            for m in self.markers:
                if m["id"]==cmd["id"]:
                    m.update(level=cmd["level"],name=cmd["name"])
        elif action=="delete":
            self.markers=[m for m in self.markers if m["id"]!=cmd["id"]]
        self.meter.markers=self.markers;self.meter.update();self.save_settings()

    def load_settings(self):
        if SETTINGS_FILE.exists():
            try:
                data=json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                if isinstance(data.get("window_width"),int):
                    self.resize(max(100,min(1200,data["window_width"])),self.height())
                self.processor.gain=clamp(float(data.get("gain_factor",350)),1,10000)
                low=int(data.get("green_limit",46));high=int(data.get("yellow_limit",82))
                if 1 <= low < high <= 99:
                    self.lower_limit=low;self.upper_limit=high
                self.markers=normalize_markers(data.get("markers",self.markers))
                self.current_device_index=data.get("device_index")
                self.current_device_name=str(data.get("device_name", ""))
                pin=str(data.get("web_pin") or "")
                if len(pin)>=6:self.web_pin=pin
                apin=str(data.get("admin_pin") or "")
                if len(apin)>=8:self.admin_pin=apin
                ppin=str(data.get("player_pin") or "")
                if len(ppin)>=8:self.player_pin=ppin
                secret=str(data.get("session_secret") or "")
                if len(secret)>=32:self.session_secret=secret
                if data.get("two_point_calibration"):
                    self.processor.calibration=validate_calibration(data["two_point_calibration"])
            except (OSError,ValueError,TypeError,KeyError) as exc:
                self.input_label.setText(tr("Indstillinger kunne ikke læses: {error}").format(error=exc))
        self.meter.lower=self.lower_limit;self.meter.upper=self.upper_limit
        self.meter.calibrated = self.processor.calibration is not None
        self.meter.markers=self.markers
        self.save_settings()

    def save_settings(self):
        data={"green_limit":self.lower_limit,"yellow_limit":self.upper_limit,
              "gain_factor":self.processor.gain,"device_index":self.current_device_index,
              "device_name":self.current_device_name,"markers":self.markers,"web_pin":self.web_pin,
              "admin_pin":self.admin_pin,"player_pin":self.player_pin,"session_secret":self.session_secret,
              "two_point_calibration":self.processor.calibration,"window_width":self.width(),"language":self.language}
        try:
            SETTINGS_FILE.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        except OSError as exc:
            self.input_label.setText(tr("Kan ikke gemme indstillinger: {error}").format(error=exc))

    def closeEvent(self,event):
        if not self._exit_requested and self.tray.isSystemTrayAvailable():
            self.hide()
            event.ignore()
            return
        if self.stream:
            try:self.stream.stop();self.stream.close()
            except Exception:pass
        self.tray.hide();self.save_settings();event.accept()
        QApplication.instance().quit()


if __name__=="__main__":
    application=QApplication(sys.argv)
    application.setQuitOnLastWindowClosed(False)
    application.setApplicationName("HallMeter")
    application.setApplicationVersion(VERSION)
    application.setWindowIcon(app_icon())
    win=MainWindow()  # ÅBN IKKE vinduet ved start; kun ikonet ved uret
    if win.tray.isSystemTrayAvailable():
        win.tray.showMessage("HallMeter", tr("Startet skjult. Højreklik på ikonet for at kalibrere og frigive visningen."), QSystemTrayIcon.MessageIcon.Information, 4500)
    else:
        win.show()  # fallback: ellers er programmet utilgængeligt
    sys.exit(application.exec())
