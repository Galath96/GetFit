"""Urmărirea celui de-al doilea telefon din materialul utilizatorului."""
from pathlib import Path
import sys,json,cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'video-test'))
from render_phone_preview import frames
out=Path('/workspace/artifacts/GetFit-film-2min/food');out.mkdir(exist_ok=True)
source=next(x['path'] for x in json.loads(Path('/workspace/artifacts/GetFit-video-test/sources.json').read_text()) if x['name']=='220035')
start,end,ref=15.8,17.3,15
raw=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in frames(source,start,end-start,960,540)]
quad=np.float32([[798,188],[1155,207],[1051,894],[692,844]])/2
mask=np.zeros(raw[ref].shape,np.uint8);cv2.fillConvexPoly(mask,quad.astype(np.int32),255)
pts=cv2.goodFeaturesToTrack(raw[ref],maxCorners=180,qualityLevel=.01,minDistance=6,mask=mask);qs=[None]*len(raw);qs[ref]=quad
for step in [-1,1]:
 p=ref;points=pts.copy();q=quad.copy()
 for i in range(ref+step,len(raw) if step>0 else -1,step):
  nxt,ok,_=cv2.calcOpticalFlowPyrLK(raw[p],raw[i],points,None,winSize=(31,31),maxLevel=3)
  good=ok.ravel()>0;assert good.sum()>15
  m,_=cv2.findHomography(points[good],nxt[good],cv2.RANSAC,1.8);assert m is not None
  q=cv2.perspectiveTransform(q.reshape(1,4,2),m)[0];qs[i]=q.copy();points=nxt[good].reshape(-1,1,2);p=i
(out/'tracking.json').write_text(json.dumps({'source_start':start,'fps':30,'reference_time':16.3,'quads':(np.array(qs)*2).tolist()},indent=2))
print('Telefonul Alimentație: 45 cadre urmărite')
