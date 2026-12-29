#!/usr/bin/env python3
# class7v.py — сайт класса 7В (Cloudinary для фото + JSON в облаке через keyvalue.immanuel.co)
# pip install fastapi uvicorn python-multipart cloudinary requests

import os
import json
import html as html_lib
from datetime import datetime
from typing import List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
import cloudinary
import cloudinary.uploader
import requests

app = FastAPI(title="7В — лучшие моменты")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEACHER_FILE = os.path.join(BASE_DIR, "teacher_text.txt")

CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "")
CLOUD_KEY = os.getenv("CLOUDINARY_API_KEY", "")
CLOUD_SECRET = os.getenv("CLOUDINARY_API_SECRET", "")
ADMIN_CODE = os.getenv("ADMIN_CODE", "7v-admin")

# бесплатный KV-сервис для хранения JSON (wishes и top4)
KV_BASE = os.getenv("KV_BASE", "https://keyvalue.immanuel.co/api/KeyVal")
KV_KEY_TOP = os.getenv("KV_KEY_TOP", "7v_top4")
KV_KEY_WISHES = os.getenv("KV_KEY_WISHES", "7v_wishes")

if CLOUD_NAME and CLOUD_KEY and CLOUD_SECRET:
    cloudinary.config(
        cloud_name=CLOUD_NAME,
        api_key=CLOUD_KEY,
        api_secret=CLOUD_SECRET,
        secure=True,
    )
    CLOUD_OK = True
else:
    CLOUD_OK = False

TEACHER_TEXT = (
    "7 в - очень крутые! Звонкие, быстрые, смелые и очень веселые! "
    "В любой непонятной ситуации - сделают, потом подумаем вместе;) люблю вас!"
)

def load_teacher_text() -> str:
    if os.path.exists(TEACHER_FILE):
        try:
            with open(TEACHER_FILE, "r", encoding="utf-8") as f:
                t = f.read().strip()
                if t:
                    return t
        except Exception:
            pass
    return TEACHER_TEXT

def kv_get(key: str, default):
    try:
        r = requests.get(f"{KV_BASE}/GetValue/{key}", timeout=8)
        if r.status_code == 200:
            txt = r.text.strip().strip('"')
            if not txt or txt in ("null", "None"):
                return default
            return json.loads(txt)
    except Exception:
        pass
    return default

def kv_set(key: str, data):
    try:
        requests.post(
            f"{KV_BASE}/UpdateValue/{key}",
            json=json.dumps(data, ensure_ascii=False),
            timeout=8,
        )
    except Exception:
        pass

def save_image(file: UploadFile) -> str:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Нужна картинка")
    if CLOUD_OK:
        try:
            res = cloudinary.uploader.upload(
                file.file,
                folder="class7v",
                resource_type="image",
            )
            return res["secure_url"]
        except Exception as e:
            raise HTTPException(500, f"Cloudinary: {e}")
    raise HTTPException(500, "Cloudinary не настроен (CLOUDINARY_*)")

def check_admin(code: str):
    if code != ADMIN_CODE:
        raise HTTPException(403, "Только админ")

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML.replace("{{TEACHER_TEXT}}", load_teacher_text().replace("&", "&amp;").replace("<", "&lt;"))

@app.get("/api/top")
async def get_top():
    return kv_get(KV_KEY_TOP, {"slots": ["", "", "", ""]})

@app.post("/api/top")
async def set_top(file: UploadFile = File(...), slot: int = Form(...), code: str = Form(...)):
    check_admin(code)
    if slot < 0 or slot > 3:
        raise HTTPException(400, "slot 0..3")
    url = save_image(file)
    data = kv_get(KV_KEY_TOP, {"slots": ["", "", "", ""]})
    if "slots" not in data or len(data["slots"]) != 4:
        data["slots"] = ["", "", "", ""]
    data["slots"][slot] = url
    kv_set(KV_KEY_TOP, data)
    return data

@app.get("/api/wishes")
async def get_wishes():
    return kv_get(KV_KEY_WISHES, [])

