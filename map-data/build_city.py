"""Kamakura town from Overture Maps + terrarium elevation.
usage: build_city.py DATADIR OUTDIR      units: metres, x=east, y=north, z=up, origin=Great Buddha"""
import sys,os,json,math,zlib
import numpy as np, shapely, bpy, mapbox_earcut as earcut, pyarrow.parquet as pq
from shapely import affinity
from shapely.ops import nearest_points
D,OUT=sys.argv[1:3]; LON0,LAT0=139.5357212,35.3168482
KX=math.cos(math.radians(LAT0))*111319.49; KY=110950.
X0,X1,Y0,Y1=-620,2260,-1500,1230; H=10.; CH=240.
SRGB=lambda *c:np.array(c,float)/255
rd=lambda t:pq.read_table(f'{D}/{t}.parquet').to_pylist()
def geo(x): return shapely.transform(shapely.from_wkb(x['geometry']) if isinstance(x,dict) else x,lambda c:np.c_[(c[:,0]-LON0)*KX,(c[:,1]-LAT0)*KY])
def pt(lon,lat): return np.array([(lon-LON0)*KX,(lat-LAT0)*KY])
name=lambda x:(x['names'] or {}).get('primary') or ''
rnd=lambda s:zlib.crc32(str(s).encode())/2**32
BOX=shapely.box(X0,Y0,X1,Y1)
land,water,use,seg,bld=map(rd,('land','water','land_use','segment','building'))
clip=lambda g:shapely.make_valid(g).intersection(BOX)
# only the ocean polygon marks the sea ; it is huge, so clip in degrees first
dbox=shapely.box(LON0+X0/KX-.001,LAT0+Y0/KY-.001,LON0+X1/KX+.001,LAT0+Y1/KY+.001)
sea=shapely.union_all([geo(shapely.make_valid(shapely.from_wkb(x['geometry'])).intersection(dbox)) for x in water if x['class']=='ocean'])
river=shapely.union_all([geo(x).buffer(4 if x['class']=='river' else 1.2) if 'Line' in shapely.from_wkb(x['geometry']).geom_type else geo(x) for x in water if x['class'] in('river','stream','pond','water','reservoir')]).intersection(BOX)
_a=np.array([.4213,.9069]); _n=np.array([-_a[1],_a[0]]); CANAL=shapely.Polygon([tuple(np.array([1763.,790.])+_a*i+_n*j) for i,j in((-6,-34),(6,-34),(6,34),(-6,34))]); ponds=shapely.union_all([geo(x).buffer(0) for x in water if x['class'] in('pond','water') and geo(x).geom_type=='Polygon' and geo(x).area>150 and BOX.contains(geo(x))]+[CANAL])     # canal under the drum bridge
beach=shapely.union_all([clip(geo(x)) for x in land if x['class']=='beach'])
wood=shapely.union_all([clip(geo(x)) for x in land if x['class'] in('wood','forest','scrub')])
grass=shapely.union_all([clip(geo(x)) for x in use if x['class'] in('park','garden','grass','grave_yard','cemetery','religious','playground','recreation_ground')])
# ---- terrain
T=np.load(f'{D}/T.npy')
from scipy.ndimage import map_coordinates,gaussian_filter
def dem(x,y):
    lon=LON0+x/KX; lat=np.radians(LAT0+y/KY); n=2**15*256
    c=np.array([(1-np.arcsinh(np.tan(lat))/np.pi)/2*n-12942*256-.5,(lon+180)/360*n-29084*256-.5]); return map_coordinates(TT,c,order=1,mode='nearest')
