"""Probă continuă la 60 fps: animație în telefon, cameră coerentă, aplicație mobilă.
Folosește aceeași omografie pentru lumea filmată și suprafața aplicației.
"""
from pathlib import Path
import argparse,json,subprocess,wave
import cv2
import numpy as np
from render_phone_preview import fitness_layers,over,warp_layer,text_layer,BG,W,H

FPS=60
DURATION=7.5
CLICK=.9
ZOOM=2.1
PEAK=2.85
CENTER=3.45
SLIDE=3.7
HOME=4.5
cv2.setNumThreads(3)

def ease(x):
    x=float(np.clip(x,0,1));return x*x*x*(x*(x*6-15)+10)

def read_video(path,start,duration):
    proc=subprocess.Popen(['ffmpeg','-v','error','-ss',str(start),'-i',str(path),'-t',str(duration),'-vf',f'fps={FPS},scale={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','pipe:1'],stdout=subprocess.PIPE)
    result=[]
    while True:
        buf=proc.stdout.read(W*H*3)
        if len(buf)!=W*H*3:break
        result.append(np.frombuffer(buf,np.uint8).reshape(H,W,3).copy())
    proc.stdout.close();assert proc.wait()==0
    return result

def rectangle(center,height):
    width=height*390/844
    return np.float32([[-width/2,-height/2],[width/2,-height/2],[width/2,height/2],[-width/2,height/2]])+np.float32(center)

def camera_quad(t,q):
    if t<ZOOM:return q
    origin=q.mean(axis=0)
    base_height=(np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))/2
    if t<PEAK:
        p=ease((t-ZOOM)/(PEAK-ZOOM))
        height=np.exp((1-p)*np.log(base_height)+p*np.log(1750))
        center=origin*(1-p)+np.array([W/2,H/2])*p
        shape=(q-origin)/base_height*(1-p)+(rectangle([0,0],1))*p
        return np.float32(center+shape*height)
    if t<CENTER:
        p=ease((t-PEAK)/(CENTER-PEAK));height=np.exp((1-p)*np.log(1750)+p*np.log(1180))
        return rectangle([W/2,H/2],height)
    if t<SLIDE:return rectangle([W/2,H/2],1180)
    p=ease((t-SLIDE)/(HOME-SLIDE))
    return rectangle([960+430*p,540],1180-140*p)

