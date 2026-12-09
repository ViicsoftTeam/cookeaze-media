#!/usr/bin/env python3
"""Healthy Swap landscape 16:9 version (person, 2026-12-04: every video also gets a landscape version for the CookEaze YouTube channel).
Run in the episode work folder after final.mp4 exists (needs recipe.json, spec.js with the QR, photo.jpg, fonts/).
Makes panel.html -> panel.png (1920x1080 side panels), then puts the vertical video in the middle: finalh.mp4.
Same audio as final.mp4, so no extra ElevenLabs credits.
"""
import json, re, subprocess, html, os
R = json.load(open('recipe.json'))
spec = open('spec.js').read()
qr = json.loads(spec[len('window.SPEC='):-1]).get('qr', '')
e = html.escape
rows = ''.join(f'<div class="row"><span class="u">{e(u)}</span><span class="ar">&rarr;</span><span class="s">{e(s)}</span></div>'
               for u, s in zip(R['swap']['usual'], R['swap']['swap']))
why = ''.join(f'<div class="why"><b>&#10003;</b><div><h4>{e(w["h"])}</h4><p>{e(w["s"])}</p></div></div>' for w in R['why'])
qrblock = f'<div class="qr">{qr}</div><div class="qt">Scan for the full recipe</div>' if qr else '<div class="qt">Full recipe in the CookEaze app</div>'
page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Fredoka;font-weight:700;src:url(fonts/Fredoka-700.ttf)}}
@font-face{{font-family:Poppins;font-weight:500;src:url(fonts/Poppins-500.ttf)}}
@font-face{{font-family:Poppins;font-weight:600;src:url(fonts/Poppins-600.ttf)}}
@font-face{{font-family:Poppins;font-weight:700;src:url(fonts/Poppins-700.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1920px;height:1080px;overflow:hidden;font-family:Poppins;color:#fff;
 background:radial-gradient(circle at 30% 20%,#14724c 0,#0b4a31 45%,#073322 100%)}}
.hole{{position:absolute;left:646px;top:0;width:628px;height:1080px;background:#000;box-shadow:0 0 0 4px rgba(255,255,255,.18),0 0 60px rgba(0,0,0,.45)}}
.L{{position:absolute;left:64px;top:60px;width:532px}} .Rt{{position:absolute;left:1328px;top:60px;width:528px}}
.badge{{display:inline-block;background:#FFE45C;color:#073322;font-weight:700;font-size:20px;letter-spacing:2px;padding:8px 14px;border-radius:6px}}
h1{{font-family:Fredoka;font-weight:700;font-size:62px;line-height:1.05;margin:22px 0 22px}}
.photo{{width:532px;height:300px;border-radius:8px;overflow:hidden;border:4px solid #fff;position:relative}}
.photo img{{width:100%;height:100%;object-fit:cover}}
.photo span{{position:absolute;left:12px;top:12px;background:#073322;color:#fff;font-weight:700;font-size:16px;letter-spacing:1.5px;padding:6px 10px;border-radius:5px}}
.sw{{margin-top:26px;background:rgba(255,255,255,.08);border-radius:8px;padding:16px 18px}}
.sw h3{{font-size:18px;letter-spacing:2px;color:#9fe3c4;margin-bottom:8px}}
.row{{display:flex;align-items:center;gap:10px;font-size:22px;font-weight:600;padding:6px 0}}
.u{{color:#ffb3a7;text-decoration:line-through;flex:1}} .ar{{color:#FFE45C}} .s{{flex:1.15;color:#fff}}
.card{{background:#fff;color:#073322;border-radius:8px;padding:26px;text-align:center}}
.qr{{width:300px;height:300px;margin:0 auto}} .qr svg{{width:100%;height:100%}}
.qt{{font-family:Fredoka;font-weight:700;font-size:34px;margin-top:16px}}
.dl{{font-size:20px;font-weight:600;color:#0BA16C;margin-top:4px}}
.why{{display:flex;gap:14px;align-items:flex-start;margin-top:18px}}
.why b{{background:#0BA16C;border-radius:6px;width:36px;height:36px;display:flex;align-items:center;justify-content:center;font-size:22px;flex:none}}
.why h4{{font-size:24px;font-weight:700}} .why p{{font-size:18px;color:#cfeee0;font-weight:500}}
.brand{{position:absolute;left:1328px;bottom:44px;font-family:Fredoka;font-weight:700;font-size:30px;color:#fff;opacity:.9}}
</style></head><body>
<div class="L"><span class="badge">HEALTHY SWAP &middot; EP {R['ep']}</span><h1>{e(R['dish'])}</h1>
<div class="photo"><img src="{R.get('photo','photo.jpg')}"><span>THE REAL DISH</span></div>
<div class="sw"><h3>TODAY'S SWAPS</h3>{rows}</div></div>
<div class="hole"></div>
<div class="Rt"><div class="card">{qrblock}<div class="dl">Download CookEaze today</div></div>{why}</div>
<div class="brand">Get the CookEaze app</div>
</body></html>'''
open('panel.html', 'w').write(page)
js = ("const {chromium}=require('playwright');const path=require('path');(async()=>{const b=await chromium.launch();"
      "const p=await b.newPage({viewport:{width:1920,height:1080}});await p.goto('file://'+path.resolve('panel.html'));"
      "await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);await p.screenshot({path:'panel.png'});await b.close()})();")
open('panel_shot.js', 'w').write(js)
subprocess.run(['node', 'panel_shot.js'], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-i', 'panel.png', '-i', 'final.mp4', '-filter_complex',
                '[1:v]scale=608:1080[v];[0:v][v]overlay=656:0:shortest=1,format=yuv420p[o]', '-map', '[o]', '-map', '1:a',
                '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-r', '30', '-c:a', 'copy', '-movflags', '+faststart', 'finalh.mp4'], check=True)
print('finalh.mp4', os.path.getsize('finalh.mp4'))
