from pathlib import Path
import cairo, gi
gi.require_version('Gdk','3.0')
from gi.repository import Gdk, GLib

import cv2 as cv,numpy as np,math
cv.setNumThreads(3)
Y,X=np.mgrid[0:208,0:200].astype('f')
grid=np.dstack((X,Y))
from gi.repository import GdkPixbuf
def sprites(name,rows,cutoff):
    sheet=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(Path(__file__).with_name(name)),720,180*rows,False)
    pixels=bytearray(sheet.get_pixels())
    for i in range(3,len(pixels),4):
        alpha=pixels[i]
        if alpha<cutoff: pixels[i-3:i+1]=bytes(4)
        elif name=='walk.png': pixels[i]=min(255,(alpha-cutoff)*10)
    sheet=GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(pixels)),GdkPixbuf.Colorspace.RGB,True,8,720,180*rows,720*4)
    return [sheet.new_subpixbuf(i%4*180,i//4*180,180,180) for i in range(4*rows)]

frames=sprites('kitten.png',2,40)[:4]+sprites('walk.png',3,220)
settle=sprites('settle.png',3,70)+sprites('turn.png',3,75)
def frame(index,mirror=False):
 s=cairo.ImageSurface(0,200,208)
 c=cairo.Context(s)
 if index>=0:
  y=4 if index<8 else 16
  if index>=12:y=10-(index-12)//4
  if mirror:c.translate(200,0);c.scale(-1,1)
  Gdk.cairo_set_source_pixbuf(c,settle[index],10,y)
  c.paint()
 else:
  Gdk.cairo_set_source_pixbuf(c,frames[-1-index],10,17 if index==-3 else 2)
  c.paint()
 return np.frombuffer(s.get_data(),np.uint8).reshape(208,200,4).copy()
def gray(a):
 return cv.addWeighted(cv.cvtColor(a,cv.COLOR_BGRA2GRAY),.65,a[:,:,3],.35,0)
def flow(a,b):
 dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
 dis.setFinestScale(0)
 dis.setPatchSize(10)
 dis.setGradientDescentIterations(32)
 return dis.calc(gray(a),gray(b),None)
def intermediate(a,b,n):
 F=flow(a,b);R=flow(b,a)
 for k in range(n):
  if k==0:yield a;continue
  f=k/n
  motion=F*(1-f)-R*f
  left=cv.remap(a,grid-f*motion,None,cv.INTER_LINEAR)
  right=cv.remap(b,grid+(1-f)*motion,None,cv.INTER_LINEAR)
  yield cv.addWeighted(left,1-f,right,f,0)
# Landmarks in pose space. Ears, eye line, nose, collar, supporting feet, tail, rump.
rig={
12: [(69,28),(77,27),(54,72),(55,72),(40,82),(79,106),(71,162),(84,164),(124,159),(159,163),(166,28),(155,70),(147,102)],
13: [(51,34),(80,28),(42,75),(62,73),(40,84),(79,106),(73,163),(90,164),(122,159),(150,163),(165,28),(153,71),(146,102)],
14: [(39,36),(90,25),(49,77),(74,71),(55,85),(81,106),(69,163),(91,165),(112,162),(140,164),(164,35),(150,73),(142,105)],
15: [(32,40),(94,28),(48,78),(74,71),(55,86),(81,106),(64,155),(91,166),(111,162),(137,163),(161,36),(146,72),(141,106)],
16: [(41,40),(100,20),(64,73),(91,67),(76,81),(87,104),(76,158),(91,166),(112,162),(136,163),(154,36),(147,70),(141,106)],
17: [(53,29),(108,21),(76,70),(105,65),(92,78),(92,104),(91,154),(102,165),(88,159),(131,163),(145,37),(138,69),(130,105)],
18: [(54,29),(111,23),(83,70),(110,66),(98,78),(94,104),(94,157),(104,166),(79,161),(118,163),(133,35),(128,68),(124,104)],
19: [(64,29),(125,23),(98,71),(122,67),(115,79),(95,105),(91,166),(112,151),(72,163),(115,161),(48,36),(57,70),(67,104)],
20: [(81,29),(130,22),(116,69),(140,65),(134,79),(104,104),(92,166),(143,155),(72,163),(113,161),(43,36),(55,71),(64,104)],
21: [(97,28),(134,22),(130,68),(149,63),(148,77),(109,104),(100,165),(139,159),(63,163),(83,159),(41,28),(52,70),(62,104)],
22: [(108,27),(137,23),(145,66),(160,65),(160,79),(113,104),(105,166),(128,163),(54,161),(78,159),(42,28),(51,70),(61,104)],
23: [(117,27),(139,23),(156,67),(167,66),(171,78),(119,104),(111,166),(130,161),(46,162),(78,159),(42,28),(51,70),(61,104)],
0:[(55,32),(73,25),(49,69),(51,69),(36,79),(79,103),(40,154),(89,163),(125,158),(168,163),(167,25),(159,64),(150,105)],
1:[(50,29),(90,26),(46,68),(65,68),(49,77),(79,103),(49,159),(87,163),(117,158),(159,163),(161,31),(155,69),(146,105)],
2:[(38,30),(86,25),(50,70),(75,67),(57,79),(78,102),(54,161),(83,163),(108,159),(136,161),(153,45),(147,77),(137,110)],
3:[(39,28),(89,26),(45,69),(69,68),(51,78),(74,104),(54,161),(76,163),(96,160),(111,161),(151,66),(146,101),(127,133)],
4:[(69,23),(126,22),(76,62),(105,61),(88,70),(94,98),(80,163),(96,164),(123,160),(137,158),(167,83),(156,115),(137,121)],
5:[(67,22),(126,22),(86,61),(115,59),(101,68),(99,99),(96,164),(114,164),(78,158),(132,158),(48,98),(53,127),(134,125)],
-1:[(67,15),(136,12),(89,56),(121,54),(105,63),(103,96),(94,165),(115,165),(84,157),(134,157),(53,88),(56,121),(135,120)],
6:[(63,27),(118,22),(83,74),(112,70),(97,79),(96,103),(96,164),(114,164),(80,158),(131,158),(49,103),(53,127),(131,123)],
7:[(50,43),(114,31),(74,90),(106,84),(91,92),(91,115),(89,164),(111,164),(78,158),(131,158),(43,110),(50,134),(137,128)],
8:[(43,60),(97,51),(53,98),(80,96),(63,106),(81,129),(40,158),(68,161),(108,159),(141,158),(154,88),(155,126),(136,125)],
9:[(30,68),(83,56),(51,117),(81,111),(65,120),(85,137),(48,158),(67,160),(113,159),(145,158),(147,90),(153,125),(139,120)],
10:[(25,86),(84,66),(54,132),(89,120),(72,132),(85,145),(52,154),(74,155),(110,158),(141,157),(138,87),(151,121),(137,119)],
11:[(24,100),(80,68),(59,139),(94,124),(80,141),(84,146),(55,155),(75,156),(109,159),(141,155),(136,88),(147,122),(134,118)],
-3:[(26,91),(92,62),(64,138),(98,122),(83,138),(89,146),(58,153),(77,155),(109,157),(140,153),(139,87),(149,119),(135,118)]
}
def field(src,dst):
 p=np.float64(src)/100
 def kernel(x):
  r=((x[:,None]-p)**2).sum(2)
  return r*np.log(r+1e-9)
 H=np.c_[np.ones(len(p)),p]
 weights=np.linalg.solve(np.block([[kernel(p)+np.eye(len(p))*.015,H],[H.T,np.zeros((3,3))]]),np.r_[np.subtract(dst,src),np.zeros((3,2))])
 q=grid[::4,::4].reshape(-1,2)/100
 return cv.resize((np.c_[kernel(q),np.ones(len(q)),q]@weights).reshape(52,50,2).astype('f'),(200,208))
def silhouette(a):
 mask=(a[:,:,3]>127).astype('uint8')
 return cv.distanceTransform(mask,cv.DIST_L2,5)-cv.distanceTransform(1-mask,cv.DIST_L2,5)

def between(a,b,n,i,j,mirror):
 if (i,j) not in [(18,19),(19,20),(7,9),(8,4),(3,4),(4,5),(17,18),(16,17),(15,16),(20,21)]:
  yield from intermediate(a,b,n)
  return
 A,B=np.float32(rig[i]),np.float32(rig[j])
 if mirror:
  if 0<=i<5:A[:,0]=200-A[:,0]
  if 0<=j<5:B[:,0]=200-B[:,0]
 if (i,j)==(4,5) and mirror:
  A=A[[1,0,3,2,4,5,7,6,8,9,10,11,12]]
  A[9]=[132,158];A[12]=[133,120]
 if i==12: A[2]=[42,74]
 if i in (14,15,16,17,18,19,20,21,22):
  A=np.delete(A,[8,9],0);B=np.delete(B,[8,9],0)
 if (i,j) in [(18,19),(7,9),(8,4),(4,5)]:
  A=A[:8];B=B[:8]
  if i==4 and mirror:
   A=np.vstack((A,[[39,85],[44,114],[51,138],[130,144]]));B=np.vstack((B,[[50,98],[54,122],[64,148],[130,144]]))
  if i==4 and not mirror:
   A=np.vstack((A,[[163,90],[158,114],[151,145],[68,120]]));B=np.vstack((B,[[136,108],[136,120],[132,144],[58,122]]))
  if i==18:
   A=np.vstack((A,[[72,110],[119,109],[82,163],[124,159]]));B=np.vstack((B,[[71,114],[115,111],[71,163],[111,158]]))
  if i==7:
   A=np.vstack((A,[[143,115],[148,156],[42,140]]));B=np.vstack((B,[[165,106],[158,155],[40,149]]))
  if i==8:
   A=np.vstack((A,[[164,87],[156,149]]));B=np.vstack((B,[[165,83],[150,138]]))
 if (i,j) in [(0,1),(12,13),(22,23)]:A=np.delete(A,0,0);B=np.delete(B,0,0)
 for k in range(n):
  if not k:yield a;continue
  f=k/n; p=(1-f)*A+f*B
  left=cv.remap(a,grid+field(p,A),None,cv.INTER_LINEAR).astype('f')
  right=cv.remap(b,grid+field(p,B),None,cv.INTER_LINEAR).astype('f')
  da,db=silhouette(left),silhouette(right)
  da=cv.GaussianBlur(da,(3,3),.65)
  db=cv.GaussianBlur(db,(3,3),.65)
  weight=f*f*(3-2*f)
  # A single opaque outline per frame. Disappearing parts are occluded by the torso.
  dist=(1-f)*da+f*db
  if i==18:
   # Hide the tail behind the shoulders at the midpoint.
   d=(X-98)/40
   top=np.clip((105-Y)/26,0,1)
   dist-=top*(np.maximum(0,np.abs(d)-.56)**2)*min(f,1-f)*115
  if i==4 and not mirror:
   dist=cv.morphologyEx(dist,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11)))
  coverage=np.clip(.5+dist*.76,0,1)
  # Align interior details separately from the outer silhouette.
  if i!=18:
   flowfield=flow(left.astype('uint8'),right.astype('uint8'))
   flowfield=cv.GaussianBlur(np.clip(flowfield,-10,10),(7,7),1.6)
   flowfield*=np.clip(np.minimum(da,db)/7,0,1)[:,:,None]
   left=cv.remap(left,grid-f*flowfield,None,cv.INTER_LINEAR)
   right=cv.remap(right,grid+(1-f)*flowfield,None,cv.INTER_LINEAR)
  if i in (7,18,19):
   weight=weight*weight/(weight*weight+(1-weight)*(1-weight))
  if i==18:
   weight=np.where(Y>106,np.clip(4*f-1,0,1),weight)[:,:,None]
  if i==7:
   weight=np.where(Y>128,np.clip((f-.45)*6,0,1),weight)[:,:,None]
  rgb=left*(1-weight)+right*weight
  missing=rgb[:,:,3]<12
  other=np.where((left[:,:,3]>right[:,:,3])[:,:,None],left,right)
  rgb[missing]=other[missing]
  coverage=np.minimum(coverage,rgb[:,:,3]/32)
  rgb[:,:,:3]*=(coverage*255/np.maximum(1,rgb[:,:,3]))[:,:,None]
  rgb[:,:,3]=255*coverage
  yield np.clip(rgb,0,255).astype('uint8')
