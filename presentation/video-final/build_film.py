"""Montaj GetFit, 120 s la 60 fps; toate ecranele aplicației provin din capturi reale.
Rulare: python build_film.py --project /cale/GetFit-film-2min [--preview]
"""
from pathlib import Path
import argparse,json,subprocess,wave,math
from functools import lru_cache
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1920,1080,60
BG=(34,20,16);CYAN=(168,220,231);MUTED=(169,178,195)
cv2.setNumThreads(3)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def ease(x):
 x=float(np.clip(x,0,1));return x*x*(3-2*x)
def wrap(draw,text,font,width):
 lines=[]
 for para in text.split('\n'):
  line=''
  for word in para.split():
   candidate=(line+' '+word).strip()
   if line and draw.textlength(candidate,font=font)>width:lines.append(line);line=word
   else:line=candidate
  lines.append(line)
 return lines

def canvas(title='',subtitle='',label='',demo=False):
 yy,xx=np.mgrid[0:H,0:W];light=np.exp(-((xx-1300)**2/(1000**2)+(yy-450)**2/(900**2)))
 arr=np.zeros((H,W,3),np.uint8)
 for c,v in enumerate(BG):arr[:,:,c]=np.uint8(v+light*(7 if c==0 else 5))
 image=Image.fromarray(cv2.cvtColor(arr,cv2.COLOR_BGR2RGB));d=ImageDraw.Draw(image)
 if label:d.text((140,150),label.upper(),font=ImageFont.truetype(BOLD,22),fill=CYAN)
 if title:
  font=ImageFont.truetype(BOLD,65);lines=wrap(d,title,font,780);y=340
  for line in lines:d.text((135,y),line,font=font,fill='white');y+=85
  y+=26;font=ImageFont.truetype(FONT,28)
  for line in wrap(d,subtitle,font,750):d.text((140,y),line,font=font,fill=MUTED);y+=42
 if demo:d.text((140,930),'Exemplu de utilizare',font=ImageFont.truetype(FONT,20),fill=MUTED)
 if title:
  d.line((140,1010,850,1010),fill=(53,62,80),width=2)
  d.text((140,1030),'GETFIT · ÎN RITMUL TĂU',font=ImageFont.truetype(FONT,15),fill=MUTED)
 return cv2.cvtColor(np.array(image),cv2.COLOR_RGB2BGR)

class Reader:
 def __init__(self,path,start,duration,outduration,width=W,height=H):
  ratio=outduration/duration
  vf=f'setpts=(PTS-STARTPTS)*{ratio:.9f},fps={FPS},scale={width}:{height}:flags=lanczos,tpad=stop_mode=clone:stop_duration=0.3'
  self.p=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(start),'-i',str(path),'-t',str(outduration),'-vf',vf,'-an','-f','rawvideo','-pix_fmt','bgr24','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  self.size=width*height*3;self.shape=(height,width,3);self.last=None
 def read(self):
  b=self.p.stdout.read(self.size)
  if len(b)==self.size:self.last=np.frombuffer(b,np.uint8).reshape(self.shape).copy()
  if self.last is None:raise RuntimeError('Sursa video nu a furnizat cadre')
  return self.last
 def close(self):
  if self.p.poll() is None:self.p.terminate()
  self.p.stdout.close();self.p.wait();self.p.stderr.close()

@lru_cache(maxsize=48)
def read_image(path):
 a=cv2.imread(str(path));assert a is not None,path;return a

def frame_ui(base,img,t,duration,detail=False,crop=None):
 frame=base.copy();src=img
 if crop:
  x0,y0,x1,y1=crop;src=src[y0:y1,x0:x1]
 if detail:
  maxw,maxh=840,850;scale=min(maxw/src.shape[1],maxh/src.shape[0]);ww=round(src.shape[1]*scale);hh=round(src.shape[0]*scale);x=1000+(840-ww)//2;y=(H-hh)//2
 else:ww,hh=480,1040;x,y=1150,20
 # Mișcare foarte mică; păstrăm geometria și lizibilitatea interfeței.
 drift=round(3*math.sin((t/max(duration,.1))*math.pi)) if not detail else 0
 x+=drift
 scaled=cv2.resize(src,(ww,hh),interpolation=cv2.INTER_AREA if ww<src.shape[1] else cv2.INTER_CUBIC)
 frame[y:y+hh,x:x+ww]=scaled
 if not detail:cv2.rectangle(frame,(x-2,y-2),(x+ww+2,y+hh+2),(76,89,98),1,cv2.LINE_AA)
 return frame

