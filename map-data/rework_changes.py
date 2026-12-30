"""The changes of version 7 (exec'd inside rework.py)."""
TILE,ASPH,PAVE,DARK,WOODC,CLAY=SRGB(74,80,90)*.85,SRGB(92,94,98),SRGB(176,172,164),SRGB(66,60,56),SRGB(96,74,58),SRGB(224,218,204)
GONE_LM=[]; CUT_ROAD=[]; TAKEN=[]; NOPARTS=[]             # removed landmarks, their stone bases (base height, middle), houses taken away, places without small parts
def drop(b): b.gone=True; NOPARTS.append(b.c)
def road_base(z,m,r=60): CUT_ROAD.append((z,np.asarray(m,float),r))
def lm(n,lod=1): return M[f'LM{n:03}_LOD{lod}']
def ring(b):
    """outline of a building as one polygon"""
    k=lambda p:tuple(np.round(p,2)); nx={}
    for a,c in b.seg: nx.setdefault(k(a),[]).append(k(c)); nx.setdefault(k(c),[]).append(k(a))
    s=next(iter(nx)); o=[s]; last=None
    while True:
        n=[q for q in nx[o[-1]] if q!=last and q!=o[-1]] or [s]; last=o[-1]
        if n[0]==s or len(o)>200: return ccw(np.array(o))
        o.append(n[0])
def posts_frame(n,face,z,inset):
    """frame and size of a hall or gate, from the feet of its corner posts"""
    V,T=lm(n); base=float(V[0,12]); p=V[(np.abs(V[:,2]-base-z)<.02)&(np.round(V[:,11])==0)][:,:2]; m,a,b,d=minrect(p); return frame((m,a-inset,b-inset,d),face,base)
def shell(p,zb,zt,c,kind,fh=3.,cell=3.3):
    """walls along an outline; kinds 1 and 2 count windows across and floors up"""
    at=ccw(p).mean(0); ADDED.discard(zb); r=ccw(p)
    for a,b in edges(r):
        l=np.hypot(*(b-a))
        if l<.05: continue
        n=max(1,round(l/cell)) if kind in(1,2) else l; q=(1/fh if kind in(1,2) else 1); k=kind if kind not in(1,2) or l>1.7 else 11; n=n if k==kind else l
        S.add('Town',[(*a,zb-1.5),(*b,zb-1.5),(*b,zt),(*a,zt)],[(0,1,2),(0,2,3)],c,[(0,-1.5*q),(n,-1.5*q),(n,(zt-zb)*q),(0,(zt-zb)*q)],k,zb,(*at,zb))
def lid(p,z,c,zb,kind=6,down=False,at=None):
    r,t=ears(p); at=ccw(p).mean(0) if at is None else at; S.add('Town',np.c_[r,np.full(len(r),z)],[f[::-1] for f in t] if down else t,c,r,kind,zb,(*at,zb))
def hip(r,z,h,over,c,zb,at,hipped=True,gable=CLAY):
    """plain tiled roof on a rectangle; z: top of the walls"""
    m,a,b,d=r; n=np.array([-d[1],d[0]]); L,W=a+over,b+over; hh=h*W/b; z0=z-(hh-h); R=max(L-W*.8,.05) if hipped else L; P=lambda x,y,q:(*(m+d*x+n*y),q); A,B,C,E=P(-L,-W,z0),P(L,-W,z0),P(L,W,z0),P(-L,W,z0); r1,r2=P(-R,0,z+h),P(R,0,z+h); sl=math.hypot(W,hh); at=(*at,zb)
    for q in([A,B,r2,r1],[C,E,r1,r2]): S.add('Town',q,[(0,1,2),(0,2,3)],c,[(0,0),(2*L,0),(L+R,sl),(L-R,sl)],3,zb,at)
    for t in([B,C,r2],[E,A,r1]):
        if hipped: S.add('Town',t,[(0,1,2)],c,[(0,0),(2*W,0),(W,sl)],3,zb,at)
    if not hipped:
        for s in(-1,1): S.add('Town',[P(s*a,-b,z),P(s*a,b,z),P(s*a,0,z+h*.96)],[(0,1,2) if s>0 else (1,0,2)],gable,None,0,zb,at)
    S.add('Town',[A,B,C,E],[(0,2,1),(0,3,2)],c*.45,None,0,zb,at)