atlas=[]
starts=[]
def clip(name,poses,counts,mirror=False):
 start=len(atlas)
 for i,n in enumerate(counts):
  a,b=(frame(j,mirror and 0<=j<5) for j in poses[i:i+2])
  atlas.extend(between(a,b,n,*poses[i:i+2],mirror))
 atlas.append(frame(poses[-1],mirror and 0<=poses[-1]<5))
 starts.append(start)
clip('turn',list(range(12,24)),[4]*11)
for right in (False,True):clip('sit',[0,1,2,3,4,5,-1],[5,5,5,6,8,7],right)
clip('nap',[-1,6,7,9,10,11,-3],[11,12,19,11,10,9])
clip('wake',[-3,11,10,9,8,4,5,-1],[6,8,9,10,14,8,6])
for k in range(7):
 a,b=frame(-1),frame(-2)
 # Cover each eye from above with the closed-lid artwork.
 f=k/6
 for x,y in [(89,56),(121,53)]:
  weight=np.clip((y-17+34*f-Y)/3,0,1)*np.clip((17-np.abs(X-x))/3,0,1)*np.clip((18-np.abs(Y-y))/4,0,1)
  a=cv.blendLinear(a,b,1-weight,weight)
 atlas.append(a)
# labubu.py hardcodes these frame numbers (turn_steps .. wake_up, 261 frames): update both together.
assert starts==[0,45,82,119,192] and len(atlas)==261,(starts,len(atlas))
def export(images,columns,path):
 images=list(images)
 images.extend([np.zeros_like(images[0])]*(-len(images)%columns))
 image=np.vstack([np.hstack(images[i:i+columns]) for i in range(0,len(images),columns)])
 for chan in range(3): image[:,:,chan]=np.minimum(255,image[:,:,chan].astype('f')*255/np.maximum(1,image[:,:,3]))
 cv.imwrite(path,image,[cv.IMWRITE_PNG_COMPRESSION,3])
# Remove tiny disconnected flecks and stray strands between the ears.
for idx,a in enumerate(atlas):
 a[a[:,:,:3].max(2)<8]=0
 mask=(a[:,:,3]>90).astype('uint8')
 count,labels,stats,_=cv.connectedComponentsWithStats(mask)
 largest=1+stats[1:,4].argmax()
 a[cv.dilate((labels==largest).astype('uint8'),np.ones((3,3),'uint8'))==0]=0
 if 45<=idx<131 or 232<=idx:
  clean=cv.morphologyEx(a[:,:,3],cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
  keep=np.maximum(cv.dilate(clean,np.ones((3,3),'uint8')),clean)
  a[:45,64:135][keep[:45,64:135]<60]=0
export(atlas,16,str(Path(__file__).with_name('motion.png')))
