"""Retro pixel visual effects for the site: the UFO progress meter, the story intro and the
spaceship console. Each function returns a small self-contained HTML page (canvas + JavaScript)
that app.py shows with st.iframe. All pixel art is drawn in code.
"""
import json

FONT = "@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');"

# Shared JavaScript: pixel sprites and drawing helpers.
SPRITES_JS = r"""
const PAL = {
  D:'#8EF9FF', d:'#3FB6C9', A:'#7CFF6B', a:'#3E9E36', K:'#05060F', W:'#FFFFFF',
  M:'#B7BEDF', m:'#6B739C', L:'#FFD166', P:'#FF6BD6', G:'#8C8FA3', g:'#5A5D70', O:'#FFB86B', R:'#FF4D4D', r:'#8B1E3F'
};
// Zib's saucer: glass dome with Zib inside (three eyes), metal hull, blinking lights.
const UFO = [
  "......DDDD......",
  "....DDAAAADD....",
  "...DAKAAKAKAD...",
  "...DAAAAAAAAD...",
  "...DDAAWWAADD...",
  ".mMMMMMMMMMMMMm.",
  "MML MMLMMLMM LMM".replace(/ /g,'M'),
  ".mmmmmmmmmmmmmm.",
  "...m..m..m..m..."
];
const ROCK = [
  "...GGGG...",
  ".GGGGGGGG.",
  "GGgGGGGGGG",
  "GGGGGGggGG",
  "GGGGGGggGG",
  "GggGGGGGGG",
  ".GGGGGGgG.",
  "..GGGGGG.."
];
const ENEMY = [
  "....RRRRRR....",
  "..RRrrrrrrRR..",
  "RRrrLrrrrLrrRR",
  "RRRRRRRRRRRRRR",
  ".rR..rRRr..Rr.",
  "..r........r.."
];
function solarFlare(ctx, cx, reach, t) {
  // a pixel sun peeking in from the top edge, with a flare that lashes down toward the flight path
  const R = 14;
  for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) {
    const d = Math.sqrt(x*x + y*y); if (d > R) continue;
    ctx.fillStyle = d > R - 2 ? '#FF6BD6' : ((x*3 + y*5 + Math.floor(t*6)) % 7 === 0 ? '#FFFFFF' : (d < R*0.6 ? '#FFD166' : '#FFB86B'));
    ctx.fillRect(Math.round(cx + x), Math.round(-5 + y), 1, 1);
  }
  const len = reach * (0.55 + 0.45 * Math.sin(t*5));
  for (let k = 0; k < len; k++) {
    const x = cx + Math.sin(k/5 + t*8) * 4;
    ctx.fillStyle = k % 3 === 0 ? '#FFFFFF' : (k % 2 ? '#FFD166' : '#FF6BD6');
    ctx.fillRect(Math.round(x) - 1, 8 + k, 3, 1);
  }
}
function sprite(ctx, rows, x, y, s, swap) {
  rows.forEach((r, j) => { for (let i = 0; i < r.length; i++) {
    let ch = r[i]; if (ch === '.') continue;
    if (swap && swap[ch]) ch = swap[ch];
    ctx.fillStyle = PAL[ch] || ch; ctx.fillRect(Math.round(x + i*s), Math.round(y + j*s), s, s);
  }});
}
function blackHole(ctx, cx, cy, R, t) {
  for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) {
    const d = Math.sqrt(x*x + y*y); if (d > R) continue;
    const ang = Math.atan2(y, x) + t*3;
    let col;
    if (d < R*0.45) col = '#000000';
    else if (d < R*0.62) col = (Math.sin(ang*3) > 0) ? '#FFB86B' : '#FF6BD6';
    else col = (Math.sin(ang*2 + d) > 0.2) ? '#6B2FBF' : '#2A1A4A';
    ctx.fillStyle = col; ctx.fillRect(Math.round(cx + x), Math.round(cy + y), 1, 1);
  }
}
function makeStars(n, W, H) {
  return Array.from({length: n}, () => ({x: Math.random()*W, y: Math.random()*H, z: Math.random()*0.9 + 0.1,
    c: Math.random() < 0.15 ? '#7CFF6B' : (Math.random() < 0.15 ? '#C9A8FF' : '#FFFFFF')}));
}
"""