def modest(p,wall=WOODC,over=.3,z=None,low=3.3):
    """quiet Japanese building on its real outline: wooden or plaster walls, one tiled roof for each wing"""
    p=ccw(p); zb=level(p)+.0007*len(TAKEN) if z is None else z; w=wings(p); at=p.mean(0); hs=[]
    for i,r in enumerate(w): hs.append(min(low+.10*r[2]*2,4.8)-(0 if i==0 else .25))
    top=max(hs); shell(p,zb,zb+min(hs),wall,9)
    for i,(r,h) in enumerate(zip(w,hs)):
        if h>min(hs)+.01: shell(corners(r),zb+min(hs)-.05,zb+h,wall,9) if False else [S.add('Town',[(*a,zb+min(hs)-.1),(*b,zb+min(hs)-.1),(*b,zb+h),(*a,zb+h)],[(0,1,2),(0,2,3)],CLAY,None,0,zb,(*at,zb)) for a,b in edges(corners(r))]
        hip(r,zb+h,min(.62*r[2]+.25,4.2),over,TILE,zb,at,hipped=i==0 or r[1]<r[2]*1.3)
    TAKEN.append(p); return zb,w
def flats(p,floors=5):
    p=ccw(p); zb=level(p); at=p.mean(0); top=zb+floors*3.+.5; c=SRGB(219,212,194); shell(p,zb,top+.55,c,2); lid(p,top,SRGB(148,148,146),zb); q=p
    for a,b in edges(p): S.add('Town',[(*b,top),(*a,top),(*a,top+.55),(*b,top+.55)],[(0,1,2),(0,2,3)],c*.8,None,11,zb,(*at,zb))
    TAKEN.append(p)
# ---------------------------------------------------------------- roofs without walls
ROOFS='''-220.3,-504.3,6.1,3.9,89 -221.9,-493.5,11.6,2.1,89 -227.2,-486.7,4.2,4.1,89 -177.5,-497.5,3.8,3.8,3 -30.9,-141.4,3.9,2.5,176 -20.2,-81.6,5.1,3.6,166 -30.0,-70.0,3.2,2.9,84 41.4,-2.8,22.6,12.5,172 310.6,854.2,5.5,2.6,49 576.4,964.8,6.5,3.6,69 1060.9,273.2,17.0,3.0,80 1152.9,301.6,7.8,5.7,44 1190.8,791.7,5.6,3.8,172 1241.3,825.2,5.7,5.2,178 1215.5,81.8,15.9,8.0,170 1214.8,856.9,4.3,3.1,24 1319.7,268.7,21.8,1.9,86 1322.1,309.0,47.0,2.5,87 1374.6,227.3,13.2,1.6,87 1377.5,264.7,13.4,1.7,87 1376.6,248.4,9.9,1.6,87 1377.3,202.4,6.8,1.7,138 1398.9,276.9,13.3,1.6,178 1396.2,195.4,13.1,1.6,172 1393.7,238.5,14.1,4.8,178 1551.5,55.8,4.4,4.0,169 1736.2,-1431.2,11.3,5.3,45 1718.7,-1481.7,22.9,4.5,124 1720.0,-1447.3,13.4,4.4,56 1820.1,980.0,15.9,2.7,55 1813.3,920.3,7.2,5.7,60 1842.4,951.0,7.1,6.2,64 1831.0,785.7,5.0,3.4,73 1888.1,52.6,5.0,4.3,172 1874.2,820.3,15.6,5.4,154 1945.0,885.9,5.0,4.8,151 1931.0,914.0,4.3,3.6,64 1947.4,27.4,5.2,3.6,2 2026.3,620.8,6.0,5.8,137'''
OLDSTYLE={0,1,2,3,4,5,6,7,9,12,25,26,27,28,29,30,32,33,34,35,36,37,38}      # inside temple and shrine grounds
def shelter(r,old,over=.0,rows=2):
    m,a,b,d=r; n=np.array([-d[1],d[0]]); g=float(gz(*corners(r).T).max()); z=float(gz(*corners(r).T).min())-.3+.0003*len(ADDED); NUM.append(999); TOWN[0]=True; start('',Fr(*m,z,math.atan2(d[1],d[0]))); G['cur'].hi=False; h=g-z+(2.8 if not old else 2.5); pa,pb=max(a-.35,a*.8),max(b-.2,b*.75)
    k=max(2,round(2*pa/(3.6 if old else 4.5))+1); c=WOODC if old else DARK*.8
    for u in np.linspace(-pa,pa,k):
        for v in(-pb,pb): post(u,v,0,h,.09 if old else .06,c)
    if old:
        for v in(-pb,pb): bar((-a,v,h-.12),(a,v,h-.12),.12,.18,c)
        w=b+.45; l=a+.45; rise=max(.55*w,.6); cp=COPPER*.85; hp=a<b*1.6; R=max(l-w*.8,.1) if hp else l; P=[(-l,-w,h),(l,-w,h),(l,w,h),(-l,w,h),(-R,0,h+rise),(R,0,h+rise)]
        put(P[:2]+[P[5],P[4]],[(0,1,2),(0,2,3)],cp,14,[(0,0),(2*l,0),(l+R,w*1.2),(l-R,w*1.2)]); put(P[2:4]+[P[4],P[5]],[(0,1,2),(0,2,3)],cp,14,[(0,0),(2*l,0),(l+R,w*1.2),(l-R,w*1.2)]); q=([P[1],P[2],P[5]],[P[3],P[0],P[4]])
        for t in q: put(t,[(0,1,2)],cp if hp else CLAY,14 if hp else 0,[(0,0),(2*w,0),(w,w)])
        put(P[:4],[(0,2,1),(0,3,2)],c*.8); bar((-R,0,h+rise+.06),(R,0,h+rise+.06),.22,.2,cp*.7)
    else: bx(-a-over,a+over,-b-over,b+over,h,h+.24,DARK,0,skip='d'); put([(-a-over,-b-over,h),(a+over,-b-over,h),(a+over,b+over,h),(-a-over,b+over,h)],[(0,2,1),(0,3,2)],DARK*1.5)
    TOWN[0]=False
