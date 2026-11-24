"""Trei probe: lansare în telefon, apoi apropiere și trecere în GetFit mobil.

Rulare din rădăcina proiectului:
python presentation/video-test/render_transition_options.py --sources sources.json \
  --tracking phone-tracking.json --startup GetFit-pornire-telefon-1.1.1.mp4 \
  --mobile mobile-home.mp4 --assets device/web --out output
"""
from pathlib import Path
import argparse,json,subprocess,wave
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from render_phone_preview import frames,fitness_layers,over,warp_layer,text_layer,smooth,W,H,FPS,BG,CENTER_QUAD,MOBILE_QUAD

cv2.setNumThreads(2)
LENGTH=7.0
CLICK=.9
ZOOM=2.2
REVEAL=2.8
SLIDE=3.4
HOME=4.0
NAMES=['01 · APROPIERE CONTINUĂ','02 · ZOOM + IMPULS','03 · ZOOM + TĂIETURĂ']

def affine(frame,quad,scale):
    # Camera urmărește centrul siglei, nu marginea ecranului.
    center=quad.mean(axis=0)+np.array([0,65],np.float32)
    z=float(np.clip((scale-1)/1.3,0,1));target=(1-z)*center+z*np.array([W/2,H/2])
    matrix=np.float32([[scale,0,target[0]-scale*center[0]],[0,scale,target[1]-scale*center[1]]])
    return cv2.warpAffine(frame,matrix,(W,H),borderMode=cv2.BORDER_REFLECT101),cv2.transform(quad.reshape(1,4,2),matrix)[0]

