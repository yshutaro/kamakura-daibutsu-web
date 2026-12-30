"""Reworks the finished town without the map data: reads the meshes back from the FBX files (dump made in Unity) and writes only what changes.
usage: rework.py DUMP ASSETSDIR   needs numpy.  Output: Models/Rework.bytes (gzip, read by TownRework.cs), Resources/details.bytes, Resources/trees.bytes
Outlines of roofs without walls and of buildings with two or more wings: from the map data (Overture), in metres, x east, z north."""
import sys,os,ast,math,struct,gzip,re,collections,json
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); DUMP,ASSETS=sys.argv[1:3]
X0,Y0,H,CH=-620,-1500,10.,240.
# ---------------------------------------------------------------- read (Unity axes -> x east, y north, z up)
def read(f):
    b=open(f,'rb').read(); o=0; M={}
    while o<len(b):
        n,=struct.unpack_from('<i',b,o); o+=4; nm=b[o:o+n].decode(); o+=n; a,t=struct.unpack_from('<2i',b,o); o+=8
        V=np.frombuffer(b,'<f4',a*13,o).reshape(a,13).astype(float).copy(); o+=a*52; T=np.frombuffer(b,'<i4',t,o).reshape(-1,3).copy(); o+=t*4; V[:,[1,2]]=V[:,[2,1]]; V[:,[4,5]]=V[:,[5,4]]; M[nm]=(V,T[:,::-1].copy())
    return M
M=read(DUMP)
ZG=np.zeros((289,274))
for k,(V,T) in M.items():
    if k.startswith('Ground'): ZG[np.round((V[:,0]-X0)/H).astype(int),np.round((V[:,1]-Y0)/H).astype(int)]=V[:,2]
UPPER=((-256,-500,-226,-478,33.4),(-252,-478,-236,-466,32.4))          # as in TownRepair.Terrace
def gz(x,y):
    g=gz0(x,y)
    for a,b,c,d,h in UPPER: g=np.maximum(g,h-1.3*np.hypot(np.maximum(np.maximum(a-np.asarray(x,float),np.asarray(x,float)-c),0),np.maximum(np.maximum(b-np.asarray(y,float),np.asarray(y,float)-d),0)))
    return g
def gz0(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float); u=np.clip((x-X0)/H,0,ZG.shape[0]-1.001);v=np.clip((y-Y0)/H,0,ZG.shape[1]-1.001); i=u.astype(int);j=v.astype(int);u=u-i;v=v-j
    a,b,c,d=ZG[i,j],ZG[i+1,j],ZG[i+1,j+1],ZG[i,j+1]; return np.where(u>v,a+(b-a)*u+(c-b)*v,a+(c-d)*u+(d-a)*v)
# ---------------------------------------------------------------- the model functions of landmarks.py, without the map library
NEW={}; TOWN=[False]; NUM=[]; ADDED=set()
class Store:
    def add(s,layer,v,f,c,uv=None,kind=0,base=None,at=None):
        v=np.asarray(v,float); f=np.asarray(f,int).reshape(-1,3); n=len(v); a=v.mean(0) if at is None else np.asarray(at,float); base=v[:,2].min() if base is None else base
        if layer[0]=='L':
            if TOWN[0]:
                if layer[-1]=='a': return
                layer='Town'; ADDED.add(float(np.float32(base)))
            else: layer=f'LM{int(layer[1:-1]):03}_LOD{0 if layer[-1]=="a" else 1}'
        if not layer.startswith('LM'): layer=f'{layer}_{int((a[0]-X0)//CH):02}_{int((a[1]-Y0)//CH):02}'
        c=np.broadcast_to(c,(n,3)); uv=np.zeros((n,2)) if uv is None else np.asarray(uv,float).reshape(n,2); p=v[f]; nn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); l=np.linalg.norm(nn,axis=1); ok=l>1e-9; f=f[ok]; nn=nn[ok]/l[ok][:,None]
        q=f.ravel(); NEW.setdefault(layer,[]).append(np.c_[v[q],np.repeat(nn,3,0),c[q],uv[q],np.full(len(q),kind),np.full(len(q),base)])