def ufo_meter(step, total, mode, height=300):
    """The progress meter. mode: 'idle' (UFO waits at the start), 'dodge' (fly from the
    previous checkpoint to this one around an obstacle) or 'warp' (light speed to the results)."""
    obstacle = ["ship", "rock", "hole", "flare"][step % 4]
    cfg = json.dumps(dict(step=step, total=total, mode=mode, obstacle=obstacle))
    return f"""
<style>{FONT}
html,body{{margin:0;background:transparent;overflow:hidden}}
#wrap{{position:relative;height:{height - 20}px;margin:6px;background:#05060F;
  border:4px solid #7CFF6B;box-shadow:0 0 0 4px #05060F,0 0 0 8px #C9A8FF,0 0 24px 8px #7CFF6B33}}
canvas{{width:100%;height:100%;display:block;image-rendering:pixelated}}
.hud{{position:absolute;font-family:'Press Start 2P',monospace;font-size:10px;letter-spacing:1px}}
#l{{left:12px;top:10px;color:#7CFF6B;text-shadow:0 0 6px #7CFF6B}}
#r{{right:12px;top:10px;color:#FFB86B;text-shadow:0 0 6px #FFB86B;opacity:0;transition:opacity .3s}}
#big{{left:0;right:0;top:42%;text-align:center;font-size:20px;color:#FFFFFF;opacity:0;
  text-shadow:0 0 12px #8EF9FF,0 0 24px #7CFF6B;transition:opacity .25s}}
</style>
<div id="wrap"><canvas id="c"></canvas>
<div class="hud" id="l"></div><div class="hud" id="r"></div><div class="hud" id="big"></div></div>
<script>
{SPRITES_JS}
const CFG = {cfg};
const S = 3, c = document.getElementById('c'), ctx = c.getContext('2d');
const r = c.getBoundingClientRect(); const W = c.width = Math.floor(r.width / S), H = c.height = Math.floor(r.height / S);
ctx.imageSmoothingEnabled = false;
const stars = makeStars(110, W, H);
const left = document.getElementById('l'), right = document.getElementById('r'), big = document.getElementById('big');
const M = 14, U = 32, cy = Math.floor(H*0.42);
const px = k => M + (W - 2*M - U - 26) * k / CFG.total;
const ease = t => t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2)/2;
const x0 = px(Math.max(CFG.step - 1, 0)), x1 = px(CFG.step);
const ox = (x0 + x1)/2 + U/2, dir = {{rock: -1, hole: 1, flare: 1, ship: -1}}[CFG.obstacle];
const DUR = CFG.mode === 'warp' ? 2800 : 1500;
left.textContent = CFG.mode === 'warp' ? 'MISSION COMPLETE' :
  (CFG.step === 0 ? 'LAUNCH PAD · FAMILY CHECK' : 'QUESTION ' + CFG.step + ' OF ' + CFG.total);
const t0 = performance.now();

function earth(x, y, R) {{
  for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {{
    const d = Math.sqrt(i*i + j*j); if (d > R) continue;
    const land = Math.sin(i*0.9) + Math.cos(j*1.1 + i*0.4) > 0.6;
    ctx.fillStyle = d > R - 1 ? '#8EF9FF' : (land ? '#3E9E36' : '#2D6BFF');
    ctx.fillRect(x + i, y + j, 1, 1);
  }}
}}
function track(kNow) {{
  const ty = H - 10;
  for (let x = M; x < px(CFG.total) + U/2; x += 3) {{ ctx.fillStyle = '#2C3A6B'; ctx.fillRect(x, ty, 2, 1); }}
  for (let k = 0; k <= CFG.total; k++) {{
    const x = Math.round(px(k) + U/2);
    const done = k <= kNow;
    ctx.fillStyle = done ? '#7CFF6B' : '#2C3A6B';
    ctx.fillRect(x - 2, ty - 2, 5, 5);
    if (k === Math.round(kNow) && Math.floor(performance.now()/300) % 2) {{ ctx.fillStyle = '#FFFFFF'; ctx.fillRect(x - 1, ty - 1, 3, 3); }}
  }}
  earth(W - 16, ty - 8, 9);
}}

function frame(now) {{
  const t = Math.min(1, (now - t0) / DUR), e = ease(t);
  ctx.fillStyle = '#05060F'; ctx.fillRect(0, 0, W, H);
  const warp = CFG.mode === 'warp';
  const speed = warp ? 0.4 + Math.pow(t, 2.2) * 26 : 0.35;
  for (const s of stars) {{
    s.x -= s.z * speed; if (s.x < -40) {{ s.x = W + Math.random()*20; s.y = Math.random()*H; }}
    ctx.fillStyle = s.c;
    const len = warp ? Math.max(1, Math.floor(s.z * speed * 3)) : 1;
    ctx.fillRect(Math.round(s.x), Math.round(s.y), len, 1);
  }}
  let ux, uy;
  if (CFG.mode === 'dodge') {{
    if (CFG.obstacle === 'hole') blackHole(ctx, Math.round(ox), cy + 8, 11, now/1000);
    else if (CFG.obstacle === 'flare') solarFlare(ctx, Math.round(ox), cy + 14, now/1000);
    else if (CFG.obstacle === 'ship') {{
      const sx = ox + 4 + Math.sin(now/400) * 3, sy = cy + 4 + Math.round(Math.sin(now/250) * 2);
      for (let i = 0; i < 4; i++) {{  // laser bolts fired along the flight path
        const lx = sx - ((now/4 + i*30) % 120);
        ctx.fillStyle = i % 2 ? '#FF4D4D' : '#FFD166'; ctx.fillRect(Math.round(lx), cy + 9, 6, 1);
      }}
      sprite(ctx, ENEMY, sx, sy, 2, Math.floor(now/150) % 2 ? {{L: 'W'}} : null);
    }}
    else sprite(ctx, ROCK, ox - 10, cy - 1 + Math.sin(now/300)*2, 2);
    ux = x0 + (x1 - x0) * e; uy = cy + dir * Math.sin(Math.PI * e) * 30;
    if (t > 0.55) {{ right.textContent = {{rock: 'ASTEROID DODGED!', hole: 'BLACK HOLE DODGED!', flare: 'SOLAR FLARE AVOIDED!', ship: 'ENEMY SHIP EVADED!'}}[CFG.obstacle]; right.style.opacity = 1; }}
    track(Math.max(CFG.step - 1, 0) + e);
  }} else if (warp) {{
    const shake = t < 0.3 ? (Math.random() - .5) * 2 : 0;
    ux = x1 + Math.pow(Math.max(0, t - 0.25) / 0.75, 2.5) * (W + 60) + shake; uy = cy + shake;
    if (t > 0.15) {{ big.textContent = t < 0.6 ? 'LIGHT SPEED!' : 'SCANNING 3,222 EARTH COUNTIES...'; big.style.opacity = 1; }}
    track(CFG.total);
    if (t > 0.85) {{ ctx.fillStyle = 'rgba(255,255,255,' + ((t - 0.85) / 0.15 * 0.8) + ')'; ctx.fillRect(0, 0, W, H); }}
  }} else {{
    ux = x1; uy = cy; track(0);
  }}
  const bob = warp ? 0 : Math.round(Math.sin(now/250) * 2);
  // engine glow
  ctx.fillStyle = Math.floor(now/90) % 2 ? '#7CFF6B' : '#FFD166';
  ctx.fillRect(Math.round(ux) - 3, Math.round(uy) + 12 + bob, 3, 2);
  const blink = Math.floor(now/200) % 2 ? {{L: 'P'}} : null;
  sprite(ctx, UFO, ux, uy + bob, 2, blink);
  requestAnimationFrame(frame);
}}
requestAnimationFrame(frame);
</script>
"""