TT=gaussian_filter(np.clip(T,-2,200),1.5)
gx=np.arange(X0,X1+1,H); gy=np.arange(Y0,Y1+1,H); GX,GY=np.meshgrid(gx,gy,indexing='ij'); pts=shapely.points(GX,GY)
Z=dem(GX,GY); shapely.prepare(sea); shapely.prepare(beach); shapely.prepare(wood); shapely.prepare(grass); shapely.prepare(river)
ds=shapely.distance(pts,sea); isea=shapely.contains(sea,pts); din=np.where(isea,shapely.distance(pts,sea.boundary),0)
Z=np.maximum(Z,.8); Z=np.where(ds<130,np.minimum(Z,.15+ds*.045+np.maximum(ds-60,0)*.12),Z)
Z=np.where(isea,-.02*din-.25,Z); Z=np.maximum(Z,-6)
Z=np.where(shapely.contains(river,pts)&~isea,Z-1.2,Z)
r0=np.hypot(GX,GY-0); pad=float(dem(np.array([0.]),np.array([0.]))[0]); Z=np.where(r0<34,pad,np.where(r0<60,pad+(Z-pad)*((r0-34)/26),Z))
_t2,_t3=pt(139.55246,35.31962),pt(139.55492,35.32367); _ax=(_t3-_t2)/np.linalg.norm(_t3-_t2); HC=np.array([1868.5,1001.5]); HTOP=lambda s:HC+_ax*s; HZ0,HZ1=19.6,30.4   # top of the stairs, levels below and above
_d=np.stack([GX,GY],-1)-HC; _s=_d@_ax; _l=np.abs(_d@np.array([-_ax[1],_ax[0]])); _tg=np.interp(_s,[-60,-24,-2,60],[18.6,HZ0-.08,HZ1-.15,HZ1+.2]); _w=np.clip((62-_l)/26,0,1)*np.clip((_s+88)/30,0,1)*np.clip((58-_s)/22,0,1); _w=_w*_w*(3-2*_w); Z=Z*(1-_w)+_tg*_w
Z=np.where(shapely.contains(ponds.buffer(1),pts),Z-1.6,Z); Z=np.where(shapely.contains(CANAL.buffer(3),pts),np.minimum(Z,float(np.median(Z[shapely.contains(CANAL.buffer(12),pts)]))-2.2),Z)
def gz(x,y):
    """height on the triangulated ground (same diagonal as the mesh)"""
    x=np.asarray(x,float);y=np.asarray(y,float); u=np.clip((x-X0)/H,0,len(gx)-1.001);v=np.clip((y-Y0)/H,0,len(gy)-1.001); i=u.astype(int);j=v.astype(int);u=u-i;v=v-j
    a,b,c,d=Z[i,j],Z[i+1,j],Z[i+1,j+1],Z[i,j+1]
    return np.where(u>v,a+(b-a)*u+(c-b)*v,a+(c-d)*u+(d-a)*v)