def on_road(x0,x1,y0,y1): pass
NR=0
for i,l in enumerate(ROOFS.split()):
    x,y,a,b,t=map(float,l.split(',')); t=math.radians(t); d=np.array([math.cos(t),math.sin(t)]); o=town_at(x,y)
    if i==31: continue                                       # stands inside the stage model
    if o is None and i!=18: print('no building for roof',x,y); continue
    r=[(np.array([x,y]),a/2,b/2,d)]
    if o is not None:
        p=ring(o); drop(o)
        if area(p)/(a*b)<.8: r=wings(p,3.,1.0)
    # bus shelters: the outline is the row of posts, the roof is wider
    bus=i in(18,19,20,21,22,23,24)
    for q in r: shelter((q[0],q[1],max(q[2],1.25) if bus else q[2],q[3]),i in OLDSTYLE); NR+=1
    NOPARTS.append(np.array([x,y]))
print('open roofs',NR)
# ---------------------------------------------------------------- the square in front of Kamakura station: asphalt instead of sand
def drape(p,c,kind,lift,step=2.5):
    p=ccw(p); lo,hi=p.min(0),p.max(0)
    def clip(q,k,v,s):
        o=[]
        for a,b in zip(q,q[1:]+q[:1]):
            A,B=s*(a[k]-v),s*(b[k]-v)
            if A>=0: o.append(a)
            if (A>=0)!=(B>=0): t=A/(A-B); o.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
        return o
    x=np.floor(lo[0]/step)*step
    while x<hi[0]:
        y=np.floor(lo[1]/step)*step
        while y<hi[1]:
            q=[tuple(a) for a in p]
            for k,v,s in((0,x,1),(0,x+step,-1),(1,y,1),(1,y+step,-1)): q=clip(q,k,v,s) if q else q
            if len(q)>2 and area(q)>1e-4: q=ccw(q); S.add('Road',np.c_[q,gz(*q.T)+lift],[(0,j,j+1) for j in range(1,len(q)-1)],c,q,kind,0.,(*q.mean(0),0))
            y+=step
        x+=step
