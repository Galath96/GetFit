"""Adaugă muzica furnizată de utilizator fără reexportarea imaginii."""
from pathlib import Path
import argparse,subprocess

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--video',type=Path,required=True)
    p.add_argument('--music',type=Path,required=True)
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    assert a.video.is_file() and a.music.is_file()
    if a.video.resolve()==a.out.resolve():
        p.error('Fișierul de ieșire trebuie să difere de sursă.')
    # Atenuări line în cele două tranziții telefon–aplicație, fără schimbarea imaginii.
    envelope=("if(lt(t,4.2),0.85,if(lt(t,4.7),0.85-(t-4.2)*0.5,"
        "if(lt(t,11.5),0.6,if(lt(t,12.3),0.6+(t-11.5)*0.5,"
        "if(lt(t,95.5),1,if(lt(t,96),1-(t-95.5)*0.64,"
        "if(lt(t,99.8),0.68,if(lt(t,100.6),0.68+(t-99.8)*0.4,1))))))))")
    filters=(f"[1:a]atrim=duration=120,asetpts=PTS-STARTPTS,"
        f"loudnorm=I=-17:TP=-3:LRA=9,volume='{envelope}':eval=frame,"
        "afade=t=in:d=0.6,afade=t=out:st=118:d=2[m];"
        "[0:a][m]amix=inputs=2:duration=first:normalize=0,"
        "alimiter=limit=0.95:level=false:latency=true[a]")
    subprocess.run(['ffmpeg','-v','error','-i',str(a.video),'-stream_loop','-1',
        '-ss',str(a.start),'-i',str(a.music),'-filter_complex',filters,
        '-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-ac','2',
        '-t','120','-movflags','+faststart','-y',str(a.out)],check=True)
    print(a.out)

if __name__=='__main__':main()