def triple(images,t,duration,title,subtitle,menu=False):
 image=Image.fromarray(cv2.cvtColor(canvas(),cv2.COLOR_BGR2RGB));d=ImageDraw.Draw(image)
 d.text((145,65),title,font=ImageFont.truetype(BOLD,57),fill='white')
 d.text((145,155),subtitle,font=ImageFont.truetype(FONT,27),fill=CYAN)
 frame=cv2.cvtColor(np.array(image),cv2.COLOR_RGB2BGR)
 for i,p in enumerate(images):
  src=read_image(str(p));scale=min(440/src.shape[1],650/src.shape[0]);ww=round(src.shape[1]*scale);hh=round(src.shape[0]*scale);x=[150,740,1330][i]+(440-ww)//2;y=310+(650-hh)//2
  frame[y:y+hh,x:x+ww]=cv2.resize(src,(ww,hh),interpolation=cv2.INTER_AREA)
  if i==0 and t>duration*.5:
   alpha=ease((t-duration*.5)/.4);cv2.rectangle(frame,(x-7,y-7),(x+ww+7,y+hh+7),tuple(round(v*alpha+25*(1-alpha)) for v in (231,220,168)),3,cv2.LINE_AA)
 return frame

def days_graphic(t,duration):
 frame=canvas('După câteva\nantrenamente…','GetFit folosește datele\npe care le-ai înregistrat.','PLANUL EVOLUEAZĂ',True)
 image=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));d=ImageDraw.Draw(image)
 for i in range(3):
  x=1080+i*245;y=440;active=t>(i*.5)
  d.rounded_rectangle((x,y,x+205,y+220),radius=22,fill=(39,43,59),outline=CYAN if active else (67,74,91),width=2)
  d.text((x+28,y+28),f'0{i+1}',font=ImageFont.truetype(BOLD,48),fill=CYAN if active else MUTED)
  d.text((x+24,y+112),'20 kg',font=ImageFont.truetype(BOLD,28),fill='white')
  d.text((x+24,y+160),'Efort 9/10',font=ImageFont.truetype(FONT,22),fill=MUTED)
 return cv2.cvtColor(np.array(image),cv2.COLOR_RGB2BGR)