SAND,GRASS,WOOD,URB,ROCK=SRGB(216,198,160),SRGB(124,146,86),SRGB(72,98,58),SRGB(170,163,148),SRGB(128,118,98)
C=np.tile(URB,GX.shape+(1,)); gyr,gxr=np.gradient(Z,H)[1],np.gradient(Z,H)[0]; slope=np.hypot(gxr,gyr)
C[shapely.contains(grass,pts)]=GRASS; iw=shapely.contains(wood,pts); steep=(slope>.32)&(Z>14); C[iw|steep]=WOOD
C[(ds<70)&(shapely.contains(beach,pts)|isea|(ds<12))]=SAND
C=C*(.93+.14*np.random.RandomState(1).rand(*GX.shape))[...,None]
# ---- chunked mesh store.  kind: 0 plain 1 house wall 2 concrete wall 3 tiled roof 4 foliage 5 road 6 flat roof
class Store:
    def __init__(s): s.d={}
    def add(s,layer,v,f,c,uv=None,kind=0,base=None,at=None):
        v=np.asarray(v,float); f=np.asarray(f,int); a=v.mean(0) if at is None else at
        k=(layer,int((a[0]-X0)//CH),int((a[1]-Y0)//CH)); n=len(v)
        c=np.broadcast_to(c,(n,3)); uv=np.zeros((n,2)) if uv is None else uv
        e=np.c_[np.full(n,kind),np.broadcast_to(v[:,2].min() if base is None else base,n)]
        s.d.setdefault(k,[]).append((v,f,c,uv,e))
S=Store()
def quad(layer,p,c,uv,kind,base,at): S.add(layer,p,[(0,1,2),(0,2,3)],c,uv,kind,base,at)
ni=int(CH/H)
for i in range(0,len(gx)-1,ni):
    for j in range(0,len(gy)-1,ni):
        a=slice(i,min(i+ni,len(gx)-1)+1);b=slice(j,min(j+ni,len(gy)-1)+1); w,h=GX[a,b].shape
        id_=np.arange(w*h).reshape(w,h); q=[id_[:-1,:-1],id_[1:,:-1],id_[1:,1:],id_[:-1,1:]]; q=[t.ravel() for t in q]
        S.add('Ground',np.c_[GX[a,b].ravel(),GY[a,b].ravel(),Z[a,b].ravel()],np.r_[np.c_[q[0],q[1],q[2]],np.c_[q[0],q[2],q[3]]],C[a,b].reshape(-1,3),at=(GX[a,b][0,0]+1,GY[a,b][0,0]+1))
# ---- roads and rails
RW=dict(trunk=11,primary=11,secondary=9,tertiary=7,unclassified=5,residential=4.4,service=3.2,pedestrian=5,footway=1.9,path=1.5,steps=2.2,track=2.5)
ASP,PATH,RAIL=SRGB(92,94,98),SRGB(188,178,158),SRGB(120,108,96); rails=[]; wak=None
def strip(line,w,c,lift,kind=5):
    if line.length<2: return
    n=max(2,int(line.length/5)+1); s=np.linspace(0,line.length,n); p=np.array([shapely.line_interpolate_point(line,t).coords[0] for t in s])
    t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; m=np.c_[-t[:,1],t[:,0]]*w/2
    L,M,R=p+m,p,p-m; z=[gz(q[:,0],q[:,1]) for q in(L,M,R)]; z=np.maximum(np.maximum(z[0],z[1]),z[2]) if w<8 else None
    zz=[np.maximum(gz(q[:,0],q[:,1]),1.0)+lift if z is None else np.maximum(z,1.)+lift for q in(L,R)]
    v=np.r_[np.c_[L,zz[0]],np.c_[R,zz[1]]]; f=[g for i in range(n-1) for g in((i,n+i,n+i+1),(i,n+i+1,i+1))]
    uv=np.r_[np.c_[np.full(n,-w/2),s],np.c_[np.full(n,w/2),s]]
    # cut into chunks
    for a in range(0,n-1,24):
        b=min(n-1,a+24); I=np.r_[a:b+1,n+a:n+b+1]; k=b-a+1
        S.add('Road',v[I],[g for i in range(k-1) for g in((i,k+i,k+i+1),(i,k+i+1,i+1))],c,uv[I],kind)
for x in seg:
    if x['subtype'] not in('road','rail'): continue
    g=geo(x)
    if x['subtype']=='rail':
        if x['class'] in('light_rail','standard_gauge'):
            rails.append((x['class'],g)); [strip(p,3.2,RAIL,.14,7) for p in shapely.get_parts(g.intersection(BOX)) if p.geom_type=='LineString']
        continue
    w=RW.get(x['class']); 
    if not w: continue
    foot=w<2.6 and x['class']!='service' or x['class'] in('pedestrian','steps')
    for p in shapely.get_parts(g.intersection(BOX)):
        if p.geom_type=='LineString': strip(p,w,PATH if foot else ASP,.10 if foot else .13+w*.006,8 if foot else 10 if w>=7 else 5)
# ---- buildings
WALL=[SRGB(*c) for c in((232,226,212),(214,202,180),(240,236,228),(196,186,170),(170,150,126),(222,214,206),(120,98,78),(206,212,214))]
TILE=[SRGB(*c) for c in((74,80,90),(92,96,104),(112,84,70),(84,74,68),(64,70,78),(126,104,88))]
SHU,WOODC,STONE=SRGB(196,62,40),SRGB(96,74,58),SRGB(178,174,164)
def ring(p): 
    c=np.array(p.exterior.coords)[:-1]; return c if shapely.is_ccw(p.exterior) else c[::-1]
DET=[]; REC=[]                                         # small parts that only show up close: (x,y,z,yaw,sx,sy,sz,kind,variant)
PH=lambda a,b:(a*.7548777+b*.5698403)%1.               # same rule as in TownPattern.hlsl: a window where >= .30
def part(x,y,z,yaw,sx,sy,sz,kind,var=0): DET.append((x,y,z,yaw,sx,sy,sz,kind,var))
def walls(p,zb,zt,c,kind,at,seed=0.,fh=2.85):
    """kind 1 house, 2 office: u counts window cells (starting at a random whole number), v counts floors"""
    door=False; nf=int(round((zt-zb)/fh-.05)); big=0
    for r in [ring(p)]+[np.array(h.coords)[:-1][::(1 if not shapely.is_ccw(h) else -1)] for h in p.interiors]:
        for a,b in zip(r,np.roll(r,-1,0)):
            l=np.hypot(*(b-a))
            if l<.05: continue
            if kind not in(1,2) or l<1.7: quad('Town',[(*a,zb-1.5),(*b,zb-1.5),(*b,zt),(*a,zt)],c,[(0,-1.5),(l,-1.5),(l,zt-zb),(0,zt-zb)],kind if kind not in(1,2) else 11,zb,at); continue
            cw=2.7 if kind==1 else 3.3; n=max(1,int(round(l/cw))); k=int(rnd((round(a[0],1),round(a[1],1)))*60); quad('Town',[(*a,zb-1.5),(*b,zb-1.5),(*b,zt),(*a,zt)],c,[(k,-1.5/fh),(k+n,-1.5/fh),(k+n,(zt-zb)/fh),(k,(zt-zb)/fh)],kind,zb,at)
            d=(b-a)/l; yaw=math.atan2(d[1],d[0]); w=l/n
            for i in range(n):
                m=a+d*w*(i+.5)
                for f in range(min(nf,5)):
                    h=PH(k+i,f); z=zb+f*fh
                    if kind==2: part(*m,z+.55*fh,yaw,w*.80,1,.5*fh,1); continue
                    if h>=.30: 
                        part(*m,z+.505*fh,yaw,w*.5,1,.40*fh,0,int(seed*3))
                        if f==1 and l>5 and h>.86 : part(*m,z,yaw,w*.92,1,1.05,3,int(seed*3))
                    elif f==0:
                        if not door and l>3: door=True; part(*m,z,yaw,min(w*.42,1.0),1,2.1,2,int(seed*3))
                        elif h>.12: part(*(m+d*w*.2),z,yaw,.8,.3,.62,4)
def par(p,z,c,at,zb):
    r=ring(p); q=shapely.buffer(p,-.22,join_style='mitre')
    if q.geom_type!='Polygon' or q.is_empty: return
    for a,b in zip(r,np.roll(r,-1,0)):
        l=np.hypot(*(b-a)); d=(b-a)/max(l,1e-6); n=np.array([-d[1],d[0]])*.22; quad('Town',[(*b,z-.55),(*a,z-.55),(*a,z),(*b,z)],c*.8,[(0,0),(l,0),(l,.5),(0,.5)],11,zb,at); quad('Town',[(*a,z),(*b,z),(*(b+n),z-.02),(*(a+n),z-.02)],c*.95,[(0,0),(l,0),(l,.2),(0,.2)],0,zb,at)
def roofunits(p,z,k):
    if p.area<60: return
    c=np.array(shapely.point_on_surface(p).coords[0]); r=ring(shapely.minimum_rotated_rectangle(p)); d=r[1]-r[0]; y=math.atan2(d[1],d[0]); d=d/np.linalg.norm(d)
    for i in range(min(2+int(p.area/250),6)):
        q=c+d*(i-1.5)*2.4
        if p.buffer(-1).contains(shapely.Point(*q)): part(*q,z,y,1.5,.8,1.3,5)
def cap_(p,z,c,at,zb,kind=6):
    rs=[ring(p)]+[np.array(h.coords)[:-1] for h in p.interiors]; v=np.concatenate(rs); t=earcut.triangulate_float64(v,np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1,3)
    if len(t)==0: return
    q=v[t]; a_,b_=q[:,1]-q[:,0],q[:,2]-q[:,0]; s=a_[:,0]*b_[:,1]-a_[:,1]*b_[:,0]; t[s<0]=t[s<0][:,::-1]; S.add('Town',np.c_[v,np.full(len(v),z)],t,c,v,kind,zb,at)
def roof(rect,z,h,hip,over,c,zb,at,curve=False):
    r=ring(rect); e=np.hypot(*(np.roll(r,-1,0)-r).T); 
    if e[0]<e[1]: r=np.roll(r,-1,0)
    a,b,c_,d=r; L=np.hypot(*(b-a));W=np.hypot(*(c_-b)); u=(b-a)/L;v=(c_-b)/W; m=(a+c_)/2
    L2,W2=L/2+over,W/2+over; hh=h*W2/(W/2); z0=z-(hh-h); R=L2-(W2 if hip else 0)*(1 if not curve else .72); R=max(R,.05)
    P=lambda x,y,zz:(*(m+u*x+v*y),zz); A,B,C_,E=P(-L2,-W2,z0),P(L2,-W2,z0),P(L2,W2,z0),P(-L2,W2,z0); r1,r2=P(-R,0,z+h),P(R,0,z+h)
    sl=math.hypot(W2,hh)
    if not curve: part(*m,z+h,math.atan2(u[1],u[0]),2*R,1,1,6)
    quad('Town',[A,B,r2,r1],c,[(0,0),(2*L2,0),(L2+R,sl),(L2-R,sl)],3,zb,at); quad('Town',[C_,E,r1,r2],c,[(0,0),(2*L2,0),(L2+R,sl),(L2-R,sl)],3,zb,at)
    if hip:
        for t in((B,C_,r2),(E,A,r1)): S.add('Town',t,[(0,1,2)],c,[(0,0),(2*W2,0),(W2,sl)],3,zb,at)
    else:
        g=.96
        for s,(p,q) in((1,(b,c_)),(-1,(d,a))): S.add('Town',[(*p,z),(*q,z),(*(m+u*s*L/2),z+h*g)],[(0,1,2)],WALL[0]*.93,None,0,zb,at)
    S.add('Town',[A,B,C_,E],[(0,2,1),(0,3,2)],c*.45,None,0,zb,at)
t1,t2,t3=pt(139.54825,35.31325),pt(139.55246,35.31962),pt(139.55492,35.32367)
WALK=shapely.union_all([geo(x) for x in seg if x['subtype']=='road' and x['class']!='steps'])
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'landmarks.py')).read(),'landmarks.py','exec'))
print('landmarks',len(LMS))
# still water in the ponds
for g in shapely.get_parts(ponds):
    q=shapely.simplify(g.buffer(1.5),.4); b=ring(q); z=float(np.percentile(gz(b[:,0],b[:,1]),50))-.9
    rs=[b]+[np.array(h.coords)[:-1] for h in q.interiors]; v=np.concatenate(rs); t=earcut.triangulate_float64(v,np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1,3); e=v[t]; a_,b_=e[:,1]-e[:,0],e[:,2]-e[:,0]; k=a_[:,0]*b_[:,1]-a_[:,1]*b_[:,0]; t[k<0]=t[k<0][:,::-1]; S.add('Water',np.c_[v,np.full(len(v),z)],t,SRGB(70,96,84),v,12,z,at=(*g.centroid.coords[0],z))
