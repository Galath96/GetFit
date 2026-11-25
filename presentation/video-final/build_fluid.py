"""Film de 120 s cu viewport întreg, gesturi reale și suprapuneri video continue.

Nu folosește capturi PNG sau elemente decupate din interfața aplicației.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, json, math, subprocess, wave, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import build_film as base

W, H, FPS = 1920, 1080, 60
BLEND = 0.6
PW, PH = 480, 1040


def prepare(project):
    data = json.loads((project/'capture/segments.json').read_text())
    segments = data['segments']
    raw = data['recording']
    directory = project/'interface'
    directory.mkdir(exist_ok=True)
    timing = [('profile',12,18), ('preferences',18,27), ('choices',27,39),
              ('plan',39,45), ('instructions',51,57), ('journal',57,69),
              ('save',69,72), ('recommendation',72,87.5), ('updated',87.5,94),
              ('nutrition',99.4,116)]

    def convert(job):
        name, start, end = job
        source = segments[name]
        seconds = source['end']-source['start']
        duration = end-start+BLEND
        out = directory/f'{name}.mp4'
        if out.exists():
            return
        # Întregul viewport este păstrat. Interpolăm mișcarea înregistrată la 60 fps.
        # Chromium păstrează viewport-ul CSS 390×844 în colțul înregistrării 780×1688.
        # Eliminăm numai spațiul gri al recorderului, păstrând întregul viewport UI.
        vf = (f'crop=390:844:0:0,trim=duration={seconds},setpts=(PTS-STARTPTS)*{duration/seconds},'
              f'scale={PW}:{PH}:flags=lanczos,'
              'minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,'
              'tpad=stop_mode=clone:stop_duration=0.2')
        subprocess.run(['ffmpeg','-v','error','-threads','2','-ss',str(source['start']),
                        '-i',raw,'-vf',vf,'-t',str(duration),'-an','-c:v','libx264',
                        '-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p',
                        '-movflags','+faststart','-y',str(out)],check=True)
        print('Interfață 60 fps:',name,flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(convert,timing))
    sources={x['name']:x['path'] for x in json.loads(Path('/workspace/artifacts/GetFit-video-test/sources.json').read_text())}
    previous=Path('/workspace/artifacts/GetFit-film-2min')
    shots=[]

    def video(a,b,path,ss=0,sd=None,overlay=''):
        shots.append(dict(start=a,end=b,mode='video',asset=str(path),source_start=ss,
                          source_duration=sd or b-a+BLEND,title='',subtitle='',label='',overlay=overlay))

    def motion(name,a,b,title,subtitle,label,demo=False):
        shots.append(dict(start=a,end=b,mode='motion',asset=str(directory/f'{name}.mp4'),
                          source_start=0,source_duration=b-a+BLEND,
                          title=title,subtitle=subtitle,label=label,demo=demo))

    video(0,2,sources['215430'],.45,overlay='O zi. Un ritm. GetFit.')
    # La 4,5 s ajungem exact la sursa 18,8 s a tranziției aprobate:
    # gestul și telefonul continuă în aceeași poziție, fără salt de timp.
    video(2,4.5,sources['215711'],16.3)
    video(4.5,12,previous/'intro/GetFit-tranzitie-continua-60fps.mp4',sd=8.1)
    motion('profile',12,18,'Totul începe\ncu tine.','Un profil. Un PIN.\nSpațiul tău.','PROFILUL TĂU')
    motion('preferences',18,27,'Obiectivul tău.\nTimpul tău.','Locul, zilele și echipamentul.\nTu stabilești ritmul.','PREFERINȚE')
    motion('choices',27,39,'Trei variante.\nTu alegi.','Același obiectiv. Aceleași zile.\nExerciții și combinații diferite.','PROGRAMUL TĂU')
    motion('plan',39,45,'8 săptămâni.\nUn plan clar.','Zile, exerciții și încălzire.\nTotul într-un singur loc.','PROGRAMUL TĂU')
    for a,b,key,ss in [(45,47,'215540',4),(47,49,'215617',2.5),(49,51,'215711',3)]:
        video(a,b,sources[key],ss,overlay='Trecem la mișcare.')
    motion('instructions',51,57,'Știi ce ai\nde făcut.','Deschizi exercițiul.\nUrmezi instrucțiunile.','ANTRENAMENT')
    motion('journal',57,69,'Fiecare serie\ncontează.','Repetări, greutate și dificultate.\nNotezi cum a fost.','JURNAL')
    motion('save',69,72,'Un antrenament.\nÎnregistrat.','Datele tale ajută la alegerea\nurmătorului pas.','JURNAL')
    motion('recommendation',72,87.5,'Planul evoluează.\nTu decizi.','După câteva antrenamente,\no ajustare și un motiv clar.','ADAPTARE',True)
    motion('updated',87.5,94,'Următorul pas.\nMai potrivit.','20 kg → 18 kg, după efort ridicat.\nSchimbarea se aplică după acceptare.','ADAPTARE',True)
    video(94,95,sources['215815'],1,overlay='Mișcare și alimentație.')
    video(95,96,sources['215902'],2,overlay='Mișcare și alimentație.')
    video(96,99.4,previous/'food/GetFit-tranzitie-continua-60fps.mp4',sd=4.2)
    motion('nutrition',99.4,116,'Mănânci bine.\nMai simplu.','Alegi meniul. Deschizi rețeta.\nIngrediente și preparare pas cu pas.','ALIMENTAȚIE')
    video(116,117,sources['215430'],7.5)
    shots.append(dict(start=117,end=120,mode='brand',asset=None,title='',subtitle='',label=''))
    result={'width':W,'height':H,'fps':FPS,'duration':120,'blend_seconds':BLEND,
            'interface':'continuous actual app recording; complete viewport; no UI stills or crops',
            'music':{'preferred':'Lady Gaga - Poker Face','status':'awaiting file'},'shots':shots}
    (project/'edit-fluid.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result


def brand(project):
    icon=project/'assets/icon-512.png'
    if not icon.exists():
        icon=Path(__file__).resolve().parents[2]/'device/web/icon-512.png'
    word=project/'assets/wordmark.png'
    if not word.exists():
        word=Path('/workspace/artifacts/GetFit-video-test/wordmark.png')
    im=Image.fromarray(cv2.cvtColor(base.canvas(),cv2.COLOR_BGR2RGB)).convert('RGBA')
    im.alpha_composite(Image.open(icon).convert('RGBA').resize((160,160),Image.Resampling.LANCZOS),(880,270))
    im.alpha_composite(Image.open(word).convert('RGBA').resize((600,152),Image.Resampling.LANCZOS),(660,490))
    d=ImageDraw.Draw(im)
    d.text((814,715),'ÎN RITMUL TĂU',font=ImageFont.truetype(base.FONT,28),fill=base.CYAN)
    return cv2.cvtColor(np.array(im.convert('RGB')),cv2.COLOR_RGB2BGR)


def soundtrack(project, shots):
    """Efecte sincronizate cu noua cronologie; fără click-uri preluate din vechiul montaj."""
    sr=48000
    audio=np.zeros((120*sr,2),np.float64)
    for shot in shots:
        if shot['mode']!='video' or not any(k in Path(shot['asset']).parts for k in ['intro','food']):
            continue
        speed=shot['source_duration']/(shot['end']-shot['start']+BLEND)
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',shot['asset'],
          '-af',f'atempo={speed}', '-f','f32le','-ar',str(sr),'-ac','2','pipe:1'])
        sound=np.frombuffer(raw,np.float32).reshape(-1,2)
        start=round(shot['start']*sr);count=min(len(sound),len(audio)-start)
        audio[start:start+count]+=sound[:count]
    rng=np.random.default_rng(606)
    for start in [2,18,27,39,45,47,49,51,57,69,72,87.5,94,95,99.4,116,117]:
        t=np.arange(round(.35*sr))/sr
        sound=rng.normal(0,.012,len(t))*np.sin(np.pi*t/.35)**2
        i=round(start*sr);audio[i:i+len(sound)]+=sound[:,None]
    out=project/'assets/GetFit-efecte.wav'
    out.parent.mkdir(exist_ok=True)
    with wave.open(str(out),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr)
        f.writeframes(np.int16(np.clip(audio*2.5,-.95,.95)*32767).tobytes())
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--project',type=Path,required=True)
    p.add_argument('--manifest',type=Path)
    p.add_argument('--preview',action='store_true')
    args=p.parse_args()
    project=args.project
    for name in ['DejaVuSans.ttf','DejaVuSans-Bold.ttf']:
        if (project/'assets'/name).exists():
            setattr(base,'FONT' if name=='DejaVuSans.ttf' else 'BOLD',str(project/'assets'/name))
    data=json.loads(args.manifest.read_text()) if args.manifest else prepare(project)
    shots=data['shots']
    for s in shots:
        if s.get('asset') and not Path(s['asset']).is_absolute():s['asset']=str(project/s['asset'])
    assert shots[0]['start']==0 and shots[-1]['end']==120
    assert all(a['end']==b['start'] for a,b in zip(shots,shots[1:]))
    review=project/'review';review.mkdir(exist_ok=True)
    endcard=brand(project)
    mask=np.zeros((PH,PW),np.uint8)
    cv2.rectangle(mask,(18,0),(PW-19,PH-1),255,-1)
    cv2.rectangle(mask,(0,18),(PW-1,PH-19),255,-1)
    for x,y in [(18,18),(PW-19,18),(18,PH-19),(PW-19,PH-19)]:cv2.circle(mask,(x,y),18,255,-1,cv2.LINE_AA)
    alpha=mask[:,:,None].astype(np.float32)/255
    writer=None
    if not args.preview:
        writer=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24',
           '-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','4',
           '-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-y',
           str(project/'GetFit-fluid-picture.mp4')],stdin=subprocess.PIPE)
    tail=[];total=0
    for n,s in enumerate(shots):
        duration=s['end']-s['start']
        handle=0 if n==len(shots)-1 else BLEND
        output_duration=duration+handle
        mode=s['mode'];bg=base.canvas(s['title'],s['subtitle'],s['label'],s.get('demo',False))
        overlay=None
        if s.get('overlay'):
            lay=Image.new('RGBA',(980,150))
            d=ImageDraw.Draw(lay);d.rounded_rectangle((0,0,979,149),radius=22,fill=(16,20,34,165))
            d.text((35,42),s['overlay'],font=ImageFont.truetype(base.BOLD,43),fill='white')
            a=np.array(lay);overlay=(cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2BGR),a[:,:,3:4].astype(np.float32)/255)
        reader=None
        if mode in ['motion','video']:
            size=(PW,PH) if mode=='motion' else (W,H)
            if args.preview:
                cap=cv2.VideoCapture(s['asset'])
                cap.set(cv2.CAP_PROP_POS_MSEC,(s['source_start']+s['source_duration']*.48)*1000)
                ok,sample=cap.read();cap.release();assert ok,s['asset']
                sample=cv2.resize(sample,size)
            else:
                reader=base.Reader(s['asset'],s['source_start'],s['source_duration'],output_duration,*size)
        count=1 if args.preview else round(output_duration*FPS)
        pending=[]
        for i in range(count):
            local=duration*.48 if args.preview else i/FPS
            global_t=s['start']+local
            if mode=='motion':
                frame=bg.copy()
                screen=sample if args.preview else reader.read()
                x=round(1150+18*math.sin((global_t-12)*2*math.pi/42));y=20
                # Un contur discret de telefon identifică viewport-ul întreg chiar
                # atunci când bara aplicației dispare firesc în timpul derulării.
                left,top,right,bottom=x-10,y-10,x+PW+10,y+PH+10
                radius=29;color=(18,14,10);edge=(76,83,94)
                cv2.rectangle(frame,(left+radius,top),(right-radius,bottom),color,-1)
                cv2.rectangle(frame,(left,top+radius),(right,bottom-radius),color,-1)
                for cx,cy in [(left+radius,top+radius),(right-radius,top+radius),
                              (left+radius,bottom-radius),(right-radius,bottom-radius)]:
                    cv2.circle(frame,(cx,cy),radius,color,-1,cv2.LINE_AA)
                cv2.line(frame,(left+radius,top),(right-radius,top),edge,1,cv2.LINE_AA)
                cv2.line(frame,(left+radius,bottom),(right-radius,bottom),edge,1,cv2.LINE_AA)
                cv2.line(frame,(left,top+radius),(left,bottom-radius),edge,1,cv2.LINE_AA)
                cv2.line(frame,(right,top+radius),(right,bottom-radius),edge,1,cv2.LINE_AA)
                for cx,cy,a0,a1 in [(left+radius,top+radius,180,270),
                                   (right-radius,top+radius,270,360),
                                   (left+radius,bottom-radius,90,180),
                                   (right-radius,bottom-radius,0,90)]:
                    cv2.ellipse(frame,(cx,cy),(radius,radius),0,a0,a1,edge,1,cv2.LINE_AA)
                cv2.line(frame,(right+2,y+190),(right+2,y+247),edge,3,cv2.LINE_AA)
                roi=frame[y:y+PH,x:x+PW]
                frame[y:y+PH,x:x+PW]=np.uint8(roi*(1-alpha)+screen*alpha)
                cv2.line(frame,(x+PW//2-42,bottom-4),(x+PW//2+42,bottom-4),(130,138,147),2,cv2.LINE_AA)
            elif mode=='video':
                frame=sample.copy() if args.preview else reader.read().copy()
                if overlay:
                    color,a=overlay;roi=frame[865:1015,120:1100]
                    frame[865:1015,120:1100]=np.uint8(roi*(1-a)+color*a)
            else:
                frame=endcard.copy()
            if global_t<.3:frame=np.uint8(frame*base.ease(global_t/.3))
            if global_t>119.6:frame=np.uint8(frame*base.ease((120-global_t)/.4))
            if args.preview or i==round(duration*.48*FPS):cv2.imwrite(str(review/f'{n:02}-{s["start"]:06.2f}.jpg'),frame)
            if writer:
                if i<round(BLEND*FPS) and tail:
                    a=base.ease((i+1)/(BLEND*FPS))
                    frame=cv2.addWeighted(tail[i],1-a,frame,a,0)
                if i>=round(duration*FPS) and handle:
                    pending.append(frame)
                else:
                    writer.stdin.write(frame.tobytes());total+=1
        tail=pending
        if reader:reader.close()
        print(f'{n+1}/{len(shots)} · {s["start"]:.1f}–{s["end"]:.1f} · {mode}',flush=True)
    if args.preview:return
    assert total==7200,total
    writer.stdin.close();assert writer.wait()==0
    # Păstrăm efectele, fără a pretinde că fișierul piesei solicitate a fost primit.
    sound=project/'assets/GetFit-efecte.wav'
    if not sound.exists():sound=soundtrack(project,shots)
    subprocess.run(['ffmpeg','-v','error','-i',str(project/'GetFit-fluid-picture.mp4'),'-i',str(sound),
       '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t','120',
       '-movflags','+faststart','-y',str(project/'GetFit-prezentare-fluida.mp4')],check=True)
    music=data.get('music',{})
    if music.get('asset'):
        track=Path(music['asset'])
        if not track.is_absolute():track=project/track
        subprocess.run([sys.executable,str(Path(__file__).with_name('add_music.py')),
           '--video',str(project/'GetFit-prezentare-fluida.mp4'),
           '--music',str(track),'--start',str(music.get('start_seconds',0)),
           '--out',str(project/'GetFit-prezentare-cu-muzica.mp4')],check=True)
    print('Film fluid: 7200 cadre, 120 secunde.',flush=True)


if __name__=='__main__':main()
