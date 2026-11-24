"""Capturează animația reală GetFit la 60 fps, din SVG și CSS, la rezoluție dublă."""
from pathlib import Path
import argparse
import shutil
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser();parser.add_argument('--web',type=Path,default=Path(__file__).resolve().parents[2]/'device/web');parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
root=args.web;index=(root/'index.html').read_text();at=index.index('id="startup-screen"');start=index.rfind('<div',0,at);end=index.index('<div id="app-shell"',at);html=index[start:end]
css=(root/'brand.css').read_text()
out=args.out;out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 page=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
 page.set_content('<html data-theme="dark"><style>:root{--bg:#101422;--ink:#fff}body{margin:0}'+css+'</style><body>'+html+'</body></html>')
 page.evaluate('document.getAnimations().forEach(a=>a.pause())')
 for i in range(79):
  page.evaluate('(ms)=>document.getAnimations().forEach(a=>a.currentTime=ms)',i*1000/60)
  page.screenshot(path=str(out/f'{i:03}.png'))
 b.close()
print('Captured 79 real startup frames at 780×1688')