STORY = [
    ("PLANET KRELLOQ-7 · THREE DAYS AGO",
     "Meet ZIB QUORVAX. Three eyes. Two hearts. One dream: a job in finance. He graduated top of his class "
     "from Krelloq Polytechnic (go Fighting Space Slugs!) with a degree in Intergalactic Corporate Finance."),
    ("THE GREAT GLORP CRASH",
     "Krelloq's whole economy ran on one currency: the Glorp, a single gemstone the size of a moon. "
     "Last Tuesday the Central Bank's mascot, a very large worm named Kevin, ate it. Unemployment is now 97%. "
     "The other 3% are Kevin's lawyers."),
    ("ZIB DOES HIS RESEARCH",
     "For years Zib has secretly watched Earth TV. He has studied 4,000 hours of financial news and one episode "
     "of a home-renovation show, which he believes is also about finance. His findings: Earth has jobs, "
     "spreadsheets, and something called 'brunch'. He is ready."),
    ("THE TWIST",
     "Zib's saucer was bought used, from a dealer named Kevin's cousin. It has fuel for exactly ONE landing. "
     "Pick wrong and Zib spends eternity paying $4,000 a month in rent in a town with no jobs. "
     "He needs a human to tell his scanners what matters. That human is you."),
]


def story_intro(height=430):
    """The story: four pixel panels with a typewriter effect and a NEXT button inside the frame."""
    panels = json.dumps(STORY)
    return f"""
<style>{FONT}
html,body{{margin:0;background:transparent;overflow:hidden}}
#wrap{{position:relative;height:{height - 20}px;margin:6px;background:#05060F;border:4px solid #C9A8FF;
  box-shadow:0 0 0 4px #05060F,0 0 0 8px #7CFF6B,0 0 28px 8px #C9A8FF33;display:flex}}
canvas{{width:38%;height:100%;image-rendering:pixelated;border-right:4px solid #C9A8FF}}
#txt{{flex:1;padding:18px 22px;color:#E4F5E6;font-family:'VT323',monospace;font-size:24px;line-height:1.25;position:relative}}
#hd{{font-family:'Press Start 2P',monospace;font-size:11px;color:#7CFF6B;text-shadow:0 0 6px #7CFF6B;margin-bottom:14px}}
#cur{{display:inline-block;width:10px;height:20px;background:#7CFF6B;vertical-align:-3px;animation:b 1s steps(1) infinite}}
@keyframes b{{50%{{opacity:0}}}}
#nav{{position:absolute;bottom:14px;right:18px;display:flex;gap:10px;align-items:center}}
button{{font-family:'Press Start 2P',monospace;font-size:10px;background:#0F1633;color:#7CFF6B;border:3px solid #7CFF6B;
  padding:9px 12px;cursor:pointer;box-shadow:4px 4px 0 #7CFF6B55}}
button:hover{{background:#7CFF6B;color:#05060F}}
#dots{{font-family:'Press Start 2P';font-size:10px;color:#C9A8FF;margin-right:8px}}
</style>
<div id="wrap"><canvas id="c"></canvas>
<div id="txt"><div id="hd"></div><span id="body"></span><span id="cur"></span>
<div id="nav"><span id="dots"></span><button id="prev">◀ BACK</button><button id="next">NEXT ▶</button></div></div></div>
<script>
{SPRITES_JS}
const P = {panels};
const S = 4, c = document.getElementById('c'), ctx = c.getContext('2d');
const rc = c.getBoundingClientRect(); const W = c.width = Math.floor(rc.width / S), H = c.height = Math.floor(rc.height / S);
ctx.imageSmoothingEnabled = false;
const stars = makeStars(50, W, H);
let page = 0, shown = 0, tStart = performance.now();
const hd = document.getElementById('hd'), body = document.getElementById('body'), dots = document.getElementById('dots');
// Zib, big: three eyes, antennae, suit and tie.
const ZIB = [
  "...A.......A...",
  "....A.....A....",
  "....AAAAAAA....",
  "...AAAAAAAAA...",
  "..AAWKAWKAWKA..",
  "..AAAAAAAAAAA..",
  "..AAAAKKKAAAA..",
  "...AAAAAAAAA...",
  ".....AAAAA.....",
  "...mmmmWmmmm...",
  "..mmmmWPWmmmm..",
  ".AmmmmWPWmmmmA.",
  ".AmmmmmPmmmmmA.",
  "...mmmmmmmmm...",
  "...mm.....mm...",
  "...KK.....KK..."
];
function planet(x, y, R, col1, col2) {{
  for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {{
    const d = Math.sqrt(i*i + j*j); if (d > R) continue;
    ctx.fillStyle = ((i + j) % 5 === 0 || d > R - 1) ? col2 : col1; ctx.fillRect(x + i, y + j, 1, 1);
  }}
}}
function scene(now) {{
  ctx.fillStyle = '#05060F'; ctx.fillRect(0, 0, W, H);
  for (const s of stars) {{ s.x -= s.z * 0.08; if (s.x < 0) s.x = W; ctx.fillStyle = s.c; ctx.fillRect(Math.round(s.x), Math.round(s.y), 1, 1); }}
  const bob = Math.round(Math.sin(now/400) * 1.5);
  if (page === 0) {{ planet(W - 14, 16, 9, '#6B2FBF', '#C9A8FF'); sprite(ctx, ZIB, W/2 - 15, H/2 - 16 + bob, 2); }}
  if (page === 1) {{ // Kevin the worm eating the Glorp
    planet(W/2, H/2 - 6, 11, '#FFD166', '#FFB86B');
    for (let i = 0; i < 9; i++) {{ ctx.fillStyle = i % 2 ? '#FF6BD6' : '#C9A8FF';
      ctx.fillRect(Math.round(8 + i*4), Math.round(H - 16 + Math.sin(now/200 + i)*3), 4, 4); }}
    ctx.fillStyle = '#05060F'; ctx.fillRect(43, Math.round(H - 15 + Math.sin(now/200 + 8)*3), 1, 1);
  }}
  if (page === 2) {{ // Zib watching a TV
    ctx.fillStyle = '#6B739C'; ctx.fillRect(W/2 - 14, 10, 28, 20);
    ctx.fillStyle = Math.floor(now/400) % 2 ? '#7CFF6B' : '#8EF9FF'; ctx.fillRect(W/2 - 12, 12, 24, 16);
    ctx.fillStyle = '#05060F'; for (let i = 0; i < 5; i++) ctx.fillRect(W/2 - 10 + i*5, 24 - (i*3 + Math.floor(now/300)) % 10, 3, 2);
    sprite(ctx, ZIB, W/2 - 15, H - 34 + bob, 2);
  }}
  if (page === 3) {{ // the saucer with a fuel gauge on empty
    sprite(ctx, UFO, W/2 - 16, H/2 - 14 + bob, 2, Math.floor(now/200) % 2 ? {{L: 'P'}} : null);
    ctx.fillStyle = '#2C3A6B'; ctx.fillRect(W/2 - 15, H - 14, 30, 5);
    ctx.fillStyle = Math.floor(now/300) % 2 ? '#FF6BD6' : '#FFD166'; ctx.fillRect(W/2 - 15, H - 14, 3, 5);
  }}
  // typewriter
  const full = P[page][1];
  shown = Math.min(full.length, Math.floor((now - tStart) / 22));
  body.textContent = full.slice(0, shown);
  requestAnimationFrame(scene);
}}
function show(p) {{
  page = Math.max(0, Math.min(P.length - 1, p)); tStart = performance.now();
  hd.textContent = P[page][0]; dots.textContent = (page + 1) + '/' + P.length;
  document.getElementById('prev').style.visibility = page ? 'visible' : 'hidden';
  document.getElementById('next').style.visibility = page < P.length - 1 ? 'visible' : 'hidden';
}}
document.getElementById('next').onclick = () => {{ if (shown < P[page][1].length) tStart = -1e9; else show(page + 1); }};
document.getElementById('prev').onclick = () => show(page - 1);
show(0); requestAnimationFrame(scene);
</script>
"""