def audio_file(dest,style):
    sr=48000;t=np.arange(round(LENGTH*sr))/sr;rng=np.random.default_rng(700+style);a=np.zeros_like(t)
    ix=(t>=CLICK)&(t<CLICK+.12);tt=t[ix]-CLICK;a[ix]+=.11*np.sin(2*np.pi*920*tt)*np.exp(-tt*38)
    ix=(t>=ZOOM)&(t<REVEAL+.1);tt=(t[ix]-ZOOM)/(REVEAL+.1-ZOOM)
    noise=rng.normal(0,.05 if style==2 else .035,len(tt));noise=np.convolve(noise,np.ones(5)/5,'same');a[ix]+=noise*np.sin(np.pi*tt)**2
    ix=(t>=REVEAL)&(t<REVEAL+.3);tt=t[ix]-REVEAL;a[ix]+=.12*np.sin(2*np.pi*62*tt)*np.exp(-tt*22)
    with wave.open(str(dest),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes(np.int16(np.stack([a,a],1)*32767).tobytes())

def main():
    p=argparse.ArgumentParser()
    for field in ['sources','tracking','startup','mobile','assets','out']:p.add_argument('--'+field,required=True,type=Path)
    p.add_argument('--style',type=int,choices=[1,2,3])
    args=p.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    source=next(x for x in json.loads(args.sources.read_text()) if x['name']=='215711');source=Path(source['path'])
    if not source.is_absolute():source=args.sources.parent/source
    track=json.loads(args.tracking.read_text());quads=np.array(track['quads'],np.float32)
    native=list(frames(args.startup,0,1.5,390,760))
    phone=list(frames(source,18.8,32/FPS))
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(args.mobile)]));dur=float(probe['format']['duration'])
    mobile=list(frames(args.mobile,dur-5.3,3.1,390,844))
    icon=cv2.imread(str(args.assets/'icon-512.png'),cv2.IMREAD_UNCHANGED)
    if icon.shape[2]==3:icon=cv2.cvtColor(icon,cv2.COLOR_BGR2BGRA)
    layers=fitness_layers(source,quads[round((16.3-track['source_start'])*FPS)],icon)
    small=cv2.resize(phone[-1],(192,108));small=cv2.cvtColor(cv2.cvtColor(small,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
    background=cv2.addWeighted(cv2.resize(cv2.GaussianBlur(small,(0,0),9),(W,H)),.13,np.full((H,W,3),BG,np.uint8),.87,0)
    titles=[text_layer([(name,70,58,27,(168,220,231,255))]) for name in NAMES]
    caption=text_layer([('Rutina ta.',240,480,66,(255,255,255,255)),('Oriunde.',240,565,66,(168,220,231,255))])
    white=np.full((H,W,3),(231,220,168),np.uint8)
    screenshots={48:'lansare-in-telefon',65:'inainte-de-zoom',76:'zoom',91:'centru',112:'spre-dreapta',150:'interfata-mobila'}
    for style in ([args.style] if args.style else [1,2,3]):
        picture=out/f'varianta-{style}-picture.mp4'
        encoder=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(picture)],stdin=subprocess.PIPE)
        for i in range(round(LENGTH*FPS)):
            t=i/FPS;index=min(i,len(phone)-1);frame=phone[index].copy();source_t=18.8+index/FPS
            q=quads[min(round((source_t-track['source_start'])*FPS),len(quads)-1)]
            state=2 if CLICK-.1<=t<CLICK else 1 if source_t>=19.3 else 0
            frame=over(frame,warp_layer(layers[state],q))
            screen=native[min(int(max(0,t-CLICK+.3)*FPS),len(native)-1)].copy()
            if t>=CLICK:
                # În toate variantele aplicația pornește întâi în telefon, cu aceeași cameră.
                age=t-CLICK;f=smooth(age/.18)
                rect=np.float32([[120,329],[184,329],[184,393],[120,393]])
                full=np.float32([[0,0],[389,0],[389,759],[0,759]])
                sq=q.mean(axis=0)+(q-q.mean(axis=0))*1.009
                matrix=cv2.getPerspectiveTransform(full,sq.astype(np.float32))
                appquad=cv2.perspectiveTransform((rect*(1-f)+full*f).reshape(1,4,2),matrix)[0]
                frame=over(frame,warp_layer(cv2.cvtColor(screen,cv2.COLOR_BGR2BGRA),appquad),smooth(age/.06))
            if ZOOM<=t<REVEAL:
                pz=float(np.clip((t-ZOOM)/(REVEAL-ZOOM),0,1))
                if style==1:
                    scale=1+1.8*(1-(1-pz)**3)
                    blank=np.full((760,390,4),(*BG,255),np.uint8)
                    cleared=over(frame,warp_layer(blank,q.mean(axis=0)+(q-q.mean(axis=0))*1.009))
                    zoomed,projected=affine(cleared,q,scale)
                    settle=smooth((pz-.48)/.52)
                    # La finalul apropierii corectăm perspectiva și încadrăm aplicația în centru.
                    blurred=cv2.resize(cv2.GaussianBlur(cv2.resize(zoomed,(480,270)),(0,0),4),(W,H))
                    bg=cv2.addWeighted(zoomed,1-settle,cv2.addWeighted(blurred,.25,background,.75,0),settle,0)
                    target=projected+(CENTER_QUAD-projected)*settle
                    frame=over(bg,warp_layer(cv2.cvtColor(screen,cv2.COLOR_BGR2BGRA),target))
                elif style==2:
                    scale=1+4.5*pz**2.5;frame,_=affine(frame,q,scale)
                    streak=cv2.resize(cv2.GaussianBlur(cv2.resize(frame,(480,270)),(0,0),.4+4*pz),(W,H))
                    frame=cv2.addWeighted(frame,1-.4*pz,streak,.4*pz,0)
                    flash=.55*np.exp(-((t-REVEAL)/.045)**2)
                    frame=cv2.addWeighted(frame,1-flash,white,flash,0)
                else:
                    scale=1+2.7*pz**1.8;frame,_=affine(frame,q,scale)
            elif t>=REVEAL:
                slide=smooth((t-SLIDE)/(HOME-SLIDE));target=CENTER_QUAD+(MOBILE_QUAD-CENTER_QUAD)*slide
                screen=native[-1].copy()
                # Discret indicator de pornire, numai în proba de montaj.
                if t<HOME:
                    for j in range(3):
                        v=int(100+120*(.5+.5*np.sin(t*8-j*1.3)))
                        cv2.circle(screen,(179+j*16,595),3,(v,int(v*.95),int(v*.75)),-1,cv2.LINE_AA)
                else:
                    real=mobile[min(round((t-HOME)*FPS),len(mobile)-1)]
                    real=cv2.resize(real,(390,760),interpolation=cv2.INTER_AREA)
                    a=smooth((t-HOME)/.12);screen=cv2.addWeighted(screen,1-a,real,a,0)
                frame=over(background.copy(),warp_layer(cv2.cvtColor(screen,cv2.COLOR_BGR2BGRA),target))
                frame=over(frame,caption,smooth((slide-.3)/.7))
                if style==2:
                    flash=.55*np.exp(-((t-REVEAL)/.045)**2);frame=cv2.addWeighted(frame,1-flash,white,flash,0)
                if style==3 and t<REVEAL+.2:
                    # Tăietură rapidă la vârful zoom-ului, cu stabilizare de scară.
                    factor=1+.22*(1-smooth((t-REVEAL)/.2))
                    target=CENTER_QUAD.mean(axis=0)+(CENTER_QUAD-CENTER_QUAD.mean(axis=0))*factor
                    frame=over(background.copy(),warp_layer(cv2.cvtColor(screen,cv2.COLOR_BGR2BGRA),target))
            # Identificatorul variantei nu face parte din interfața aplicației.
            frame=over(frame,titles[style-1])
            if i in screenshots:cv2.imwrite(str(out/f'{style}-{screenshots[i]}.jpg'),frame)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close();assert encoder.wait()==0
        sound=out/f'varianta-{style}-sfx.wav';audio_file(sound,style)
        dest=out/f'GetFit-tranzitie-{style}.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',str(picture),'-i',str(sound),'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest','-y',str(dest)],check=True)
        print(f'Varianta {style} gata: {dest}',flush=True)
    if all((out/f'GetFit-tranzitie-{i}.mp4').is_file() for i in [1,2,3]):
        listing=out/'concat.txt';listing.write_text(''.join(f"file 'GetFit-tranzitie-{i}.mp4'\n" for i in [1,2,3]))
        subprocess.run(['ffmpeg','-v','error','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart','-y',str(out/'GetFit-comparatie-tranzitii.mp4')],check=True)
        print('Comparație gata',flush=True)

if __name__=='__main__':main()