statue=shapely.Point(0,0).buffer(24); nb=0; foot_u=[]; cnt=dict(temple=0,flat=0,house=0)
roads_w=[]
temple_zone=shapely.union_all([shapely.Point(*pt(*q)).buffer(r) for q,r in(((139.5564,35.3258),150),((139.5331,35.3125),75),((139.5357,35.3170),90),((139.5330,35.3109),30),((139.5535,35.3036),90))])
for x in bld:
    if x['is_underground']: continue
    p=geo(x); 
    if not BOX.contains(p) or p.area<8 or p.intersects(statue): continue
    p=shapely.simplify(p,.25); 
    if p.geom_type!='Polygon' or p.is_empty: continue
    if sea.contains(p.centroid): continue
    c=ring(p); at=c.mean(0); zg=gz(c[:,0],c[:,1]); zb=float(zg.min())*.6+float(zg.max())*.4; k=rnd(x['id']); k2=rnd(x['id']+'b'); ar=p.area; foot_u.append(p)
    rect=shapely.minimum_rotated_rectangle(p); fit=ar/rect.area; nb+=1; n=name(x)
    fl=x['num_floors']
    if any(q.intersection(p).area>.4*p.area for q in used) or any(q.contains(p.centroid) or q.intersection(p).area>.3*p.area for q in EXCL): cnt['landmark']=cnt.get('landmark',0)+1; continue
    if temple_zone.contains(p.centroid) and ar>25 or x['class'] in('shrine','temple') or any(s in n for s in('寺','神社','舞殿','本堂')):
        red=np.hypot(*(at-pt(139.5564,35.3258)))<170; hh=min(3.2+math.sqrt(ar)*.17,8); cnt['temple']+=1
        walls(p,zb,zb+hh,SHU if red else WOODC,9,at)
        if fit>.6: roof(rect,zb+hh,min(2+math.sqrt(rect.area)*.22,8),True,min(2.4,.8+math.sqrt(ar)*.06),TILE[0]*.85 if not red else SRGB(92,104,96),zb,at,True)
        else: cap_(p,zb+hh,TILE[0],at,zb)
        continue
    if ar>330 or fit<.62 or x['class'] in('apartments','office','school','supermarket','public','train_station') or (fl or 0)>2:
        f=fl or (1 if ar<40 else 2 if ar<330 else 3 if k<.6 else 4 if ar<1500 else 2); hh=3.15*f+.4; cnt['flat']+=1
        cc=WALL[int(k*8)%6 if int(k*8)!=6 else 0]; walls(p,zb,zb+hh+.55,cc,2 if f>1 else 1,at,k2,3.15); cap_(p,zb+hh,SRGB(150,150,148)*(.85+.25*k2),at,zb); par(p,zb+hh+.55,cc,at,zb); roofunits(p,zb+hh,k); REC.append((*at,zb,len(DET))); continue
    f=fl or (1 if ar<42 or k2<.12 else 2); hh=2.85*f+.2; cnt['house']+=1; cc=WALL[int(k*8)]
    walls(p,zb,zb+hh,cc,1,at,k2); W=min(np.hypot(*(ring(rect)[1]-ring(rect)[0])),np.hypot(*(ring(rect)[2]-ring(rect)[1])))
    if k2>.93: cap_(p,zb+hh,SRGB(160,160,158),at,zb)
    else: roof(rect,zb+hh,W*.5*(.42+.2*k),k2>.5,.5,TILE[int(k2*60)%6],zb,at)
    REC.append((*at,zb,len(DET)))
