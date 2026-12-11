"""Retro pixel visual effects for the site: the UFO progress meter, the story intro and the
spaceship console. Each function returns a small self-contained HTML page (canvas + JavaScript)
that app.py shows with st.iframe. All pixel art is drawn in code.
"""
import json

FONT = "@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');"

# Zib's sound system (runs on the Streamlit page so music survives page changes).
AUDIO_ENGINE = r"""
// Zib's sound system. It runs in the Streamlit page itself (the parent of each little screen),
// so the music keeps playing while the page changes between questions. Every sound is made
// live with the Web Audio API: no sound files are downloaded or stored.
const W = window, D = W.document, store = W.localStorage;
let on = store.getItem('zibSound') !== 'off';
let ctx = null, master, music, fx, timer = null, nextT = 0, step = 0, last = null;
const STEP = 0.15;
const hz = m => 440 * Math.pow(2, (m - 69) / 12);
// an original chiptune loop in A minor: Am, F, Dm, E
const CHORDS = [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]];
const ARP = [0, 1, 2, 3, 2, 1, 0, 1];
const LEAD = [76,0,0,74,72,0,69,0, 72,0,0,0,69,0,65,0, 69,0,0,67,65,0,62,0, 64,0,68,0,71,0,0,0];
function ensure() {
  if (!ctx) {
    const AC = W.AudioContext || W.webkitAudioContext; if (!AC) return null;
    ctx = new AC(); master = ctx.createGain(); master.gain.value = 0.5; master.connect(ctx.destination);
    music = ctx.createGain(); music.gain.value = 0.22; music.connect(master);
    fx = ctx.createGain(); fx.gain.value = 0.6; fx.connect(master);
  }
  if (ctx.state === 'suspended') ctx.resume();
  return ctx;
}
function tone(type, f0, f1, t, dur, vol, dest) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(f0, t);
  if (f1) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  o.connect(g); g.connect(dest || fx); o.start(t); o.stop(t + dur + 0.02);
}
function noise(t, dur, vol, type, f0, f1, dest) {
  const n = Math.max(1, Math.floor(ctx.sampleRate * dur)), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const src = ctx.createBufferSource(); src.buffer = b;
  const fl = ctx.createBiquadFilter(); fl.type = type; fl.frequency.setValueAtTime(f0, t);
  if (f1) fl.frequency.exponentialRampToValueAtTime(f1, t + dur);
  const g = ctx.createGain(); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  src.connect(fl); fl.connect(g); g.connect(dest || fx); src.start(t); src.stop(t + dur);
}
function beat(i, t) {
  const k = i % 8, ch = CHORDS[Math.floor(i / 8) % 4], tones = [ch[0], ch[1], ch[2], ch[0] + 12];
  tone('square', hz(tones[ARP[k]] + 12), 0, t, 0.12, 0.05, music);
  if (k === 0 || k === 3 || k === 4 || k === 6) tone('triangle', hz(ch[0] - 12), 0, t, 0.22, 0.3, music);
  if (k % 2 === 1) noise(t, 0.04, 0.05, 'highpass', 7000, 0, music);
  const n = LEAD[i % 32];
  if (Math.floor(i / 32) % 2 === 1 && n) tone('triangle', hz(n), 0, t, 0.3, 0.16, music);
}
function tick() {
  if (!ctx || !on) return;
  if (nextT < ctx.currentTime) nextT = ctx.currentTime + 0.05;
  while (nextT < ctx.currentTime + 0.25) { beat(step, nextT); nextT += STEP; step++; }
}
function startMusic() { if (timer || !ensure()) return; nextT = ctx.currentTime + 0.1; timer = W.setInterval(tick, 60); }
function stopMusic() { if (timer) { W.clearInterval(timer); timer = null; } }
const FX = {
  blip: t => tone('square', 880, 0, t, 0.06, 0.08),
  lock: t => { tone('square', 660, 0, t, 0.08, 0.12); tone('square', 990, 0, t + 0.09, 0.16, 0.12); },
  scan: t => tone('sine', 400, 900, t, 0.25, 0.12),
  rock: t => { noise(t, 0.6, 0.35, 'bandpass', 300, 2500); tone('sine', 140, 40, t + 0.05, 0.35, 0.4); },
  hole: t => { tone('sine', 700, 50, t, 1.1, 0.3); tone('triangle', 350, 30, t + 0.1, 1.0, 0.2); noise(t, 1.0, 0.25, 'lowpass', 400, 80); },
  flare: t => { noise(t, 0.9, 0.4, 'lowpass', 8000, 300); tone('sawtooth', 180, 900, t, 0.5, 0.12); },
  ship: t => { for (let k = 0; k < 3; k++) tone('square', 1500, 180, t + k * 0.17, 0.15, 0.16);
               noise(t + 0.55, 0.4, 0.2, 'bandpass', 2000, 400); },
  warp: t => { tone('sawtooth', 80, 2400, t, 2.4, 0.16); tone('square', 120, 1800, t + 0.2, 2.2, 0.08);
               noise(t + 0.3, 2.2, 0.2, 'bandpass', 200, 6000); },
  podium: t => {
    [1.3, 1.6, 1.9].forEach((d, k) => { tone('square', 1100 + k * 220, 0, t + d, 0.06, 0.1); tone('square', 1650 + k * 220, 0, t + d + 0.06, 0.12, 0.1); });
    tone('sine', 300, 1200, t + 2.5, 0.9, 0.15);
    [72, 76, 79, 84, 79, 84].forEach((m, k) => tone('square', hz(m), 0, t + 3.4 + k * 0.13, k === 5 ? 0.7 : 0.14, 0.13));
    tone('triangle', hz(48), 0, t + 4.05, 0.7, 0.3);
  },
};
function play(name, delay) { if (!on || D.hidden || !ensure() || ctx.state !== 'running' || !FX[name]) return; FX[name](ctx.currentTime + (delay || 0)); }
function kick() { if (on && !D.hidden && ensure()) startMusic(); }
// the sound switch, pinned to the bottom-right corner of the page
const old = D.getElementById('zib-sound'); if (old) old.remove();
const btn = D.createElement('button'); btn.id = 'zib-sound';
btn.style.cssText = 'position:fixed;right:18px;bottom:18px;z-index:999999;font-family:"Press Start 2P",monospace;' +
  'font-size:10px;padding:10px 12px;background:#0F1633;border:3px solid;box-shadow:4px 4px 0 #7CFF6B55;cursor:pointer;border-radius:0';
function label() { btn.textContent = on ? '♪ SOUND: ON' : '♪ SOUND: OFF'; btn.style.color = btn.style.borderColor = on ? '#7CFF6B' : '#6B739C'; }
btn.onclick = e => { e.stopPropagation(); on = !on; store.setItem('zibSound', on ? 'on' : 'off'); label();
  if (on) { kick(); play('blip'); } else stopMusic(); };
D.body.appendChild(btn); label();
// any click on the page starts the music (browsers only allow sound after a click) and makes a blip
D.addEventListener('pointerdown', e => { if (e.target === btn) return; kick(); if (e.target.closest && e.target.closest('button')) play('blip'); }, true);
// pause all sound while the page is not on screen (another tab, a minimized window), resume on return
function onVisibility() {
  if (!ctx) return;
  if (D.hidden) ctx.suspend(); else if (on) ctx.resume();
}
D.addEventListener('visibilitychange', onVisibility);
try { if (W.top !== W) W.top.document.addEventListener('visibilitychange', onVisibility); } catch (e) {}
return { play, kick, once(key, name, delay) { if (key === last) return; last = key; play(name, delay); } };
"""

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
AUDIO_BOOT = """
// connect to Zib's sound system on the Streamlit page, installing it the first time
const ZA = (function () {
  let P = window;
  try { if (window.parent && window.parent.document) P = window.parent; } catch (e) { P = window; }
  try { if (!P.__zibAudio) P.__zibAudio = new P.Function(ENGINE)(); return P.__zibAudio; }
  catch (e) { return { play() {}, kick() {}, once() {} }; }
})();
""".replace("ENGINE", json.dumps(AUDIO_ENGINE))
SPRITES_JS = SPRITES_JS + AUDIO_BOOT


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
const SOUND_KEY = CFG.mode + CFG.step + '/' + CFG.total;
let sounded = false;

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
  if (!sounded && CFG.mode !== 'idle' && (CFG.mode === 'warp' || t > 0.2)) {{
    sounded = true; ZA.once(SOUND_KEY, CFG.mode === 'warp' ? 'warp' : CFG.obstacle);
  }}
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
document.getElementById('next').onclick = () => {{ ZA.kick(); ZA.play('blip'); if (shown < P[page][1].length) tStart = -1e9; else show(page + 1); }};
document.getElementById('prev').onclick = () => {{ ZA.kick(); ZA.play('blip'); show(page - 1); }};
show(0); requestAnimationFrame(scene);
</script>
"""


def console_strip(message, height=150, sound=None):
    """The bottom of the viewport: the back of Zib's head, his console, and what he is saying.
    sound: optional sound to play once when this message first appears ('scan' or 'lock')."""
    msg = json.dumps(message)
    snd = json.dumps(sound)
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
if ({snd}) ZA.once('console:' + M, {snd});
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


def podium(top3, height=400):
    """The results celebration: three podium blocks rise, medals drop onto them, Zib's saucer flies
    in and beams Zib down beside first place, then confetti and fireworks. top3 is a list of up to
    three dicts with 'place' (county name) and 'fit' (fit score)."""
    data = json.dumps(top3)
    return f"""
