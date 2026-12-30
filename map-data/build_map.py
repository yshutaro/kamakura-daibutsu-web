"""Mini map picture and the sign texture.  usage: build_map.py DATADIR OUTDIR"""
import sys,os; from PIL import Image,ImageDraw,ImageFont
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'build_city.py')).read().split('# ---- terrain')[0]; exec(src)
W,Hh=2048,1940; Q=2; os.makedirs(OUT,exist_ok=True)
im=Image.new('RGB',(W*Q,Hh*Q),(236,230,214)); d=ImageDraw.Draw(im); P=lambda c:[((x-X0)/(X1-X0)*W*Q,(Y1-y)/(Y1-Y0)*Hh*Q) for x,y in np.asarray(c)[:,:2]]
def poly(g,c,hole=(236,230,214)):
    for p in shapely.get_parts(g):
        if p.geom_type=='Polygon' and p.area>3:
            d.polygon(P(p.exterior.coords),fill=c); [d.polygon(P(h.coords),fill=hole) for h in p.interiors]
def line(g,w,c):
    for p in shapely.get_parts(g):
        if p.geom_type=='LineString':
            q=P(p.coords); w_=max(1,int(round(w*Q*W/(X1-X0)))); d.line(q,fill=c,width=w_,joint='curve')
poly(grass,(206,220,176)); poly(wood,(172,198,150)); poly(beach,(244,228,184)); poly(sea,(142,190,214)); poly(river,(142,190,214))
for x in bld:
    if not x['is_underground']:
        g=geo(x)
        if BOX.intersects(g) and g.area>8:
            n=name(x); poly(g,(214,120,92) if x['class'] in('shrine','temple') else (112,132,160) if x['class']=='train_station' else (208,200,186))
RW=dict(trunk=13,primary=13,secondary=11,tertiary=9,unclassified=7,residential=6,service=4,pedestrian=6,footway=2.4,path=2.2,steps=2.6,track=3)
R_=sorted([x for x in seg if x['subtype']=='road' and x['class'] in RW],key=lambda x:RW[x['class']])
for x in R_:
    if RW[x['class']]>=4: line(geo(x),RW[x['class']]+3,(190,180,160))
for x in R_: line(geo(x),RW[x['class']],(255,226,150) if RW[x['class']]>=11 else (255,255,255) if RW[x['class']]>=4 else (222,206,178))
for x in seg:
    if x['subtype']=='rail' and x['class'] in('light_rail','standard_gauge'): line(geo(x),6,(40,120,96) if x['class']=='light_rail' else (84,88,98)); line(geo(x),2,(240,240,236))
im.resize((W,Hh),Image.LANCZOS).save(OUT+'/MiniMap.png')
F='/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
def row(t,sub,bg,fg,w=1024,h=128,asp=None):
    """draw at the true shape of the board, then squeeze to 1024x128"""
    Wd=int(256*asp); q=Image.new('RGB',(Wd,256),bg); e=ImageDraw.Draw(q); f=ImageFont.truetype(F,150 if sub else 190); 
    b=e.textbbox((0,0),t,font=f,stroke_width=5); s_=min(1,(Wd-40)/(b[2]-b[0])); f=ImageFont.truetype(F,int((150 if sub else 190)*s_)); e.text((Wd/2,105 if sub else 128),t,font=f,fill=fg,anchor='mm',stroke_width=4,stroke_fill=fg)
    if sub: e.text((Wd/2,215),sub,font=ImageFont.truetype(F,46),fill=fg,anchor='mm',stroke_width=1,stroke_fill=fg)
    return q.resize((w,h),Image.LANCZOS)
A=Image.new('RGB',(1024,1024)); G=(22,104,80)
L=[row('鎌倉駅',None,(240,239,234),(46,40,38),asp=4),row('鎌倉駅','Kamakura Station',(48,42,40),(238,232,220),asp=4),row('鎌倉駅','KAMAKURA STA.',(20,74,62),(245,245,240),asp=4),row('長谷駅','HASE STATION',(78,48,46),(70,196,120),asp=6),row('由比ヶ浜駅','YUIGAHAMA STATION',(28,132,96),(248,248,244),asp=3.47),row('和田塚駅','WADAZUKA STA.',(20,74,62),(245,245,240),asp=3.47),row('大異山',None,(58,44,30),(222,184,92),asp=4)]
v=Image.new('RGB',(190,270),(24,22,24)); e=ImageDraw.Draw(v); e.rectangle((4,4,185,265),outline=(206,164,72),width=7); [e.text((95,52+i*82),c,font=ImageFont.truetype(F,78),fill=(226,186,92),anchor='mm',stroke_width=2,stroke_fill=(226,186,92)) for i,c in enumerate('八幡宮')]; L.append(v.resize((1024,128),Image.LANCZOS))
for i,q in enumerate(L): A.paste(q,(0,128*i))
A.save(OUT+'/Signs.png')