print('buildings',nb,cnt)
# ---- hand-made landmarks
def box(c,s,ang,col,kind=0,zb=None,layer='Town',taper=1.):
    x,y,z=s[0]/2,s[1]/2,s[2]; ca,sa=math.cos(ang),math.sin(ang)
    b=[(-x,-y),(x,-y),(x,y),(-x,y)]; v=[(c[0]+(p*ca-q*sa)*t,c[1]+(p*sa+q*ca)*t,c[2]+h) for h,t in((0,1),(z,taper)) for p,q in b]
    v=np.array(v)
    for q in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)): S.add(layer,v[list(q)],[(0,1,2),(0,2,3)],col,np.array([(0,0),(1,0),(1,1),(0,1)])*1.,kind,c[2] if zb is None else zb,at=c)
def cyl(a,b,ra,rb,col,zb,n=10,layer='Town',cap=True):
    a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); u=np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
    t=np.arange(n)/n*2*np.pi; r=np.cos(t)[:,None]*u+np.sin(t)[:,None]*w; v=np.r_[a+r*ra,b+r*rb,[b]]
    f=[g for i in range(n) for g in((i,(i+1)%n,n+(i+1)%n),(i,n+(i+1)%n,n+i))]+([(n+i,n+(i+1)%n,2*n) for i in range(n)] if cap else [])
    S.add(layer,v,f,col,None,0,zb,at=a)