def sfx(path):
    sr=48000;t=np.arange(round(DURATION*sr))/sr;a=np.zeros_like(t);rng=np.random.default_rng(25)
    ix=(t>=CLICK)&(t<CLICK+.12);tt=t[ix]-CLICK;a[ix]=.08*np.sin(2*np.pi*850*tt)*np.exp(-tt*35)
    ix=(t>=ZOOM)&(t<CENTER);tt=(t[ix]-ZOOM)/(CENTER-ZOOM)
    noise=rng.normal(0,.015,len(tt));noise=np.convolve(noise,np.ones(14)/14,'same');a[ix]+=noise*np.sin(np.pi*tt)**2
    with wave.open(str(path),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes(np.int16(np.stack([a,a],1)*32767).tobytes())

def main():
    global DURATION,CLICK,ZOOM,PEAK,CENTER,SLIDE,HOME
    parser=argparse.ArgumentParser()
    for name in ['sources','tracking','startup-dir','home','assets','out']:parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--source-name',default='215711')
    parser.add_argument('--source-start',type=float,default=18.8)
    parser.add_argument('--source-duration',type=float,default=64/60)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args();out=args.out;out.mkdir(exist_ok=True,parents=True)
    if args.resume:DURATION,CLICK,ZOOM,PEAK,CENTER,SLIDE,HOME=4.2,.35,1.05,1.55,2.0,2.15,2.8
    source=Path(next(x['path'] for x in json.loads(args.sources.read_text()) if x['name']==args.source_name))
    if not source.is_absolute():source=args.sources.parent/source
    phone=read_video(source,args.source_start,args.source_duration)
    track=json.loads(args.tracking.read_text());qs=np.array(track['quads'],np.float32)
    def physical_quad(source_time):
        u=np.clip((source_time-track['source_start'])*track['fps'],0,len(qs)-1);i=int(u);return qs[i]*(1-(u-i))+qs[min(i+1,len(qs)-1)]*(u-i)
    icon=cv2.imread(str(args.assets/'icon-512.png'),cv2.IMREAD_UNCHANGED)
    if icon.shape[2]==3:icon=cv2.cvtColor(icon,cv2.COLOR_BGR2BGRA)
    layers=fitness_layers(source,physical_quad(16.3),icon)
    startup=[cv2.imread(str(p)) for p in sorted(args.startup_dir.glob('*.png'))]
    assert len(startup)>=70
    home=cv2.resize(cv2.imread(str(args.home)),(780,1688),interpolation=cv2.INTER_AREA)
    background=np.full((H,W,3),BG,np.uint8)
    # Aspect și culori păstrate din identitatea aprobată; această copie este text de film.
    copy=text_layer([('Rutina ta.',240,480,66,(255,255,255,255)),('Oriunde.',240,565,66,(168,220,231,255))])
    def render(t,base,q):
        target=camera_quad(t,q)
        transform=cv2.getPerspectiveTransform(q.astype(np.float32),target.astype(np.float32))
        if t<ZOOM:world=base.copy()
        else:world=cv2.warpPerspective(base,transform,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT101)
        # Lumea se estompează gradual; imaginea aplicației păstrează exact aceeași proiecție.
        fade=ease((t-2.6)/.65)
        if fade:world=cv2.addWeighted(world,1-fade,background,fade,0)
        if t>=CLICK:
            age=t-CLICK;screen=home if args.resume else startup[min(round(age*FPS),len(startup)-1)]
            if t>=HOME:
                f=ease((t-HOME)/.24);screen=cv2.addWeighted(screen,1-f,home,f,0)
            grow=ease(age/.18)
            rect=np.float32([[120,329],[184,329],[184,393],[120,393]])
            full=np.float32([[0,0],[389,0],[389,759],[0,759]])
            sq=q.mean(axis=0)+(q-q.mean(axis=0))*1.007
            placement=cv2.getPerspectiveTransform(full,sq.astype(np.float32))
            inside=cv2.perspectiveTransform((rect*(1-grow)+full*grow).reshape(1,4,2),placement)[0]
            projected=cv2.perspectiveTransform(inside.reshape(1,4,2),transform)[0]
            world=over(world,warp_layer(cv2.cvtColor(screen,cv2.COLOR_BGR2BGRA),projected),ease(age/.05))
        world=over(world,copy,ease((t-SLIDE-.15)/.55))
        return world
    encoder=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(out/'picture.mp4')],stdin=subprocess.PIPE)
    shots={96:'01-pornire-in-telefon',128:'02-inceput-zoom',167:'03-camera-apropiata',210:'04-centru',246:'05-spre-dreapta',330:'06-mobil'}
    trajectory=[]
    for i in range(round(DURATION*FPS)):
        t=i/FPS;idx=min(i,len(phone)-1);source_time=args.source_start+idx/FPS;q=physical_quad(source_time);base=phone[idx]
        if t<CLICK+.18:
            state=2 if CLICK-.1<=t<CLICK else 1 if source_time>=19.3 else 0
            base=over(base,warp_layer(layers[state],q))
        # Eșantionare temporală a aceluiași traseu, fără cadre intermediare inventate.
        if ZOOM<t<CENTER:
            samples=[render(t+delta,base,q).astype(np.float32) for delta in np.linspace(-1/480,1/480,5)]
            frame=np.uint8(np.mean(samples,axis=0))
        else:frame=render(t,base,q)
        if i in shots:cv2.imwrite(str(out/f'{shots[i]}.jpg'),frame)
        if i%6==0:trajectory.append({'time':round(t,3),'quad':camera_quad(t,q).tolist()})
        encoder.stdin.write(frame.tobytes())
        if i%60==0:print(f'Render continuu {t:.0f}/{DURATION}s',flush=True)
    encoder.stdin.close();assert encoder.wait()==0
    sound=out/'sfx.wav';sfx(sound)
    subprocess.run(['ffmpeg','-v','error','-i',str(out/'picture.mp4'),'-i',str(sound),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','-y',str(out/'GetFit-tranzitie-continua-60fps.mp4')],check=True)
    (out/'camera-path.json').write_text(json.dumps({'fps':FPS,'duration':DURATION,'motion_blur_samples':5,'motion_blur_phase':'camera movement only; sharp lateral UI motion','source_start':args.source_start,'phases':{'launch_in_phone':CLICK,'camera_start':ZOOM,'closest':PEAK,'centered':CENTER,'slide_right':SLIDE,'mobile_home':HOME},'samples':trajectory},indent=2))
    print('Export continuu gata',flush=True)

if __name__=='__main__':main()
