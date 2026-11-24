"""Elimină pasajul cu autofocus la finalul rețetei din captura deja înregistrată.

Suprapune două intervale video ale viewport-ului întreg, fără imagini UI statice.
Pentru capturile viitoare, capture_motion.py resetează dialogul înainte de pauză.
"""
from pathlib import Path
import subprocess

folder=Path('/workspace/artifacts/GetFit-film-fluid/interface')
original=folder/'nutrition-unpolished.mp4'
target=folder/'nutrition.mp4'
if not original.exists():target.rename(original)
filters=(
    '[0:v]split=2[a][b];'
    '[a]trim=start=0:end=8.55,setpts=(PTS-STARTPTS)*8.9/8.55,fps=60[p];'
    '[b]trim=start=10.8:end=17.2,setpts=(PTS-STARTPTS)*8.8/6.4,fps=60[q];'
    '[p][q]xfade=transition=fade:duration=0.5:offset=8.4,'
    'fps=60,tpad=stop_mode=clone:stop_duration=0.2[v]'
)
subprocess.run(['ffmpeg','-v','error','-threads','2','-i',str(original),
    '-filter_complex',filters,'-map','[v]','-an','-t','17.2','-c:v','libx264',
    '-threads','3','-preset','fast','-crf','18','-pix_fmt','yuv420p',
    '-movflags','+faststart','-y',str(target)],check=True)
print('Rețeta se deschide la fotografie, cu tranziție video de 0,5 s.',flush=True)