def torii(p,ang,w,h,col,r):
    z=float(gz(*p))-.2; ca,sa=math.cos(ang),math.sin(ang); P=lambda x,zz:(p[0]+x*ca,p[1]+x*sa,z+zz)
    for s in(-1,1): cyl(P(s*w*.54,0),P(s*w*.47,h*.90),r,r*.82,col,z,14)
    cyl(P(-w*.58,h*.70),P(w*.58,h*.70),r*.55,r*.55,col,z,8)
    box(P(0,h*.88),(w*1.36,r*1.7,r*1.25),ang,col,0,z); box(P(0,h*.88+r*1.25),(w*1.5,r*2.3,r*.8),ang,col if col is STONE else SRGB(60,62,64),0,z,taper=1.03)
    box(P(0,h*.70),(r*1.2,r*.5,h*.18),ang,col,0,z)
t1,t2,t3=pt(139.54825,35.31325),pt(139.55246,35.31962),pt(139.55492,35.32367)
ax_=math.atan2(*(t3-t2)[::-1])
torii(t1,ax_+math.pi/2,9.2,8.5,STONE,.46); torii(t2,ax_+math.pi/2,9.5,9.5,SHU,.5); torii(t3,ax_+math.pi/2,9.5,9.5,SHU,.5)
u=(t3-t2)/np.linalg.norm(t3-t2); L=np.linalg.norm(t3-t2); nrm=np.array([-u[1],u[0]])
# Dankazura: raised approach with cherry trees
trees=[]
for s in np.arange(12,L-12,8.):
    q=t2+u*(s+4); box((*q,float(gz(*q))-.6),(8.1,4.6,1.35),ax_,SRGB(200,190,170),0,layer='Road')
    for d in(-3.3,3.3): trees.append((*(q+nrm*d),'sakura'))
# Buddha's stone base, plaza and lanterns
Z0=pad; 
def disc(r,z,col,n=40,layer='Road'):
    t=np.arange(n)/n*2*np.pi; S.add(layer,np.r_[np.c_[r*np.cos(t),r*np.sin(t),np.full(n,z)],[(0,0,z)]],[(i,(i+1)%n,n) for i in range(n)],col,None,8,at=(0,0))
box((0,0,Z0-.3),(44,44,.42),0,SRGB(196,188,172),8,layer='Road')
box((0,1.0,Z0+.1),(12.6,11.4,1.0),0,STONE*.92,0,layer='Road'); box((0,1.0,Z0+1.1),(11.4,10.2,1.04),0,STONE,0,layer='Road',taper=.96)
for sx in(-1,1): 
    for dy in(-14,-19): 
        q=(sx*6.5,dy,Z0+.1); box(q,(1.3,1.3,.5),0,STONE); cyl((q[0],q[1],Z0+.5),(q[0],q[1],Z0+2.1),.24,.2,STONE,Z0); box((q[0],q[1],Z0+2.1),(.9,.9,.7),0,STONE,0,Z0); box((q[0],q[1],Z0+2.8),(1.5,1.5,.45),0,STONE,0,Z0,taper=.2)