def manifest(project):
 cap=project/'captures';shotsmeta=json.loads((cap/'shots.json').read_text());raw=shotsmeta['recording'];st=shotsmeta['shots']
 sources={x['name']:x['path'] for x in json.loads(Path('/workspace/artifacts/GetFit-video-test/sources.json').read_text())}
 shots=[]
 def add(a,b,mode,asset=None,title='',sub='',label='',**kw):shots.append(dict(start=a,end=b,mode=mode,asset=str(asset) if asset else None,title=title,subtitle=sub,label=label,**kw))
 def ui(a,b,name,title,sub,label='',**kw):add(a,b,'detail' if kw.get('detail') else 'phone',cap/(name+'.png'),title,sub,label,**kw)
 def live(a,b,fromshot,tos, title,sub,label=''):
  start=max(0,st[fromshot]['time']-.25);duration=max(.8,st[tos]['time']-start+.15)
  add(a,b,'live',raw,title,sub,label,source_start=start,source_duration=duration)
 add(0,2,'video',sources['215430'],source_start=.45,source_duration=2,overlay='O zi. Un ritm. GetFit.')
 add(2,4.5,'video',sources['215711'],source_start=12.8,source_duration=2.5)
 add(4.5,12,'video',project/'intro/GetFit-tranzitie-continua-60fps.mp4',source_start=0,source_duration=7.5)
 live(12,16.8,'00-profiluri','01-profil-nume','Totul începe\ncu tine.','Un profil. Un PIN.\nSpațiul tău.','PROFILUL TĂU')
 ui(16.8,19,'02-profil-pin','Totul începe\ncu tine.','Un profil. Un PIN.\nSpațiul tău.','PROFILUL TĂU')
 ui(19,22,'03-obiectiv','Obiectivul tău.\nTimpul tău.','Tu alegi unde, când\nși cât te antrenezi.','PREFERINȚE')
 ui(22,25,'04-programare','În ritmul tău.','3 zile pe săptămână.\n45 de minute disponibile.','PREFERINȚE')
 ui(25,27,'05-echipament','Cu ce ai\nla îndemână.','Exerciții potrivite locului\nși echipamentului ales.','PREFERINȚE')
 add(27,33,'triple',images=[str(cap/f'07-varianta-{i}.png') for i in [1,2,3]],title='Trei variante. Același obiectiv.',sub='Exerciții și combinații diferite. Tu alegi.')
 ui(33,36,'08-varianta-detalii','Alegi ce ți\nse potrivește.','Deschizi variantele\nși compari exercițiile.','PROGRAMUL TĂU')
 live(36,39,'08-varianta-detalii','09-plan','Alegi ce ți\nse potrivește.','Păstrezi programul\npe care vrei să îl urmezi.','PROGRAMUL TĂU')
 ui(39,45,'09-plan','8 săptămâni.\nUn plan clar.','Zile, exerciții și încălzire.\nTotul într-un singur loc.','PROGRAMUL TĂU')
 for a,b,key,ss in [(45,47,'215540',4.0),(47,49,'215617',2.5),(49,51,'215711',3.0)]:add(a,b,'video',sources[key],source_start=ss,source_duration=2,overlay='Trecem la mișcare.')
 ui(51,54,'10-instructiuni','Știi ce ai\nde făcut.','Instrucțiuni și dozare\npentru fiecare exercițiu.','ANTRENAMENT')
 ui(54,57,'10-zi-plan','Știi ce ai\nde făcut.','Încălzire, serii, repetări\nși pauze orientative.','ANTRENAMENT',detail=True,crop=[0,0,708,880])
 live(57,60,'10-instructiuni','11-jurnal','Notezi cum\na fost.','Serii, repetări, greutate\nși dificultate.','JURNAL')
 ui(60,66,'12-exercitiu-jurnal','Fiecare serie\ncontează.','Notezi ce ai făcut,\nîn ritmul tău.','JURNAL',detail=True,crop=[0,0,708,820])
 ui(66,69,'12-exercitiu-jurnal','Cum s-a simțit\nantrenamentul?','Dificultatea ajută GetFit\nsă propună următorul pas.','JURNAL',detail=True,crop=[0,700,708,1116])
 live(69,72,'13-dificultate','14-salvat','Un antrenament.\nÎnregistrat.','Datele tale rămân\nîn jurnalul programului.','JURNAL')
 add(72,75,'days')
 ui(75,79,'15-dupa-antrenamente','Planul evoluează.','După câteva antrenamente,\nceri o recomandare.','ADAPTARE',demo=True)
 ui(79,86.5,'16-recomandare-card','Un motiv clar.\nO alegere a ta.','GetFit propune o ajustare.\nTu alegi dacă o accepți.','ADAPTARE',detail=True,demo=True)
 live(86.5,89,'16-recomandare','17-acceptat','Tu decizi.','Accepți schimbarea\nsau păstrezi programul.','ADAPTARE')
 ui(89,91,'17-acceptat','Schimbarea\neste acceptată.','Se aplică în săptămânile\nurmătoare.','ADAPTARE',demo=True)
 ui(91,94,'18-zi-actualizata','Următorul pas.\nMai potrivit.','Un exemplu: 20 kg → 18 kg,\ndupă dificultate ridicată.','ADAPTARE',detail=True,demo=True,crop=[0,300,708,1100])
 add(94,95,'video',sources['215815'],source_start=1.0,source_duration=1,overlay='Mișcare și alimentație.')
 add(95,96,'video',sources['215902'],source_start=2.0,source_duration=1,overlay='Mișcare și alimentație.')
 add(96,99.4,'video',project/'food/GetFit-tranzitie-continua-60fps.mp4',source_start=0,source_duration=4.2)
 ui(99.4,102.4,'20-preferinte-alimentare','Un meniu\npentru rutina ta.','Preferințe și preparate\npe care le alegi tu.','ALIMENTAȚIE')
 add(102.4,105.4,'triple',images=[str(cap/f'21-meniu-{i}.png') for i in [1,2,3]],title='Trei meniuri. Tu alegi.',sub='7 zile. Rețete potrivite preferințelor tale.')
 ui(105.4,108.4,'22-meniu-ales','Mesele tale.\nMai simplu.','Un meniu pentru săptămână,\nlegat de zilele de antrenament.','ALIMENTAȚIE')
 ui(108.4,111.5,'23-reteta-card','Mănânci bine.\nMai simplu.','Fotografie, ingrediente\nși preparare pas cu pas.','ALIMENTAȚIE',detail=True,crop=[0,0,708,980])
 ui(111.5,113.8,'24-ingrediente','Ingrediente clare.','Vezi ce îți trebuie\npentru o porție.','ALIMENTAȚIE')
 ui(113.8,116,'25-preparare','Pas cu pas.','Deschizi rețeta\nși urmezi prepararea.','ALIMENTAȚIE')
 add(116,117,'video',sources['215430'],source_start=7.5,source_duration=1)
 add(117,120,'brand')
 assert shots[0]['start']==0 and shots[-1]['end']==120
 assert all(abs(shots[i]['end']-shots[i+1]['start'])<1e-7 for i in range(len(shots)-1))
 return shots