S=Store(); SRGB=lambda *c:np.array(c,float)/255
def pt(lon,lat,LON0=139.5357212,LAT0=35.3168482): return np.array([(lon-LON0)*math.cos(math.radians(LAT0))*111319.49,(lat-LAT0)*110950.])
t1,t2,t3=pt(139.54825,35.31325),pt(139.55246,35.31962),pt(139.55492,35.32367); AX=(t3-t2)/np.linalg.norm(t3-t2); HC=np.array([1868.5,1001.5]); HTOP=lambda s:HC+AX*s; HZ0,HZ1=19.6,30.4
G=dict(np=np,math=math,S=S,SRGB=SRGB,gz=gz,AX=AX,SOUTH=-AX,HTOP=HTOP,HZ0=HZ0,HZ1=HZ1,AN=math.atan2(-AX[0],AX[1]),EAST=(1,0),cur=None)
src=open(f'{HERE}/landmarks.py').read(); tree=ast.parse(src); keep=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]; exec(compile(ast.Module([n for n in tree.body if isinstance(n,ast.Assign) and 'WHITE' in ast.dump(n)[:200]][:1]+keep,[]),'landmarks.py','exec'),G)
def start(nm,fr): c=G['cur']=G['Lod'](); c.i=NUM.pop(0); c.fr=fr; c.hi=True
G['start']=start; _fo=G['frame_of']; G['frame_of']=lambda p,face:(None,None,None) if p is None else _fo(p,face)      # no outline here: sizes are written in the model functions
globals().update({k:v for k,v in G.items() if k not in globals()})
# ---------------------------------------------------------------- small geometry kit
def hull(p):
    p=sorted(set(map(tuple,np.round(p,3)))); 
    def half(q):
        o=[]
        for a in q:
            while len(o)>1 and (o[-1][0]-o[-2][0])*(a[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(a[0]-o[-2][0])<=0: o.pop()
            o.append(a)
        return o[:-1]
    return np.array(half(p)+half(p[::-1]))
def minrect(p):
    """middle, half sizes, long direction"""
    h=hull(p); best=None
    for a,b in zip(h,np.roll(h,-1,0)):
        d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); u,v=h@d,h@n; A=np.ptp(u)*np.ptp(v)
        if best is None or A<best[0]: best=(A,d*(u.max()+u.min())/2+n*(v.max()+v.min())/2,np.ptp(u)/2,np.ptp(v)/2,d)
    _,m,a,b,d=best; return (m,a,b,d) if a>=b else (m,b,a,np.array([-d[1],d[0]]))
def area(p): x,y=np.asarray(p).T; return .5*abs(np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1)))
def ccw(p): p=np.asarray(p,float); x,y=p.T; return p if np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1))>0 else p[::-1]
def inside(seg,X,Y):
    """even-odd test against a set of edges"""
    r=np.zeros(X.shape,bool)
    for (x1,y1),(x2,y2) in seg:
        if y1==y2: continue
        r^=((y1>Y)!=(y2>Y))&(X<(x2-x1)*(Y-y1)/(y2-y1)+x1)
    return r
edges=lambda p:list(zip(p,np.roll(p,-1,0)))
def ears(p):
    p=ccw(p); I=list(range(len(p))); T=[]; X=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    while len(I)>3:
        for k in range(len(I)):
            i,j,l=I[k-1],I[k],I[(k+1)%len(I)]; a,b,c=p[i],p[j],p[l]
            if X(a,b,c)<=1e-9: continue
            if any(X(a,b,p[m])>=0 and X(b,c,p[m])>=0 and X(c,a,p[m])>=0 for m in I if m not in(i,j,l)): continue
            T.append((i,j,l)); I.pop(k); break
        else: I.pop(0)
    T.append(tuple(I)); return p,T
def wings(p,least=7.,narrow=1.6,d=None,most=5):
    """splits an outline into rectangles, largest first: (middle, half length, half width, long direction)"""
    p=ccw(p); e=np.roll(p,-1,0)-p; l=np.hypot(*e.T); 
    if d is None: a=np.arctan2(e[:,1],e[:,0])*4; d=math.atan2((l*np.sin(a)).sum(),(l*np.cos(a)).sum())/4; d=np.array([math.cos(d),math.sin(d)])
    n=np.array([-d[1],d[0]]); c=.25; q=np.c_[p@d,p@n]; lo=q.min(0); w,h=np.ceil(np.ptp(q,axis=0)/c).astype(int); X,Y=np.meshgrid(lo[0]+(np.arange(w)+.5)*c,lo[1]+(np.arange(h)+.5)*c,indexing='ij'); m=inside(edges(q),X,Y); out=[]
    while len(out)<most:
        best=(0,); up=np.zeros(h,int)
        for i in range(w):
            up=np.where(m[i],up+1,0); st=[]
            for j in range(h+1):
                k=up[j] if j<h else 0; s=j
                while st and st[-1][1]>=k:
                    s,t=st.pop(); 
                    if t*(j-s)>best[0] and min(t,j-s)*c>=narrow: best=(t*(j-s),i-t+1,i+1,s,j)
                st.append((s,k))
        if best[0]*c*c<least: break
        _,i0,i1,j0,j1=best; m[i0:i1,j0:j1]=False; a,b=(i1-i0)*c/2,(j1-j0)*c/2; mid=d*(lo[0]+(i0+i1)*c/2)+n*(lo[1]+(j0+j1)*c/2); out.append((mid,a,b,d) if a>=b else (mid,b,a,n))
    return out