SQUARE=(((1380.5,247),(1404,247),(1404,271),(1400,275),(1386,275),(1380.5,269)),((1377,232),(1403,232),(1403,205),(1382,205),(1377,211)))
for p in SQUARE: drape(p,ASPH,5,.115)
for z0,s in((250,1),(229,-1)):                             # white lines of the bus bays
    for j in range(6): a=np.array([1384.+j*2.9,z0+s*1.5]); b=a+(3.4,s*13); n=np.array([-(b-a)[1],(b-a)[0]])/np.hypot(*(b-a))*.08; drape([a-n,b-n,b+n,a+n],SRGB(214,214,208),0,.135)
# paths over the raised ground of Hase-dera are laid again in small pieces
PATHS={}; nn_=0
for ch,(V,T) in M.items():
    if not ch.startswith('Road'): continue
    P=V[T]; way=np.isin(np.round(P[:,0,11]),(5,8,10)); up=np.zeros(len(T),bool)
    for w in ((1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(0,.5,.5),(.5,0,.5),(1/3,1/3,1/3)): q=np.einsum('j,ijk->ik',np.array(w),P[:,:,:2]); up|=gz(*q.T)>gz0(*q.T)+.03
    up&=way
    if up.any():
        PATHS[ch]=~up
        for t in P[up]:
            if area(t[:,:2])>.02: drape(t[:,:2],t[0,6:9],int(round(t[0,11])),.2,1.25); nn_+=1
print('path pieces laid again',nn_)
# ---------------------------------------------------------------- Hokai-ji: two halls and a low passage instead of one 62 x 32 m hall
P_=lambda t:np.array([[float(v) for v in q.split(',')] for q in t.split()])
HOKAI=P_('2059.7,587.1 2064.3,592.8 2054.5,600.5 2043.4,586.7 2036.7,591.9 2038.3,594.3 2024.2,606.8 2020.4,602.9 2017.8,604.5 2011.5,597.2 2014.0,595.0 2011.5,591.6 2026.3,579.2 2029.6,583.2 2033.8,585.7 2039.3,581.7 2036.8,578.2 2038.3,577.1 2038.1,576.0 2042.2,572.5 2043.8,573.8 2047.4,570.6 2049.9,572.0 2051.4,571.0 2050.7,569.0 2059.6,562.4 2069.9,575.1 2064.6,579.9 2065.9,581.7')
zh=float(lm(72)[0][0,12]); GONE_LM.append(72); road_base(zh,(2042,589)); TAKEN.append(HOKAI); east,west,north,link=wings(HOKAI)[:4]; print('Hokai-ji west',np.round([*west[0],2*west[1],2*west[2]],1),'east',np.round([*east[0],2*east[1],2*east[2]],1))
f,L,W=frame(west,(-1,0)); NUM.append(72); hall('宝戒寺 本堂',(f,L,W),None,SRGB(98,76,60),CLAY,front=('door','shoji','plaster'),side='plaster',base=1.0,rise=8.2,tg=.40,kohai=True,tips=None)
f,L,W=frame(east,(-1,0)); NUM.append(102); hall('宝戒寺 東の棟',(f,L,W),None,SRGB(98,76,60),CLAY,front=('shoji','plaster'),side='plaster',base=.5,rise=4.2,tips=None)
zc=level(HOKAI)-.011
for r,hh,rr,o,hp in((link,2.8,1.35,.35,False),(north,2.9,1.7,.45,True)): shell(corners(r),zc,zc+hh,WOODC,9); hip(r,zc+hh,rr,o,TILE,zc,r[0],hp); zc-=.003
# ---------------------------------------------------------------- halls whose outline fills less than .7 of its rectangle
B_=P_('1662.5,-419.3 1654.5,-417.2 1650.7,-431.9 1653.8,-432.6 1652.9,-436.1 1658.4,-437.5 1659.3,-433.9 1660.2,-434.2 1658.1,-442.1 1656.9,-441.8 1655.9,-445.8 1653.4,-445.2 1651.8,-451.6 1654.3,-452.3 1653.3,-456.1 1664.7,-459.0 1665.7,-455.2 1668.8,-456.0 1670.4,-449.5 1667.5,-448.7 1668.5,-444.8 1661.5,-443.0 1663.5,-435.2 1669.6,-436.8 1670.5,-433.2 1671.2,-433.4 1673.1,-426.0 1671.6,-425.6 1672.1,-423.8 1667.5,-422.7 1667.0,-424.8 1666.3,-424.7 1667.0,-422.1 1662.1,-420.9')
zb=float(lm(58)[0][0,12]); GONE_LM.append(58); road_base(zb,(1661,-439)); w=wings(B_,20,3.,most=2); TAKEN.append(B_); face=np.array([-1.,.26]); print('LM058 wings',[np.round([*r[0],2*r[1],2*r[2]],1).tolist() for r in w])
for k,(r,num) in enumerate(zip(w,(58,104))): f,L,W=frame(r,face); NUM.append(num); hall('社殿',(f,L,W),None,SRGB(92,72,58),front=('door','shoji','plaster'),side='plaster',tips=None)
r=(np.array([1661.0,-438.9]),5.0,1.0,np.array([.255,.967])); zc=level(corners(r))-.013; shell(corners(r),zc,zc+2.6,WOODC,9); hip(r,zc+2.6,.9,.4,TILE,zc,r[0],False)
GONE_LM.append(57); road_base(float(lm(57)[0][0,12]),(1655,897)); modest(P_('1658.2,891.3 1660.6,894.6 1665.3,891.4 1668.4,896.0 1661.8,900.5 1660.1,898.0 1656.2,900.9 1654.3,898.3 1651.8,900.1 1654.7,904.1 1649.4,907.7 1645.5,902.2 1648.6,900.0 1645.5,895.7 1653.5,889.8 1655.9,893.0'))
for x,z in((1782,1078),(1812,1102),(1874,891),(1982,931),(1613,-1485),(1646,-1406),(-263,-680),(-248,-680)):
    b=town_at(x,z,2.5,True)
    if b is None: print('hall not found',x,z); continue
    p=ring(b); drop(b); zb_,w=modest(p); print('hall',x,z,'area',round(area(p)),'wings',[np.round([2*r[1],2*r[2]],1).tolist() for r in w])
GONE_LM.append(41); road_base(float(lm(41)[0][0,12]),(1121,-575)); flats(P_('1105.7,-544.7 1105.0,-545.1 1088.2,-578.7 1135.6,-603.9 1136.2,-603.9 1142.3,-593.3 1142.9,-593.2 1145.7,-588.0 1146.3,-587.8 1151.9,-577.4 1150.9,-576.2 1138.3,-569.6 1133.9,-577.2 1131.1,-576.6 1130.6,-578.2 1132.4,-579.7 1132.4,-581.5 1130.1,-583.6 1129.0,-583.6 1108.7,-573.1 1108.1,-571.8 1117.8,-550.8'))
# other halls that fill their rectangle badly
for b in BL:
    if b.hall and not b.gone and b.seg:
        p=ring(b); m,a,c,_=minrect(p); q=area(p)/(4*a*c)
        if q<.8: print('also',b.name,'fills',round(q,2),end='; '); drop(b); modest(p)
print()
# ---------------------------------------------------------------- famous places again, after the photographs
def use(*a): return None
G['use']=use
def redo(ns,base=()):
    for n in ns: GONE_LM.append(n)
    for z,m in base: road_base(z,m)
    NUM.clear(); NUM.extend(ns)
redo([0],[(HZ1,(1872,1010))]); romon(); redo([1]); honden(); redo([4],[(HZ0,(1862,988))]); start('大石段',Fr(*HTOP(-25.5),HZ0,G['AN'])); steps(-6.2,6.2,0,22.5,0,HZ1-HZ0,61,side=.7); lods(fence)
class P0: pass
c=P0(); c.centroid=P0(); f,_,_=posts_frame(2,-AX,1.15,.14); c.centroid.x,c.centroid.y=f.o[:2]; G['use']=lambda *a:c; redo([2]); maiden(); G['use']=use
z3=float(lm(3)[0][0,12]); f,L,W=posts_frame(3,-AX,.7,.14); FL,FW=L,W
for _ in range(30): ov=min(2.3,.7+.09*min(FL,FW)); FL,FW=L+1.5*ov,W+1.5*ov
redo([3],[(z3,(1876,959))]); hall('若宮',(f,FL,FW),-AX,red=True,rc=COPPER*.72,kind=14,front=('door','shoji'),side='renji',tips=GOLD,rail_c=RED)
q=f.o[:2]-f.V[:2]*(W/2+7.6); NUM.append(103); porch('若宮 拝所',*q,float(gz(*q)),f.ang); print('junior shrine',np.round([L,W],1),'porch at',np.round(q,1))
redo([5,6,7],[(float(lm(5)[0][0,12]),(1763,790))]); taiko()
f,L,W=posts_frame(8,(0,-1),.1,.17); redo([8],[(float(lm(8)[0][0,12]),(-29,-105))]); gate('仁王門',(f,L+2.4,W+2.6),None,SRGB(122,56,40),COPPER,14,nio=True,signs=6); print('nio gate',round(L,1),round(W,1))
f,L,W=posts_frame(18,(1,0),.1,.113); redo([18],[(float(lm(18)[0][0,12]),(-177,-481))]); gate('山門',(f,L+2.4,W+2.6),None,SRGB(74,60,52),lantern=True); print('Hase gate',round(L,1),round(W,1))
redo([21,22],[(float(lm(21)[0][0,12]),(1311,237)),(float(lm(22)[0][0,12]),(1307,201))]); kama_west()
def base_box(z,m):
    P=np.concatenate([V[(np.abs(V[:,12]-z)<1e-3)&(np.round(V[:,11])==15)&(np.hypot(*(V[:,:2]-m).T)<40)][:,:2] for k,(V,T) in M.items() if k.startswith('Road')]); return minrect(P)
z=float(lm(30)[0][0,12]); m,a,b,d=base_box(z,(13,-615)); f,L,W=frame((m,a,b,d),(-math.cos(math.radians(18)),-math.sin(math.radians(18))),z); f.o[:2]-=f.V[:2]*.5*0; print('Hase station',np.round([*m,L,W],1)); G['use']=lambda *a:(f,L-1,W-1); redo([30],[(z,(13,-615))]); hase(); G['use']=use
for num,old,nm,si,to in((31,27,'由比ヶ浜駅',4,(490,-458)),(32,26,'和田塚駅',5,(910,-342))):
    zp=float(lm(old)[0][0,12]); P=np.concatenate([V[(np.abs(V[:,12]-zp)<1e-3)&(np.round(V[:,11])==15)&(np.abs(V[:,2]-zp)<.02)][:,:2] for k,(V,T) in M.items() if k.startswith('Road')]); far=P[np.argmin(np.hypot(*(P-to).T))]; near_=P[np.hypot(*(P-far).T)<16]
    m,La,_,d=minrect(P); d=d if d@(np.array(to)-m)>0 else -d; end=m+d*La; s=d; redo([num],[(float(lm(num)[0][0,12]),lm(num)[0][:,:2].mean(0))]); entrance(nm,end,s,zp,si); print(nm,'platform end',np.round(end,1),'looks',np.round(s,2),'height',round(zp-float(gz(*(end+s*1.6))),2))
# ---------------------------------------------------------------- every hall that is still there: solids for the overlap test
new_tri={}
for k,l in NEW.items():
    A=np.concatenate(l); new_tri[k]=A.reshape(-1,3,13)
SO=[town_solid(b,*CH_[b.ch]) for b in BL if b.seg and not b.gone]
for n in sorted({int(k[2:5]) for k in M if k.startswith('LM')}-SKIP-set(GONE_LM)): V,T=lm(n); SO.append(lm_solid(n,V,T))
for k,A in new_tri.items():
    if k.startswith('LM') and k.endswith('LOD1') and int(k[2:5]) not in SKIP: V=A.reshape(-1,13); SO.append(lm_solid(int(k[2:5]),V,np.arange(len(V)).reshape(-1,3)))
    if k.startswith('Town'):
        for z in np.unique(A[:,0,12]):
            t=A[A[:,0,12]==z]; w=t[np.isin(np.round(t[:,0,11]),WALLK)]; seg=[]
            for q in w: lo=[p for p in q if p[2]<z-1.49]; seg+=[(lo[0][:2],lo[1][:2])] if len(lo)==2 else []
            s=Solid(f'N{t[:,:,0].mean():.0f},{t[:,:,1].mean():.0f}',t[:,:,:3],seg or [],z,round(w[0,0,11])==9 if len(w) else False); s.new=(k,z); SO.append(s)
exec(open(f'{HERE}/rework_eaves.py').read())
