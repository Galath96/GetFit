"""Adaugă muzica furnizată de utilizator fără reexportarea imaginii."""
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--video',type=Path,required=True);p.add_argument('--music',type=Path,required=True);p.add_argument('--start',type=float,default=0);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
assert a.video.is_file() and a.music.is_file()
subprocess.run(['ffmpeg','-v','error','-i',str(a.video),'-stream_loop','-1','-ss',str(a.start),'-i',str(a.music),'-filter_complex','[1:a]loudnorm=I=-18:TP=-3:LRA=9,atrim=duration=120,afade=t=in:d=0.25,afade=t=out:st=119:d=1[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]','-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','256k','-t','120','-movflags','+faststart','-y',str(a.out)],check=True)
print(a.out)