corners=lambda r:np.array([r[0]+r[3]*r[1]*a+np.array([-r[3][1],r[3][0]])*r[2]*b for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
level=lambda p:float(gz(*np.asarray(p).T).min()*.6+gz(*np.asarray(p).T).max()*.4)
def frame(r,face,z=None):
    """frame, front width and depth of a rectangle whose front looks towards face"""
    m,a,b,d=r; n=np.array([-d[1],d[0]]); f=np.array(face,float); v,FW,FL=max(((s*q,w,l) for q,w,l in((d,2*a,2*b),(n,2*b,2*a)) for s in(-1,1)),key=lambda t:-np.dot(t[0],f)); return Fr(*m,level(corners(r)) if z is None else z,math.atan2(v[1],v[0])-math.pi/2),FL,FW
# ---------------------------------------------------------------- buildings of the town, one by one
WALLK=(1,2,9,11)
class Bld: pass
BL=[]; CH_={k:v for k,v in M.items() if k.startswith('Town')}
for k,(V,T) in CH_.items():
    key=V[:,12]; g=key[T[:,0]]; o=np.argsort(g,kind='stable'); cut=np.flatnonzero(np.diff(g[o]))+1
    for t in np.split(o,cut):
        b=Bld(); b.ch,b.t,b.base=k,t,float(key[T[t[0],0]]); b.i=np.unique(T[t]); v=V[b.i]; kd=np.round(v[:,11]).astype(int); b.kinds=set(kd); b.gone=False; w=np.isin(kd,WALLK)
        b.seg=[]
        for q in T[t]:                                     # bottom edges of the walls
            z=V[q,2]; low=[i for i in q if V[i,2]<b.base-1.49]
            if len(low)==2 and round(V[q[0],11]) in WALLK: b.seg.append((V[low[0],:2],V[low[1],:2]))
        b.c=(v[w][:,:2].min(0)+v[w][:,:2].max(0))/2 if w.any() else np.array([1e9,1e9]); b.hall=9 in b.kinds; b.roof=None; b.name=f'T{b.c[0]:.0f},{b.c[1]:.0f}'
        if 3 in b.kinds and w.any():
            P=np.unique(np.round(v[kd==3][:,:3],3),axis=0); P=P[np.argsort(P[:,2])]
            if len(P)==6: b.roof=P
        BL.append(b)
def town_at(x,z,within=1.6,hall=None):
    c=[b for b in BL if not b.gone and (hall is None or b.hall==hall)]; b=min(c,key=lambda b:np.hypot(*(b.c-(x,z)))); return b if np.hypot(*(b.c-(x,z)))<within else None
# ---------------------------------------------------------------- overlaps: every building is a height field on a .25 m grid
Q=.25
class Solid:
    def __init__(s,name,tri,seg=None,base=0.,hall=False,lm=None,b=None,body=None,step=None): s.name,s.seg,s.base,s.hall,s.lm,s.b,s.bodyp=name,seg,base,hall,lm,b,body; s.set(tri)
    def set(s,tri): s.tri=tri; s.lo=tri[:,:,:2].min((0,1)); s.hi=tri[:,:,:2].max((0,1)); s.r=None
    def raster(s):
        if s.r: return s.r
        i0=np.floor(s.lo/Q).astype(int); n=np.ceil(s.hi/Q).astype(int)-i0+1; lo=np.full(n,1e9); hi=np.full(n,-1e9)
        a,b,c=s.tri[:,0],s.tri[:,1],s.tri[:,2]; D=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
        for a,b,c,d in zip(a,b,c,D):
            if abs(d)<1e-3: continue
            u0=np.maximum(np.floor(np.minimum(np.minimum(a,b),c)[:2]/Q).astype(int)-i0,0); u1=np.ceil(np.maximum(np.maximum(a,b),c)[:2]/Q).astype(int)-i0+1; x=((np.arange(u0[0],u1[0])+i0[0]+.5)*Q)[:,None]; y=((np.arange(u0[1],u1[1])+i0[1]+.5)*Q)[None]
            p=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d; q=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d; m=(p>=0)&(q>=0)&(p+q<=1); z=a[2]+p*(b[2]-a[2])+q*(c[2]-a[2]); sl=np.s_[u0[0]:u0[0]+m.shape[0],u0[1]:u0[1]+m.shape[1]]; L,H_=lo[sl],hi[sl]; m=m[:L.shape[0],:L.shape[1]]; z=z[:L.shape[0],:L.shape[1]]; L[m]=np.minimum(L[m],z[m]); H_[m]=np.maximum(H_[m],z[m])
        X,Y=np.meshgrid((np.arange(n[0])+i0[0]+.5)*Q,(np.arange(n[1])+i0[1]+.5)*Q,indexing='ij'); body=inside(s.seg if s.seg is not None else edges(s.bodyp),X,Y); lo[body]=np.minimum(lo[body],s.base-1.); hi[body]=np.maximum(hi[body],s.base+.5); s.r=(i0,lo,hi,body); return s.r
def clash(a,b):
    """(area in which both take up the same space, area where the floor plans overlap, area where the eaves of one go through the walls of the other)"""
    if (a.lo>b.hi).any() or (b.lo>a.hi).any(): return 0,0,0
    (i,al,ah,ab),(j,bl,bh,bb)=a.raster(),b.raster(); o=np.maximum(i,j); e=np.minimum(np.add(i,al.shape),np.add(j,bl.shape))
    if (e<=o).any(): return 0,0,0
    sa=np.s_[o[0]-i[0]:e[0]-i[0],o[1]-i[1]:e[1]-i[1]]; sb=np.s_[o[0]-j[0]:e[0]-j[0],o[1]-j[1]:e[1]-j[1]]; hit=np.minimum(ah[sa],bh[sb])-np.maximum(al[sa],bl[sb])>.05; A,B=ab[sa],bb[sb]; return hit.sum()*Q*Q,(hit&A&B).sum()*Q*Q,(hit&(A^B)).sum()*Q*Q
SKIP={4,5,6,7,9,23,24,25,26,27,28,29}                     # stairs, bridges, cloister of Kotoku-in, platforms: open things that belong together with their neighbours
def lm_solid(n,V,T):
    base=float(V[0,12]); low=V[(V[:,2]<base+2.0)]; return Solid(f'LM{n:03}',V[:,:3][T],None,base,n not in(20,21,22,30,31,32,46,41,42,43,44,100),n,None,hull(low[:,:2]))
def town_solid(b,V,T): return Solid(b.name,V[:,:3][T[b.t]],b.seg,b.base,b.hall,None,b)
def neighbours(SO):
    grid=collections.defaultdict(list); P=set()
    for i,s in enumerate(SO):
        for x in range(int(s.lo[0]//30),int(s.hi[0]//30)+1):
            for y in range(int(s.lo[1]//30),int(s.hi[1]//30)+1): grid[x,y].append(i)
    for l in grid.values():
        for a in range(len(l)):
            for b in range(a): 
                i,j=l[a],l[b]; s,t=SO[i],SO[j]
                if (s.lo<t.hi).all() and (t.lo<s.hi).all(): P.add((min(i,j),max(i,j)))
    return sorted(P)
def census(SO,label):
    hall,plan,eave=[],[],[]; same={('LM000','LM001')}
    for i,j in neighbours(SO):
        a,b=SO[i],SO[j]
        if (a.name,b.name) in same or (b.name,a.name) in same: continue
        t,p,e=clash(a,b)
        if a.hall or b.hall: hall+=[(t,i,j)] if t>.3 else []
        elif p>.5: plan.append((p,i,j))
        elif e>.15: eave.append((e,i,j))
    print(f'overlaps {label}: halls and gates {len(hall)} pairs ({sum(h[0] for h in hall):.0f} m2), ordinary houses: floor plans {len(plan)} pairs, eaves through a wall {len(eave)} pairs',flush=True); return hall,plan,eave
exec(open(f'{HERE}/rework_changes.py').read())
