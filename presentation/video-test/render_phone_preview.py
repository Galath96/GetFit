"""Probă de montaj GetFit: telefon urmărit în perspectivă și tranziție în aplicație.

Rulare: python render_phone_preview.py --sources sources.json --assets DIR --out DIR
Necesită ffmpeg, numpy, Pillow și opencv-python-headless.
Sursele sunt înregistrările utilizatorului. Nu modifică aplicația sau profilurile reale.
"""
from pathlib import Path
import argparse,json,subprocess,wave
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

W,H,FPS=1920,1080,30
DURATION=16.8
BG=(34,20,16)  # BGR: #101422
CENTER_QUAD=np.float32([[720,20],[1200,20],[1200,1060],[720,1060]])
MOBILE_QUAD=np.float32([[1150,20],[1630,20],[1630,1060],[1150,1060]])
ZOOM_START,APP_OPEN,SLIDE_START,MAIN_START,MAIN_END=7.65,8.2,8.85,9.55,14.8

def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)

def frames(path,start,duration,width=W,height=H):
    proc=subprocess.Popen(['ffmpeg','-v','error','-ss',str(start),'-i',str(path),'-t',str(duration),'-vf',f'fps={FPS},scale={width}:{height}','-f','rawvideo','-pix_fmt','bgr24','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        while True:
            buf=proc.stdout.read(width*height*3)
            if len(buf)!=width*height*3:break
            yield np.frombuffer(buf,np.uint8).reshape(height,width,3).copy()
    finally:
        cancelled=proc.poll() is None
        if cancelled:proc.terminate()
        proc.stdout.close();rc=proc.wait();error=proc.stderr.read().decode(errors='replace');proc.stderr.close()
        if not cancelled and rc:raise RuntimeError(error)

def text_layer(lines):
    im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
    for text,x,y,size,color in lines:
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
        d.text((x,y),text,font=font,fill=color)
    rgba=np.array(im);return cv2.cvtColor(rgba,cv2.COLOR_RGBA2BGRA)

def over(frame,layer,opacity=1):
    a=layer[:,:,3:4].astype(np.float32)*(float(opacity)/255)
    return np.uint8(np.clip(frame*(1-a)+layer[:,:,:3]*a,0,255))

def warp_layer(layer,quad):
    hh,ww=layer.shape[:2]
    matrix=cv2.getPerspectiveTransform(np.float32([[0,0],[ww-1,0],[ww-1,hh-1],[0,hh-1]]),quad.astype(np.float32))
    return cv2.warpPerspective(layer,matrix,(W,H),flags=cv2.INTER_LINEAR)

def track_phone(source,out):
    start,end=15.3,19.9
    gray=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in frames(source,start,end-start,960,540)]
    ref=30  # 16.3 s
    quad=np.float32([[797,190],[1149,206],[1048,886],[691,839]])/2
    mask=np.zeros(gray[ref].shape,np.uint8);cv2.fillConvexPoly(mask,quad.astype(np.int32),255)
    points=cv2.goodFeaturesToTrack(gray[ref],maxCorners=180,qualityLevel=.01,minDistance=6,mask=mask)
    qs=[None]*len(gray);qs[ref]=quad
    stats=[]
    for direction in [-1,1]:
        prev=ref;pts=points.copy();q=quad.copy()
        for i in range(ref+direction,len(gray) if direction>0 else -1,direction):
            nxt,ok,_=cv2.calcOpticalFlowPyrLK(gray[prev],gray[i],pts,None,winSize=(31,31),maxLevel=3)
            back,bok,_=cv2.calcOpticalFlowPyrLK(gray[i],gray[prev],nxt,None,winSize=(31,31),maxLevel=3)
            good=(ok.ravel()>0)&(bok.ravel()>0)&(np.linalg.norm(back-pts,axis=2).ravel()<1.1)
            if good.sum()<12:raise RuntimeError(f'Urmărire insuficientă la {start+i/FPS:.2f}s')
            m,inliers=cv2.findHomography(pts[good],nxt[good],cv2.RANSAC,1.6)
            if m is None:raise RuntimeError('Omografie indisponibilă')
            q=cv2.perspectiveTransform(q.reshape(1,4,2),m)[0];qs[i]=q.copy()
            pts=nxt[good].reshape(-1,1,2);prev=i
            stats.append({'t':round(start+i/FPS,3),'points':int(good.sum())})
    data={'source_start':start,'fps':FPS,'reference_time':16.3,'quads':[q.tolist() for q in np.array(qs)*2],'quality':stats}
    (out/'phone-tracking.json').write_text(json.dumps(data,indent=2))
    return np.array(qs)*2

def fitness_layers(source,quad,icon):
    """Înlocuiește pictograma Fitness existentă și eticheta selectată."""
    ref=next(frames(source,16.3,1/FPS))
    flat=cv2.warpPerspective(ref,cv2.getPerspectiveTransform(
        quad.astype(np.float32),np.float32([[0,0],[389,0],[389,759],[0,759]])),(390,760))
    mask=np.zeros((760,390),np.uint8)
    cv2.circle(mask,(152,361),43,255,-1)
    clean=cv2.inpaint(flat,mask,5,cv2.INPAINT_TELEA)
    def patch(canvas,image,box):
        x0,y0,x1,y1=box
        yy,xx=np.mgrid[y0:y1,x0:x1]
        a=np.clip(np.minimum.reduce([xx-x0,x1-1-xx,yy-y0,y1-1-yy])/4,0,1)*255
        tile=np.dstack([image[y0:y1,x0:x1],a.astype(np.uint8)])
        canvas.alpha_composite(Image.fromarray(cv2.cvtColor(tile,cv2.COLOR_BGRA2RGBA)),(x0,y0))
    layers=[]
    for state in ['normal','selectat','apasat']:
        canvas=Image.new('RGBA',(390,760));patch(canvas,clean,(105,315,200,411))
        draw=ImageDraw.Draw(canvas)
        if state!='normal':
            draw.rounded_rectangle((113,322,191,401),radius=24,outline=(168,220,231,255),width=2)
            # Noul cartuș acoperă eticheta existentă, fără un petic de fundal static.
            draw.rounded_rectangle((137,636,255,694),radius=25,fill=(16,20,34,255))
            font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
            draw.text((160,652),'GetFit',font=font,fill=(255,255,255,255))
        size=56 if state=='apasat' else 64
        tile=cv2.resize(icon,(size,size),interpolation=cv2.INTER_AREA)
        canvas.alpha_composite(Image.fromarray(cv2.cvtColor(tile,cv2.COLOR_BGRA2RGBA)),(152-size//2,361-size//2))
        layers.append(cv2.cvtColor(np.array(canvas),cv2.COLOR_RGBA2BGRA))
    return layers

def make_audio(out):
    sr=48000;t=np.arange(int(DURATION*sr))/sr;rng=np.random.default_rng(606)
    left=np.zeros_like(t);right=np.zeros_like(t)
    # Numai efecte. Piesa aleasă de utilizator va fi adăugată din fișierul furnizat.
    for start in [7.65]:
        ix=(t>=start)&(t<start+.18);tt=t[ix]-start;s=.035*np.sin(2*np.pi*(880*tt-1000*tt*tt))*np.exp(-tt*30);left[ix]+=s;right[ix]+=s
    ix=(t>=ZOOM_START)&(t<APP_OPEN);tt=(t[ix]-ZOOM_START)/(APP_OPEN-ZOOM_START)
    noise=rng.normal(0,.03,len(tt));noise=np.convolve(noise,np.ones(6)/6,mode='same')
    swoosh=noise*np.sin(np.pi*tt)**2;left[ix]+=swoosh;right[ix]+=swoosh
    ix=(t>=APP_OPEN)&(t<APP_OPEN+.35);tt=t[ix]-APP_OPEN
    impact=.045*np.sin(2*np.pi*(58*tt+2*(1-np.exp(-tt*20))))*np.exp(-tt*18)
    left[ix]+=impact;right[ix]+=impact
    ix=(t>=SLIDE_START)&(t<MAIN_START);tt=(t[ix]-SLIDE_START)/(MAIN_START-SLIDE_START)
    slide=rng.normal(0,.006,len(tt))*np.sin(np.pi*tt)**2
    left[ix]+=slide*.5;right[ix]+=slide
    fade=smooth(t/.8)*smooth((DURATION-t)/1.1)
    audio=np.stack([left*fade,right*fade],axis=1)*3
    with wave.open(str(out/'sunete-tranzitie.wav'),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.int16(np.clip(audio,-.9,.9)*32767).tobytes())

def main():
    p=argparse.ArgumentParser();p.add_argument('--sources',required=True,type=Path);p.add_argument('--assets',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--music',type=Path);p.add_argument('--music-start',type=float,default=0);args=p.parse_args()
    out=args.out;out.mkdir(exist_ok=True,parents=True)
    sources=json.loads(args.sources.read_text())
    by={x['name']:str(Path(x['path']) if Path(x['path']).is_absolute() else args.sources.parent/x['path']) for x in sources}
    quads=track_phone(by['215711'],out)
    assets=args.assets
    icon=cv2.imread(str(assets/'icon-512.png'),cv2.IMREAD_UNCHANGED)
    if icon.shape[2]==3:icon=cv2.cvtColor(icon,cv2.COLOR_BGR2BGRA)
    icon_layers=fitness_layers(by['215711'],quads[30],icon)
    native=list(frames(out.parent/'GetFit-pornire-telefon-1.1.1.mp4',0,1.5,390,760))
    # Siglă vectorială rasterizată la dimensiunea cadrului, pentru o tranziție curată.
    word=cv2.imread(str(out/'wordmark.png'),cv2.IMREAD_UNCHANGED)
    brand=np.full((H,W,3),BG,np.uint8)
    for im,x,y,ww,hh in [(icon,880,335,160,160),(word,690,550,540,136)]:
        im=cv2.resize(im,(ww,hh),interpolation=cv2.INTER_AREA);canvas=np.zeros((H,W,4),np.uint8);canvas[y:y+hh,x:x+ww]=im;brand=over(brand,canvas)
    endcopy=text_layer([('ÎN RITMUL TĂU',812,745,29,(168,220,231,255))])
    mobile_copy=text_layer([('Rutina ta.',250,500,65,(255,255,255,255)),('Oriunde.',250,585,65,(168,220,231,255))])
    word_layer=np.zeros((H,W,4),np.uint8);word_layer[330:438,250:680]=cv2.resize(word,(430,108),interpolation=cv2.INTER_AREA)
    mobile_copy=cv2.add(mobile_copy,word_layer)
    stage_background=None
    def mobile_stage(screen,background,copy_opacity=1):
        image=background.copy()
        border=np.zeros((H,W,4),np.uint8)
        cv2.rectangle(border,(1146,16),(1634,1064),(231,220,168,85),2,cv2.LINE_AA)
        image=over(image,border)
        image=over(image,warp_layer(cv2.cvtColor(screen,cv2.COLOR_BGR2BGRA),MOBILE_QUAD))
        return over(image,mobile_copy,copy_opacity)
    introcopy=text_layer([('O ZI. UN RITM. UN PLAN.',130,790,25,(168,220,231,255)),('Fiecare zi începe cu tine.',126,840,62,(255,255,255,255))])
    titlegradient=np.zeros((H,W,4),np.uint8);titlegradient[:,:,:3]=BG;titlegradient[:,:,3]=(np.clip((np.arange(H)[:,None]-480)/600,0,.75)*255).astype(np.uint8)
    appmeta=json.loads((out/'capture.json').read_text())
    appmeta['path']=str(Path(appmeta['path']) if Path(appmeta['path']).is_absolute() else out/appmeta['path'])
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',appmeta['path']]))
    apptotal=float(probe['format']['duration'])
    appframes=frames(appmeta['path'],max(0,apptotal-5.3),5.3,780,1688)
    house=frames(by['215430'],.45,2.8)
    phone_a=frames(by['215711'],12.8,3.2)
    phone_b=frames(by['215711'],18.1,53/FPS)
    encoder=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(out/'picture.mp4')],stdin=subprocess.PIPE)
    previews={60:'01-acasa',170:'02-pictograma',218:'02b-selectie',229:'02c-apasare',240:'03-zoom-telefon',257:'04-incarcare-centru',276:'05-deplasare-dreapta',294:'06-mobil-dreapta',355:'07-aplicatie',405:'08-meniu',475:'09-final'}
    lastapp=None
    lastphone=None
    for i in range(round(DURATION*FPS)):
        t=i/FPS
        if t<2.8:
            frame=next(house);frame=over(frame,titlegradient);frame=over(frame,introcopy,smooth((t-.25)/.55)*smooth((2.8-t)/.35));frame=(frame*smooth(t/.35)).astype(np.uint8)
        elif t<MAIN_START:
            if t<6:
                frame=next(phone_a);source_t=12.8+t-2.8
            elif t<6+53/FPS:
                frame=next(phone_b);source_t=18.1+t-6
            else:
                frame=lastphone.copy();source_t=18.1+52/FPS
            lastphone=frame.copy()
            if source_t>=15.3:
                q=quads[min(round((source_t-15.3)*FPS),len(quads)-1)]
                # Selecția nativă ajunge la Fitness după cele două pictograme precedente.
                state=2 if 7.55<=t<7.65 else 1 if source_t>=19.3 else 0
                frame=over(frame,warp_layer(icon_layers[state],q))
                if t>=ZOOM_START:
                    # 1. Camera se apropie de telefon înainte de apariția aplicației.
                    z=smooth((t-ZOOM_START)/(APP_OPEN-ZOOM_START));scale=1+.58*z
                    if stage_background is None:
                        small=cv2.resize(frame,(192,108));blur=cv2.GaussianBlur(small,(0,0),7)
                        gray=cv2.cvtColor(blur,cv2.COLOR_BGR2GRAY);back=cv2.cvtColor(gray,cv2.COLOR_GRAY2BGR)
                        stage_background=cv2.addWeighted(cv2.resize(back,(W,H)),.16,np.full((H,W,3),BG,np.uint8),.84,0)
                    center=q.mean(axis=0);target=(1-z)*center+z*np.array([W/2,H/2])
                    mat=np.float32([[scale,0,target[0]-scale*center[0]],[0,scale,target[1]-scale*center[1]]])
                    if t<APP_OPEN:
                        frame=cv2.warpAffine(frame,mat,(W,H),borderMode=cv2.BORDER_REFLECT101)
                    else:
                        # 2. Aplicația se deschide și rămâne lizibilă în centru.
                        blank=np.full((760,390,4),(*BG,255),np.uint8)
                        frame=over(frame,warp_layer(blank,q.mean(axis=0)+(q-q.mean(axis=0))*1.009))
                        background=cv2.warpAffine(frame,mat,(W,H),borderMode=cv2.BORDER_REFLECT101)
                        reveal=smooth((t-APP_OPEN)/.18)
                        frame=cv2.addWeighted(background,1-reveal,stage_background,reveal,0)
                        projected=cv2.transform(q.reshape(1,4,2),mat)[0]
                        centered=projected+(CENTER_QUAD-projected)*reveal
                        # 3. Abia apoi ecranul se deplasează spre dreapta, în timpul pornirii.
                        slide=smooth((t-SLIDE_START)/(MAIN_START-SLIDE_START))
                        floating=centered+(MOBILE_QUAD-CENTER_QUAD)*slide
                        age=t-APP_OPEN
                        screen=cv2.cvtColor(native[min(int((age+.25)*FPS),len(native)-1)],cv2.COLOR_BGR2BGRA)
                        frame=over(frame,warp_layer(screen,floating),smooth(age/.07))
                        frame=over(frame,mobile_copy,smooth((slide-.2)/.8))
        elif t<MAIN_END:
            try:lastapp=next(appframes)
            except StopIteration:pass
            fade=smooth((t-MAIN_START)/.16)
            launch_stage=mobile_stage(native[-1],stage_background)
            frame=cv2.addWeighted(launch_stage,1-fade,mobile_stage(lastapp,stage_background),fade,0)
        else:
            fade=smooth((t-MAIN_END)/.3);frame=cv2.addWeighted(mobile_stage(lastapp,stage_background),1-fade,brand,fade,0);frame=over(frame,endcopy,smooth((t-MAIN_END-.3)/.5));frame=(frame*(.25+.75*smooth((DURATION-t)/.45))).astype(np.uint8)
        if i in previews:cv2.imwrite(str(out/f'{previews[i]}.jpg'),frame)
        encoder.stdin.write(frame.tobytes())
        if i%90==0:print(f'Render {t:.1f}/{DURATION}s',flush=True)
    encoder.stdin.close();assert encoder.wait()==0
    house.close();phone_a.close();phone_b.close();appframes.close()
    make_audio(out)
    cmd=['ffmpeg','-v','error','-i',str(out/'picture.mp4'),'-i',str(out/'sunete-tranzitie.wav')]
    if args.music:
        cmd+=['-ss',str(args.music_start),'-i',str(args.music),'-filter_complex',f'[2:a]atrim=duration={DURATION},asetpts=PTS-STARTPTS,volume=0.65,afade=t=in:d=0.15,afade=t=out:st={DURATION-.5}:d=0.5[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]','-map','0:v:0','-map','[a]']
    else:cmd+=['-map','0:v:0','-map','1:a:0']
    cmd+=['-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest','-y',str(out/'GetFit-proba-telefon.mp4')]
    subprocess.run(cmd,check=True)
    print(out/'GetFit-proba-telefon.mp4')

if __name__=='__main__':main()