def console_strip(message, height=150):
    """The bottom of the viewport: the back of Zib's head, his console, and what he is saying."""
    msg = json.dumps(message)
    return f"""
<style>{FONT}
html,body{{margin:0;background:transparent;overflow:hidden}}
#wrap{{position:relative;height:{height - 12}px;margin:0 6px;background:linear-gradient(#1a2142,#0b0f24);
  border:4px solid #6B739C;border-top:6px solid #B7BEDF;display:flex;align-items:center}}
canvas{{height:100%;image-rendering:pixelated}}
#say{{flex:1;margin:0 16px;padding:10px 14px;background:#05060F;border:3px solid #7CFF6B;color:#E4F5E6;
  font-family:'VT323',monospace;font-size:22px;line-height:1.2;box-shadow:4px 4px 0 #7CFF6B44}}
#say b{{color:#7CFF6B;font-family:'Press Start 2P';font-size:10px;font-weight:normal}}
</style>
<div id="wrap"><canvas id="c" width="80" height="34"></canvas><div id="say"><b>ZIB:</b> <span id="m"></span></div></div>
<script>
{SPRITES_JS}
const ctx = document.getElementById('c').getContext('2d'); ctx.imageSmoothingEnabled = false;
// the back of Zib's head, looking out at Earth, with his console
const HEAD = [
  "......A.......A......",
  ".......A.....A.......",
  ".......AAAAAAA.......",
  "......AAAAAAAAA......",
  ".....AAAAAAAAAAA.....",
  ".....AAAAaAAAAAA.....",
  ".....AAAAAAAAAAA.....",
  "......AAAAAAAAA......",
  ".......AAAAAAA.......",
  ".....mmmmmmmmmmm.....",
  "...mmmmmmmmmmmmmmm...",
  "..mmmmmmmmmmmmmmmmm.."
];
const M = {msg}; let t0 = performance.now();
function f(now) {{
  ctx.fillStyle = '#0b0f24'; ctx.fillRect(0, 0, 80, 34);
  sprite(ctx, HEAD, 14, 6 + Math.round(Math.sin(now/500)), 2);
  // console lights
  const cols = ['#7CFF6B', '#FF6BD6', '#FFD166', '#8EF9FF'];
  for (let i = 0; i < 6; i++) {{ ctx.fillStyle = (Math.floor(now/250) + i) % 3 ? '#2C3A6B' : cols[i % 4]; ctx.fillRect(2 + i*2, 28, 1, 1); ctx.fillRect(64 + i*2, 28, 1, 1); }}
  document.getElementById('m').textContent = M.slice(0, Math.floor((now - t0) / 18));
  requestAnimationFrame(f);
}}
requestAnimationFrame(f);
</script>
"""