# Hachimangu great stairs
hp=pt(139.55625,35.32575); 
# ---- trees : woods, parks, streets
U=shapely.STRtree(foot_u); rng=np.random.RandomState(7)
road_l=shapely.STRtree(R_:=[geo(x) for x in seg if x['subtype'] in('road','rail')])
cand=np.c_[rng.uniform(X0+5,X1-5,115000),rng.uniform(Y0+5,Y1-5,115000)]; cp=shapely.points(cand)
ii=np.clip(((cand[:,0]-X0)/H).round().astype(int),0,len(gx)-1); jj=np.clip(((cand[:,1]-Y0)/H).round().astype(int),0,len(gy)-1)
inw=(shapely.contains(wood,cp)|steep[ii,jj]); ing=shapely.contains(grass,cp)
ok=(inw&(rng.rand(115000)<.95))|(ing&(rng.rand(115000)<.22))|(rng.rand(115000)<.035)
ok&=~shapely.contains(sea,cp)&~shapely.contains(beach,cp)&(np.hypot(*cand.T)>26)&~shapely.contains(river,cp)
hit=np.unique(U.query(cp,predicate='dwithin',distance=2.2)[0]); ok[hit]=False
hit=np.unique(road_l.query(cp,predicate='dwithin',distance=4.5)[0]); ok[hit]=False
for p,w in zip(cand[ok],inw[ok]): trees.append((*p,'wood' if w else 'park'))
# real trees: only positions go to the game (trees.bytes); the models come from build_trees.py
# prototypes 0-2 evergreen broadleaf, 3-4 sugi cedar, 5-6 black pine, 7 cherry
rec=[]; cl=lambda x,y:math.sin(x*.021+1.3)*math.sin(y*.017-.6)+.6*math.sin(x*.009-y*.013)
P2=shapely.points([(t[0],t[1]) for t in trees]); dsea=shapely.distance(P2,sea)
for (x,y,k),sd in zip(trees,dsea):
    u=rng.rand()
    if k=='sakura': pr,sc=7,rng.uniform(.80,1.02)
    elif sd<420 and k!='wood' and u<.7: pr,sc=5+int(rng.rand()*2),rng.uniform(.62,1.05)
    elif k=='wood': pr,sc=(3+int(rng.rand()*2),rng.uniform(.72,1.12)) if cl(x,y)+rng.uniform(-.5,.5)>.45 else (int(rng.rand()*3),rng.uniform(.75,1.22))
    else: pr,sc=(7,rng.uniform(.65,.95)) if u<.18 else (5+int(rng.rand()*2),rng.uniform(.45,.72)) if u<.45 else (int(rng.rand()*3),rng.uniform(.42,.72))
    rec.append((x,float(gz(x,y))-.05,y,sc,rng.uniform(0,360),pr,rng.uniform(.80,1.15),0))
os.makedirs(OUT,exist_ok=True); np.array(rec,'<f4').tofile(f'{OUT}/trees.bytes'); print('trees',len(rec),np.bincount([r[5] for r in rec]))
# ---- write FBX (turned 180deg so Unity gets +x east, +z north)
def emit():
    bpy.ops.wm.read_factory_settings(use_empty=True); mt=bpy.data.materials.new('Town'); out={}; tot={}
    for (ly,i,j),L_ in sorted(S.d.items()):
        k=0;Fs=[]
        for a in L_: Fs.append(a[1]+k); k+=len(a[0])
        v,c,uv,e=[np.concatenate([a[q] for a in L_]) for q in(0,2,3,4)]; f=np.concatenate(Fs); v=v*(-1,-1,1)
        m=bpy.data.meshes.new(f'{ly}_{i:02}_{j:02}'); m.vertices.add(len(v)); m.vertices.foreach_set('co',v.astype(np.float32).ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index',f.astype(np.int32).ravel())
        m.polygons.add(len(f)); m.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*3); m.update(calc_edges=True)
        m.polygons.foreach_set('use_smooth',np.full(len(f),ly in('Ground','Trees')))
        lin=np.where(c<=.04045,c/12.92,((np.clip(c,0,1)+.055)/1.055)**2.4); li=f.ravel()
        ca=m.color_attributes.new('Col','BYTE_COLOR','CORNER'); ca.data.foreach_set('color',np.c_[lin,np.ones(len(c))][li].astype(np.float32).ravel())
        for nm,q in(('UV',uv),('Info',e)): m.uv_layers.new(name=nm).data.foreach_set('uv',q[li].astype(np.float32).ravel())
        m.materials.append(mt); m.validate(); o=bpy.data.objects.new(m.name,m); bpy.context.scene.collection.objects.link(o); out.setdefault(ly,[]).append(o); tot[ly]=tot.get(ly,0)+len(f)
    print(tot,{k:len(v) for k,v in out.items()})
    marks={k:v for k,v in out.items() if k[0]=='L'}; out={k:v for k,v in out.items() if k[0]!='L'}; out['Landmarks']=[]
    for k,v in marks.items(): v[0].name=f'LM{int(k[1:-1]):03}_LOD{0 if k[-1]=="a" else 1}'; out['Landmarks']+=v
    print('landmark tris',sum(v for k,v in tot.items() if k[0]=='L' and k[-1]=='a'),sum(v for k,v in tot.items() if k[0]=='L' and k[-1]=='b'))
    for ly,obs in out.items():
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/Kamakura{ly}.fbx',use_selection=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_anim=False,colors_type='SRGB',mesh_smooth_type='FACE',object_types={'MESH'})
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/Kamakura.blend',compress=True)
os.makedirs(OUT,exist_ok=True); emit()
# details.bytes: int nb, nb*(float x,y,z,radius; int first,count), then parts (float x,y,z; half yaw,sx,sy,sz; byte kind,variant,0,0) in Unity axes
import struct
a0=0; hd=[]; P_=np.array(DET,float)
for x_,y_,z_,e_ in REC:
    if e_>a0: q=P_[a0:e_]; hd.append(struct.pack('<4f2i',x_,z_,y_,float(np.hypot(q[:,0]-x_,q[:,1]-y_).max()),a0,e_-a0)); a0=e_