@app.post("/api/wishes")
async def add_wish(name: str = Form(...), text: str = Form(...)):
    name = name.strip()[:60]
    text = text.strip()[:500]
    if not name or not text:
        raise HTTPException(400, "Заполни имя и пожелание")
    items: List[dict] = kv_get(KV_KEY_WISHES, [])
    item = {
        "id": (items[0]["id"] + 1) if items else 1,
        "name": name,
        "text": text,
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    items.insert(0, item)
    kv_set(KV_KEY_WISHES, items)
    return item

@app.delete("/api/wishes/{item_id}")
async def del_wish(item_id: int, code: str):
    check_admin(code)
    items: List[dict] = kv_get(KV_KEY_WISHES, [])
    new = [x for x in items if x.get("id") != item_id]
    if len(new) == len(items):
        raise HTTPException(404, "не найдено")
    kv_set(KV_KEY_WISHES, new)
    return {"ok": True}

HTML = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>7В — лучшие моменты</title>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600;800;900&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#0a0a0c; --panel:#111115; --line:#24242e;
    --text:#f3f1ee; --muted:#9b968f;
    --orange:#ff7a18; --orange2:#ff9a3c;
  }
  *{box-sizing:border-box}
  html,body{margin:0; min-height:100%}
  body{
    background:radial-gradient(1000px 500px at 50% -10%, rgba(255,122,24,.22), transparent 60%), linear-gradient(180deg,#0a0a0c,#050506);
    color:var(--text); font-family:Inter,system-ui,sans-serif;
    overflow-x:hidden;
  }
  #snow-canvas, #fireworks-canvas{position:fixed; inset:0; width:100%; height:100%; pointer-events:none; z-index:2;}
  #fireworks-canvas{z-index:4;}
  .wrap{max-width:1180px; margin:0 auto; padding:0 20px 60px; position:relative; z-index:3;}
  .head{text-align:center; padding:44px 0 10px;}
  .kicker{display:inline-block; font-size:12px; letter-spacing:.28em; text-transform:uppercase; color:var(--orange2); border:1px solid rgba(255,122,24,.35); padding:7px 14px; border-radius:999px; background:rgba(255,122,24,.07); margin-bottom:14px;}
  h1{font-family:Montserrat,sans-serif; font-weight:900; font-size:clamp(64px,12vw,150px); line-height:.85; margin:0; letter-spacing:-.04em; background:linear-gradient(180deg,#fff 10%,var(--orange) 95%); -webkit-background-clip:text; background-clip:text; color:transparent; filter:drop-shadow(0 18px 40px rgba(255,122,24,.25));}
  .sub{margin:12px auto 0; max-width:520px; color:var(--muted); font-size:15px; line-height:1.55;}

  .top4{display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:26px 0 10px;}
  .slot{position:relative; aspect-ratio:4/3; border-radius:16px; overflow:hidden; border:1px solid var(--line); background:#121218;}
  .slot img{width:100%; height:100%; object-fit:cover; display:block;}
  .slot .empty{position:absolute; inset:0; display:grid; place-items:center; color:#444b5a; font-size:13px; text-align:center; padding:10px;}
  .slot .badge{position:absolute; left:8px; top:8px; background:rgba(0,0,0,.6); color:#fff; border:1px solid #333; border-radius:8px; font-size:11px; padding:3px 7px;}
  .slot .pick{position:absolute; right:8px; bottom:8px; background:linear-gradient(135deg,var(--orange),var(--orange2)); color:#140a02; border:none; border-radius:9px; padding:6px 10px; font-weight:700; font-size:12px; cursor:pointer;}
  .slot input{display:none;}

  .actions{display:flex; justify-content:center; margin:16px 0 4px;}
  .ny-btn{
    background:linear-gradient(135deg,#ff3b3b,#ff7a18,#ffd23c);
    color:#1a0d00; border:none; border-radius:999px; padding:14px 26px;
    font-family:Montserrat,sans-serif; font-weight:900; font-size:16px; cursor:pointer;
    box-shadow:0 12px 34px rgba(255,122,24,.35); transition:.2s;
  }
  .ny-btn:hover{transform:translateY(-2px); filter:brightness(1.05);}

  .greeting{margin:22px auto 0; max-width:860px; text-align:left; background:linear-gradient(180deg,rgba(255,122,24,.10),rgba(255,122,24,.02)), var(--panel); border:1px solid rgba(255,122,24,.35); border-radius:20px; padding:22px 24px; box-shadow:0 18px 50px rgba(0,0,0,.45);}
  .greeting .from{font-family:Montserrat,sans-serif; font-weight:800; font-size:15px; color:var(--orange2); margin-bottom:10px;}
  .greeting .text{white-space:pre-wrap; font-size:16px; line-height:1.7; color:#f7f4ef;}

  .section-title{display:flex; align-items:center; gap:12px; margin:40px 0 16px;}
  .section-title h2{font-family:Montserrat,sans-serif; font-size:22px; margin:0;}
  .section-title .line{flex:1; height:1px; background:linear-gradient(90deg,var(--line),transparent);}

  .form{background:var(--panel); border:1px solid var(--line); border-radius:18px; padding:18px; display:grid; gap:10px;}
  .form input, .form textarea{
    background:#0d0d12; border:1px solid var(--line); color:var(--text);
    padding:12px 14px; border-radius:12px; font:inherit; outline:none; width:100%;
  }
  .form textarea{min-height:80px; resize:vertical;}
  .form input:focus, .form textarea:focus{border-color:var(--orange);}
  .form button{
    justify-self:start; background:linear-gradient(135deg,var(--orange),var(--orange2)); color:#140a02;
    border:none; padding:12px 20px; border-radius:12px; font-weight:700; cursor:pointer; font:inherit;
  }
  .form button:hover{filter:brightness(1.06);}
  .msg{font-size:13px; color:var(--muted); min-height:18px;}

  .wishes{display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:14px; margin-top:14px;}
  .wish{background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:16px; position:relative;}
  .wish .name{font-family:Montserrat,sans-serif; font-weight:800; color:var(--orange2); font-size:14px; margin-bottom:6px;}
  .wish .text{font-size:14.5px; line-height:1.55; white-space:pre-wrap;}
  .wish .date{margin-top:10px; font-size:11.5px; color:var(--muted);}
  .wish .del{position:absolute; top:8px; right:8px; background:rgba(0,0,0,.7); color:#fff; border:1px solid #444; border-radius:8px; width:26px; height:26px; cursor:pointer;}
  .empty-note{padding:30px; text-align:center; color:var(--muted); border:1px dashed var(--line); border-radius:16px;}
  footer{margin-top:56px; text-align:center; color:var(--muted); font-size:12.5px;}
  @media (max-width:760px){ .top4{grid-template-columns:repeat(2,1fr);} }
</style>
</head>
<body>
<canvas id="snow-canvas"></canvas>
<canvas id="fireworks-canvas"></canvas>

<div class="wrap">
  <div class="head">
    <div class="kicker">Наш класс</div>
    <h1>7В</h1>
    <p class="sub">Лучшие моменты из школы: перемены, поездки, контрольные, которые мы пережили вместе.</p>
  </div>

  <div class="top4" id="top4"></div>

  <div class="actions">
    <button class="ny-btn" onclick="fireworks()">🎄 С Новым годом!</button>
  </div>

  <div class="greeting">
    <div class="from">С Новым годом! · Ирина Михайловна</div>
    <div class="text">{{TEACHER_TEXT}}</div>
  </div>

  <div class="section-title">
    <h2>Пожелания учителю и классу</h2>
    <div class="line"></div>
  </div>

  <div class="form">
    <input id="wish-name" type="text" placeholder="Твоё имя">
    <textarea id="wish-text" placeholder="Напиши пожелание Ирине Михайловне или нашему 7В…"></textarea>
    <button onclick="addWish()">Отправить пожелание</button>
    <div class="msg" id="wish-msg"></div>
  </div>

  <div class="wishes" id="wishes"></div>
  <footer>7В · сделано своими руками</footer>
</div>

<script>
/* снег */
(function(){
  const canvas = document.getElementById('snow-canvas');
  const ctx = canvas.getContext('2d');
  let w = canvas.width = window.innerWidth;
  let h = canvas.height = window.innerHeight;
  let flakes = [];
  window.addEventListener('resize', () => { w = canvas.width = window.innerWidth; h = canvas.height = window.innerHeight; });
  for(let i = 0; i < 120; i++){
    flakes.push({x:Math.random()*w,y:Math.random()*h,r:Math.random()*2.2+0.8,s:Math.random()*0.9+0.4,d:Math.random()*1-0.5,o:Math.random()*0.5+0.35});
  }
  function draw(){
    ctx.clearRect(0,0,w,h);
    for(const f of flakes){
      ctx.beginPath(); ctx.arc(f.x,f.y,f.r,0,Math.PI*2);
      ctx.fillStyle = 'rgba(255,255,255,'+f.o+')'; ctx.fill();
      f.y += f.s; f.x += f.d;
      if(f.y > h+5){f.y=-5; f.x=Math.random()*w;}
      if(f.x > w+5) f.x=-5;
      if(f.x < -5) f.x=w+5;
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

/* салют */
let fwActive = false;
function fireworks(){
  const canvas = document.getElementById('fireworks-canvas');
  const ctx = canvas.getContext('2d');
  let w = canvas.width = window.innerWidth;
  let h = canvas.height = window.innerHeight;
  const colors = ['#ff7a18','#ffd23c','#ff3b3b','#ffffff','#ff9a3c','#7fd1ff'];
  const parts = [];
  let bursts = 8;
  function burst(){
    const cx = Math.random()*w*0.8 + w*0.1;
    const cy = Math.random()*h*0.5 + h*0.1;
    const n = 40 + Math.floor(Math.random()*30);
    const color = colors[Math.floor(Math.random()*colors.length)];
    for(let i=0;i<n;i++){
      const a = (Math.PI*2)*i/n;
      const sp = Math.random()*3.2 + 1.2;
      parts.push({x:cx,y:cy,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp,life:1.0,color});
    }
  }
  let t = setInterval(()=>{ if(bursts-- > 0) burst(); else clearInterval(t); }, 260);
  function frame(){
    ctx.clearRect(0,0,w,h);
    for(const p of parts){
      p.x += p.vx; p.y += p.vy; p.vy += 0.035; p.life -= 0.012;
      if(p.life > 0){
        ctx.globalAlpha = Math.max(p.life,0);
        ctx.fillStyle = p.color;
        ctx.beginPath(); ctx.arc(p.x,p.y,2.2,0,Math.PI*2); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
    for(let i=parts.length-1;i>=0;i--) if(parts[i].life <= 0) parts.splice(i,1);
    if(parts.length || bursts > 0) requestAnimationFrame(frame);
    else { ctx.clearRect(0,0,w,h); fwActive=false; }
  }
  if(!fwActive){ fwActive = true; frame(); }
  window.addEventListener('resize', () => { w = canvas.width = window.innerWidth; h = canvas.height = window.innerHeight; });
}

/* верхние 4 фото */
function loadTop(){
  fetch('/api/top').then(r=>r.json()).then(data=>{
    const slots = data.slots || ['','','',''];
    const box = document.getElementById('top4');
    box.innerHTML = slots.map((url,i)=>`
      <div class="slot">
        ${url ? `<img src="${url}">` : `<div class="empty">Слот ${i+1}<br>нажми «поставить»</div>`}
        <div class="badge">${i+1}</div>
        <label class="pick">поставить<input type="file" accept="image/*" onchange="setTop(${i}, this)"></label>
      </div>
    `).join('');
  });
}

async function setTop(slot, input){
  const file = input.files[0];
  if(!file) return;
  let code = prompt('Код админа:');
  if(!code) return;
  const fd = new FormData();
  fd.append('file', file);
  fd.append('slot', slot);
  fd.append('code', code);
  const r = await fetch('/api/top', {method:'POST', body: fd});
  if(r.ok) loadTop();
  else alert('Неверный код или ошибка');
}

/* пожелания */
async function addWish(){
  const msg = document.getElementById('wish-msg');
  const name = document.getElementById('wish-name').value.trim();
  const text = document.getElementById('wish-text').value.trim();
  if(!name || !text){ msg.textContent = 'Заполни имя и пожелание'; return; }
  const fd = new FormData();
  fd.append('name', name);
  fd.append('text', text);
  msg.textContent = 'Отправляю…';
  try{
    const r = await fetch('/api/wishes', {method:'POST', body: fd});
    const data = await r.json();
    if(!r.ok){ msg.textContent = 'Ошибка: ' + (data.detail || r.status); return; }
    msg.textContent = 'Пожелание добавлено!';
    document.getElementById('wish-name').value = '';
    document.getElementById('wish-text').value = '';
    loadWishes();
  }catch(e){ msg.textContent = 'Ошибка сети: ' + e; }
}

async function loadWishes(){
  const r = await fetch('/api/wishes');
  const items = await r.json();
  const box = document.getElementById('wishes');
  if(!items.length){
    box.innerHTML = '<div class="empty-note">Пока пожеланий нет. Будь первым!</div>';
    return;
  }
  box.innerHTML = items.map(w=>`
    <div class="wish">
      <button class="del" onclick="delWish(${w.id})">✕</button>
      <div class="name">${escapeHtml(w.name)}</div>
      <div class="text">${escapeHtml(w.text)}</div>
      <div class="date">${w.created.replace('T',' ').slice(0,16)}</div>
    </div>
  `).join('');
}

async function delWish(id){
  const code = prompt('Код админа:');
  if(!code) return;
  const r = await fetch(`/api/wishes/${id}?code=${encodeURIComponent(code)}`, {method:'DELETE'});
  if(r.ok) loadWishes();
  else alert('Неверный код');
}

function escapeHtml(s){
  return s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

loadTop();
loadWishes();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))