<style>{FONT}
html,body{{margin:0;background:transparent;overflow:hidden}}
#wrap{{position:relative;height:{height - 20}px;margin:6px;background:#05060F;border:4px solid #FFD166;
  box-shadow:0 0 0 4px #05060F,0 0 0 8px #C9A8FF,0 0 28px 8px #FFD16633}}
canvas{{position:absolute;left:0;top:0;width:100%;height:calc(100% - 62px);image-rendering:pixelated}}
#banner{{position:absolute;left:0;right:0;top:14px;text-align:center;font-family:'Press Start 2P',monospace;font-size:13px;
  color:#FFD166;text-shadow:0 0 10px #FFD166,3px 3px 0 #2A1A4A;opacity:0;transition:opacity .6s}}
.lab{{position:absolute;bottom:6px;width:30%;transform:translateX(-50%);text-align:center;opacity:0;transition:opacity .6s;
  font-family:'VT323',monospace;font-size:21px;line-height:1.05;color:#E4F5E6}}
.lab b{{display:block;font-family:'Press Start 2P',monospace;font-size:9px;font-weight:normal;margin-bottom:4px}}
</style>
<div id="wrap"><canvas id="c"></canvas><div id="banner"></div></div>
<script>
{SPRITES_JS}
const T = {data};
const S = 3, wrap = document.getElementById('wrap'), c = document.getElementById('c'), ctx = c.getContext('2d');
const rc = c.getBoundingClientRect(); const W = c.width = Math.floor(rc.width / S), H = c.height = Math.floor(rc.height / S);
ctx.imageSmoothingEnabled = false;
const stars = makeStars(90, W, H);
const GAP = Math.min(78, W / 3.3), BW = Math.min(58, GAP - 8);
const POS = [W / 2, W / 2 - GAP, W / 2 + GAP];          // 1st in the middle, 2nd left, 3rd right
const BH = [Math.round(H * 0.42), Math.round(H * 0.31), Math.round(H * 0.22)];
const COL = [['#FFD166', '#B8860B', 'GOLD'], ['#DDE3F0', '#8C93B8', 'SILVER'], ['#E8955A', '#8B4A1E', 'BRONZE']];
const DIG = {{1: ['.X.', 'XX.', '.X.', '.X.', 'XXX'], 2: ['XX.', '..X', '.X.', 'X..', 'XXX'], 3: ['XX.', '..X', '.X.', '..X', 'XX.']}};
const RISE = [0.8, 0.5, 0.2], DROP = [1.9, 1.6, 1.3];
const ease = t => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);
const bounce = t => {{ t = Math.min(1, Math.max(0, t)); if (t < 0.7) return Math.pow(t / 0.7, 2); const u = (t - 0.7) / 0.3; return 1 - Math.sin(u * Math.PI) * 0.12; }};
const t0 = performance.now();
let confetti = [], sparks = [], nextFire = 4.0, labels = [];
const banner = document.getElementById('banner');

T.forEach((p, i) => {{
  const d = document.createElement('div'); d.className = 'lab';
  d.style.left = (POS[i] / W * 100) + '%';
  d.innerHTML = '<b style="color:' + COL[i][0] + '">' + ['1ST', '2ND', '3RD'][i] + ' · FIT ' + p.fit.toFixed(1) + '</b>' + p.place;
  wrap.appendChild(d); labels.push(d);
}});
ZA.once('podium:' + T.map(p => p.place).join('|'), 'podium');

function medal(cx, cy, i) {{
  ctx.fillStyle = '#FF4D4D'; for (let k = 0; k < 6; k++) {{ ctx.fillRect(cx - 5 + k, cy - 12 + k, 2, 1); }}
  ctx.fillStyle = '#4FD1FF'; for (let k = 0; k < 6; k++) {{ ctx.fillRect(cx + 4 - k, cy - 12 + k, 2, 1); }}
  for (let y = -6; y <= 6; y++) for (let x = -6; x <= 6; x++) {{
    const d = Math.sqrt(x * x + y * y); if (d > 6.3) continue;
    ctx.fillStyle = d > 5 ? COL[i][1] : ((x + y) === -4 ? '#FFFFFF' : COL[i][0]); ctx.fillRect(cx + x, cy + y, 1, 1);
  }}
  DIG[i + 1].forEach((r, j) => {{ for (let k = 0; k < 3; k++) if (r[k] === 'X') {{ ctx.fillStyle = COL[i][1]; ctx.fillRect(cx - 1 + k, cy - 2 + j, 1, 1); }} }});
}}
function burst(x, y) {{
  const cols = ['#7CFF6B', '#FF6BD6', '#FFD166', '#8EF9FF', '#C9A8FF'], col = cols[Math.floor(Math.random() * cols.length)];
  for (let k = 0; k < 26; k++) {{ const a = k / 26 * Math.PI * 2, v = 0.5 + Math.random() * 0.6;
    sparks.push({{x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 1, col}}); }}
}}
function frame(now) {{
  const t = (now - t0) / 1000;
  ctx.fillStyle = '#05060F'; ctx.fillRect(0, 0, W, H);
  for (const s of stars) {{ s.x -= s.z * 0.1; if (s.x < 0) s.x = W; ctx.fillStyle = s.c; ctx.fillRect(Math.round(s.x), Math.round(s.y), 1, 1); }}
  // ground
  ctx.fillStyle = '#2C3A6B'; ctx.fillRect(0, H - 2, W, 2);
  // podium blocks
  const tops = [];
  for (let i = T.length - 1; i >= 0; i--) {{
    const h = Math.round(BH[i] * ease((t - RISE[i]) / 0.5)), x = Math.round(POS[i] - BW / 2), y = H - 2 - h;
    tops[i] = y;
    if (h <= 0) continue;
    ctx.fillStyle = '#0F1633'; ctx.fillRect(x, y, BW, h);
    ctx.fillStyle = COL[i][0]; ctx.fillRect(x, y, BW, 2);
    ctx.fillStyle = COL[i][1]; ctx.fillRect(x, y + 2, 1, h - 2); ctx.fillRect(x + BW - 1, y + 2, 1, h - 2);
    for (let k = 6; k < h - 2; k += 6) {{ ctx.fillStyle = '#1B2550'; ctx.fillRect(x + 3, y + k, BW - 6, 1); }}
    // medal falls onto the front of its block
    const m = bounce((t - DROP[i]) / 0.45);
    if (t > DROP[i]) medal(Math.round(POS[i]), Math.round(-14 + (y + 16 + 14) * m), i);
    if (t > DROP[i] + 0.4) labels[i].style.opacity = 1;
  }}
  // Zib's saucer flies in, beams Zib down onto the first-place block, then hovers
  if (T.length && t > 2.2) {{
    const zx = Math.round(POS[0] - BW / 2 + 4), zy = tops[0] - 16;
    const k = ease((t - 2.2) / 0.5), ux = -40 + (zx - 1 + 40) * k, uy = Math.max(6, zy - 46) + Math.round(Math.sin(now / 300) * 2);
    if (t > 2.6 && t < 3.4) {{
      ctx.fillStyle = 'rgba(124,255,107,' + (0.18 + 0.12 * Math.sin(now / 40)) + ')';
      for (let y = uy + 18; y < zy + 16; y++) {{ const w = 6 + (y - uy - 18) * 0.35; ctx.fillRect(Math.round(ux + 16 - w / 2), y, Math.round(w), 1); }}
    }}
    if (t > 3.0) {{
      ctx.globalAlpha = t < 3.4 ? (Math.floor(now / 60) % 2 ? 0.9 : 0.3) : 1;
      sprite(ctx, ZIB, zx, zy, 1);
      if (t > 3.4 && Math.floor(now / 250) % 2) {{ ctx.fillStyle = PAL.A; ctx.fillRect(zx + 14, zy + 7, 1, 4); ctx.fillRect(zx + 15, zy + 6, 1, 2); }}
      ctx.globalAlpha = 1;
    }}
    sprite(ctx, UFO, ux, uy, 1, Math.floor(now / 200) % 2 ? {{L: 'P'}} : null);
  }}
  // celebration
  if (t > 3.4) {{
    if (!banner.textContent) {{ banner.textContent = "ZIB'S NEW HOME: " + T[0].place.toUpperCase(); banner.style.opacity = 1; }}
    if (confetti.length < 70) confetti.push({{x: Math.random() * W, y: -2, vy: 0.2 + Math.random() * 0.35, vx: (Math.random() - 0.5) * 0.3,
      col: ['#7CFF6B', '#FF6BD6', '#FFD166', '#8EF9FF', '#C9A8FF'][Math.floor(Math.random() * 5)]}});
    if (t > nextFire) {{ burst(10 + Math.random() * (W - 20), 10 + Math.random() * H * 0.35); nextFire = t + 0.9 + Math.random() * 0.8; }}
  }}
  confetti = confetti.filter(p => p.y < H);
  for (const p of confetti) {{ p.x += p.vx + Math.sin(now / 300 + p.y) * 0.1; p.y += p.vy; ctx.fillStyle = p.col; ctx.fillRect(Math.round(p.x), Math.round(p.y), 1, Math.floor(now / 120 + p.x) % 2 + 1); }}
  sparks = sparks.filter(p => p.life > 0);
  for (const p of sparks) {{ p.x += p.vx; p.y += p.vy; p.vy += 0.01; p.life -= 0.018;
    ctx.globalAlpha = Math.max(0, p.life); ctx.fillStyle = p.col; ctx.fillRect(Math.round(p.x), Math.round(p.y), 1, 1); }}
  ctx.globalAlpha = 1;
  requestAnimationFrame(frame);
}}
requestAnimationFrame(frame);
</script>
"""