P_=P_[:a0]; dt=np.dtype([('p','<f4',3),('h','<f2',4),('b','u1',4)]); o=np.zeros(len(P_),dt); o['p']=P_[:,[0,2,1]]; o['h']=P_[:,3:7]; o['b'][:,:2]=P_[:,7:9]; open(f'{OUT}/details.bytes','wb').write(struct.pack('<i',len(hd))+b''.join(hd)+o.tobytes()); print('details',len(hd),len(o),np.bincount(P_[:,7].astype(int)))
json.dump(dict(items=[dict(name=n,x=round(float(p[0]),1),y=round(float(p[2]),1),z=round(float(p[1]),1)) for n,p in LMS]),open(f'{OUT}/landmarks.json','w'),ensure_ascii=False,indent=0)
# ---- data for the game: landmarks and the Enoden line
import heapq
G={}                                                     # shortest rail path Hase -> Kamakura
for c_,g in rails:
    if c_!='light_rail': continue
    for p in shapely.get_parts(g):
        k=[tuple(np.round(t,1)) for t in p.coords]
        for a_,b_ in zip(k,k[1:]): w=math.dist(a_,b_); G.setdefault(a_,[]).append((b_,w)); G.setdefault(b_,[]).append((a_,w))
near=lambda p:min(G,key=lambda n:math.dist(n,p)); s0,s1=near(pt(139.5345,35.3107)),near(pt(139.55014,35.3186)); dist={s0:0};prev={};hq=[(0,s0)]
while hq:
    d_,n_=heapq.heappop(hq)
    for m_,w in G[n_]:
        if d_+w<dist.get(m_,1e9): dist[m_]=d_+w;prev[m_]=n_;heapq.heappush(hq,(d_+w,m_))
path=[s1]
while path[-1]!=s0: path.append(prev[path[-1]])
en=shapely.LineString(path[::-1])
q=[shapely.line_interpolate_point(en,s).coords[0] for s in np.arange(0,en.length,6)]; print('enoden',en.length)
LM=[('高徳院','鎌倉大仏の家',139.5357212,35.3168482),('長谷寺','十一面観音の寺',139.53307,35.31266),('御霊神社','江ノ電の踏切と鳥居',139.53302,35.31089),('長谷駅','江ノ電',139.53603,35.31131),('由比ヶ浜','相模湾の砂浜',139.5400,35.3091),('由比ヶ浜駅','江ノ電',139.54166,35.31277),('和田塚駅','江ノ電',139.54527,35.31361),('一の鳥居','若宮大路の石の大鳥居',139.54825,35.31325),('鎌倉駅','街の玄関',139.55085,35.3188),('二の鳥居','段葛のはじまり',139.55246,35.31962),('小町通り','食べ歩きの通り',139.5520,35.3213),('鶴岡八幡宮','鎌倉の中心',139.5560,35.3252)]
js=dict(landmarks=[dict(name=a,note=b,x=round(float(p[0]),2),y=round(float(gz(*p)),2),z=round(float(p[1]),2)) for a,b,lo,la in LM for p in[pt(lo,la)]],
 enoden=[dict(x=round(a,2),y=round(max(float(gz(a,b)),1)+.2,2),z=round(b,2)) for a,b in q],start=dict(x=0,y=round(Z0+2.1,2),z=-1.0))
json.dump(js,open(f'{OUT}/kamakura.json','w'),ensure_ascii=False,indent=0)