def make_audio(project,shots):
 sr=48000;a=np.zeros((120*sr,2),np.float64)
 def add(path,offset,gain=1,speed=1):
  cmd=['ffmpeg','-v','error','-i',str(path)]
  if speed!=1:cmd+=['-af',f'atempo={speed}']
  raw=subprocess.check_output(cmd+['-f','f32le','-ar',str(sr),'-ac','2','pipe:1']);x=np.frombuffer(raw,np.float32).reshape(-1,2);begin=round(offset*sr);n=min(len(x),len(a)-begin);a[begin:begin+n]+=x[:n]*gain
 add(project/'intro/GetFit-tranzitie-continua-60fps.mp4',4.5)
 add(project/'food/GetFit-tranzitie-continua-60fps.mp4',96,speed=4.2/3.4)
 rng=np.random.default_rng(606)
 for t in [16.8,27,36.2,57.3,69.4,88.6,102.5,105.4,108.4]:
  tt=np.arange(round(.12*sr))/sr;x=.04*np.sin(2*np.pi*960*tt)*np.exp(-tt*40);p=round(t*sr);a[p:p+len(x)]+=x[:,None]
 for t in [2,45,47,49,94,116]:
  tt=np.arange(round(.2*sr))/sr;x=rng.normal(0,.018,len(tt))*np.sin(np.pi*tt/.2)**2;p=round(t*sr);a[p:p+len(x)]+=x[:,None]
 a*=2.5
 with wave.open(str(project/'GetFit-efecte.wav'),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes(np.int16(np.clip(a,-.95,.95)*32767).tobytes())


def main():
 global FONT,BOLD
 p=argparse.ArgumentParser();p.add_argument('--project',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--manifest',type=Path);args=p.parse_args();project=args.project
 if (project/'assets/DejaVuSans.ttf').is_file():FONT=str(project/'assets/DejaVuSans.ttf');BOLD=str(project/'assets/DejaVuSans-Bold.ttf')
 if args.manifest:
  shots=json.loads(args.manifest.read_text())['shots']
  for s in shots:
   if s.get('asset') and not Path(s['asset']).is_absolute():s['asset']=str(project/s['asset'])
   if s.get('images'):s['images']=[str(Path(x) if Path(x).is_absolute() else project/x) for x in s['images']]
 else:
  shots=manifest(project)
  (project/'edit.json').write_text(json.dumps({'fps':60,'width':1920,'height':1080,'duration':120,'music':{'preferred':'Lady Gaga - Poker Face','status':'awaiting file'},'shots':shots},indent=2,ensure_ascii=False))
 preview=project/'review';preview.mkdir(exist_ok=True)
 # Sigla în rezoluție mare este aceeași identitate aprobată.
 iconpath=project/'assets/icon-512.png'
 if not iconpath.is_file():iconpath=Path(__file__).resolve().parents[2]/'device/web/icon-512.png'
 wordpath=project/'assets/wordmark.png'
 if not wordpath.is_file():wordpath=Path('/workspace/artifacts/GetFit-video-test/wordmark.png')
 icon=Image.open(iconpath).convert('RGBA')
 word=cv2.imread(str(wordpath),cv2.IMREAD_UNCHANGED)
 brand=canvas()
 temp=Image.fromarray(cv2.cvtColor(brand,cv2.COLOR_BGR2RGB)).convert('RGBA');temp.alpha_composite(icon.resize((160,160),Image.Resampling.LANCZOS),(880,270));im=Image.fromarray(cv2.cvtColor(word,cv2.COLOR_BGRA2RGBA));im=im.resize((600,152),Image.Resampling.LANCZOS);temp.alpha_composite(im,(660,490));d=ImageDraw.Draw(temp);d.text((814,715),'ÎN RITMUL TĂU',font=ImageFont.truetype(FONT,28),fill=CYAN)
 brand=cv2.cvtColor(np.array(temp.convert('RGB')),cv2.COLOR_RGB2BGR)
 cv2.imwrite(str(project/'end-brand.png'),brand)
 writer=None
 if not args.preview:writer=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','4','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(project/'GetFit-picture.mp4')],stdin=subprocess.PIPE)
 previous=None
 for number,s in enumerate(shots):
  mode=s['mode'];duration=s['end']-s['start'];reader=None;bg=canvas(s['title'],s['subtitle'],s['label'],s.get('demo',False))
  triplet=None;days=None;game_overlay=None
  if mode=='triple':triplet=[triple(s['images'],0,duration,s['title'],s['subtitle']),triple(s['images'],duration,duration,s['title'],s['subtitle'])]
  if mode=='days':days=[days_graphic(x,duration) for x in [.1,.6,1.1]]
  if mode=='video' and s.get('overlay'):
   lay=Image.new('RGBA',(980,150));d=ImageDraw.Draw(lay);d.rounded_rectangle((0,0,979,149),radius=22,fill=(16,20,34,165));d.text((35,42),s['overlay'],font=ImageFont.truetype(BOLD,43),fill='white');a=np.array(lay);game_overlay=(cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2BGR),a[:,:,3:4].astype(np.float32)/255)
  if mode in ['video','live']:
   ww,hh=(390,844) if mode=='live' else (W,H)
   if args.preview:
    c=cv2.VideoCapture(s['asset']);c.set(cv2.CAP_PROP_POS_MSEC,(s.get('source_start',0)+s.get('source_duration',duration)*.45)*1000);ok,fr=c.read();c.release();assert ok,s['asset'];vid=cv2.resize(fr,(ww,hh))
   else:reader=Reader(s['asset'],s.get('source_start',0),s.get('source_duration',duration),duration,ww,hh)
  count=1 if args.preview else round(duration*FPS)
  for i in range(count):
   local=duration*.45 if args.preview else i/FPS
   if mode=='video':
    frame=vid.copy() if args.preview else reader.read().copy()
    if game_overlay:
     color,alpha=game_overlay;roi=frame[865:1015,120:1100];frame[865:1015,120:1100]=np.uint8(roi*(1-alpha)+color*alpha)
   elif mode=='live':frame=frame_ui(bg,vid if args.preview else reader.read(),local,duration)
   elif mode in ['phone','detail']:frame=frame_ui(bg,read_image(s['asset']),local,duration,mode=='detail',s.get('crop'))
   elif mode=='triple':
    alpha=ease((local-duration*.5)/.4);frame=cv2.addWeighted(triplet[0],1-alpha,triplet[1],alpha,0)
   elif mode=='days':
    n=min(int(local/.5),2);frame=days[n].copy()
   else:frame=brand.copy()
   if previous is not None and local<.16:
    alpha=ease(local/.16);frame=cv2.addWeighted(previous,1-alpha,frame,alpha,0)
   global_t=s['start']+local
   if global_t<.3:frame=np.uint8(frame*ease(global_t/.3))
   if global_t>119.65:frame=np.uint8(frame*ease((120-global_t)/.35))
   if args.preview or i==round(duration*.45*FPS):cv2.imwrite(str(preview/f'{number:02}-{s["start"]:06.2f}.jpg'),frame)
   if writer:writer.stdin.write(frame.tobytes())
  previous=frame.copy()
  if reader:reader.close()
  print(f'{number+1}/{len(shots)} · {s["start"]:.1f}–{s["end"]:.1f} · {mode}',flush=True)
 if args.preview:return
 writer.stdin.close();assert writer.wait()==0
 make_audio(project,shots)
 subprocess.run(['ffmpeg','-v','error','-i',str(project/'GetFit-picture.mp4'),'-i',str(project/'GetFit-efecte.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t','120','-movflags','+faststart','-y',str(project/'GetFit-prezentare-2-minute.mp4')],check=True)
 print('Film complet: 120 secunde',flush=True)

if __name__=='__main__':main()
