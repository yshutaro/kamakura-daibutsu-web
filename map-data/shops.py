# shops.py OSM.json OUT : what kind of shop or public building stands where. Names are left out on purpose.
import json,math,sys,collections
LON0,LAT0=139.5357212,35.3168482;KX=math.cos(math.radians(LAT0))*111319.49;KY=110950.
d=json.load(open(sys.argv[1]))['elements']; xy=lambda p:((p['lon']-LON0)*KX,(p['lat']-LAT0)*KY)
M={}
def add(c,*k): M.update({x:c for x in k})
add('cafe','amenity=cafe','amenity=bar','amenity=pub'); add('food','amenity=restaurant'); add('stall','amenity=fast_food','amenity=ice_cream','shop=deli','shop=butcher','shop=seafood','shop=beverages')
add('sweets','shop=confectionery','shop=pastry','shop=bakery','shop=tea','craft=confectionery','shop=rice','shop=alcohol','shop=wine','craft=brewery'); add('gift','shop=gift','shop=variety_store','shop=pottery','shop=antiques','shop=toys','shop=religion','shop=jewelry','shop=houseware','shop=books','shop=stationery','shop=interior_decoration','shop=tobacco','shop=art','shop=craft','shop=yes','shop=furniture','craft=handicraft','craft=pottery','craft=jewelry','craft=jeweller','tourism=gallery','shop=kitchenware','shop=general','shop=hardware','shop=sports','shop=pet','shop=fabric','amenity=marketplace')
add('clothes','shop=clothes','shop=bag','shop=shoes','shop=cosmetics','shop=perfumery','shop=fashion_accessories','shop=boutique','shop=second_hand','shop=accessories'); add('hair','shop=hairdresser','shop=beauty'); add('green','shop=florist','shop=greengrocer','shop=garden_centre','shop=farm')
add('conv','shop=convenience'); add('super','shop=supermarket','shop=mall','shop=department_store'); add('service','shop=dry_cleaning','shop=massage','shop=mobile_phone','shop=travel_agency','shop=bicycle','shop=laundry','shop=optician','shop=ticket','shop=copyshop','shop=photo','shop=electronics','shop=car','office=estate_agent','office=insurance','office=company','office=coworking','amenity=bicycle_rental','amenity=language_school','amenity=prep_school','craft=dressmaker','craft=photographer','amenity=veterinary')
add('clinic','amenity=pharmacy','amenity=dentist','amenity=doctors','amenity=clinic','shop=chemist','healthcare=doctor','healthcare=dentist','healthcare=pharmacy','healthcare=clinic'); add('bank','amenity=bank'); add('hotel','tourism=hotel'); add('inn','tourism=guest_house','tourism=hostel')
add('school','amenity=school'); add('kids','amenity=kindergarten'); add('public','amenity=townhall','amenity=public_building','amenity=community_centre','amenity=library','amenity=courthouse','amenity=social_facility','office=government'); add('police','amenity=police'); add('post','amenity=post_office'); add('fire','amenity=fire_station'); add('hospital','amenity=hospital'); add('fuel','amenity=fuel'); add('museum','tourism=museum')
B={'retail':'gift','commercial':'service','supermarket':'super','office':'service','hotel':'hotel','church':'church','school':'school','public':'public','fire_station':'fire','hospital':'hospital'}
def cat(t):
    if t.get('amenity')=='place_of_worship': return 'church' if t.get('religion')=='christian' else None
    for k in('shop','amenity','tourism','craft','healthcare','office'):
        c=M.get(f'{k}={t[k]}') if k in t else None
        if c: return c
    return B.get(t.get('building'))
def ring(e):
    if e['type']=='way': return [xy(p) for p in e.get('geometry',[])]
    o=[m for m in e.get('members',[]) if m.get('role')=='outer' and m.get('geometry')]; return [xy(p) for p in max(o,key=lambda m:len(m['geometry']))['geometry']] if o else []
f=lambda r:' '.join(f'{a:.1f} {b:.1f}' for a,b in r); inside=lambda x,z:-560<x<2200 and -1000<z<1180
out=[];n=collections.Counter()
for e in d:
    t=e.get('tags',{}); lv=t.get('building:levels','0').split('.')[0].split(';')[0]; lv=lv if lv.isdigit() else '0'
    if t.get('disused') or any(k.startswith(('disused:','abandoned:','was:')) for k in t): continue
    c=cat(t)
    if e['type']=='node':
        x,z=xy(e)
        if not inside(x,z): continue
        if t.get('amenity')=='post_box': out.append(f'O postbox {x:.1f} {z:.1f}')
        elif t.get('amenity')=='vending_machine' and t.get('vending','drinks').startswith('drink'): out.append(f'O vending {x:.1f} {z:.1f}')
        elif c: out.append(f'P {c} {x:.1f} {z:.1f}'); n[c]+=1
    else:
        r=ring(e)
        if len(r)<4 or not inside(*r[0]): continue
        if c: out.append(f"{'B' if 'building' in t else 'A'} {c} {lv} {f(r)}"); n[c]+=1
        elif 'building' in t and lv!='0': out.append(f'L - {lv} {f(r)}')
        if e['type']=='way' and 'highway' in t: pass
main={'小町通り':'komachi','御成通り':'onari','若宮大路':'wakamiya'}
for e in d:
    t=e.get('tags',{})
    if e['type']=='way' and t.get('highway') in('primary','secondary','tertiary','residential','unclassified','pedestrian','trunk','living_street','service','footway'):
        r=[xy(p) for p in e['geometry']]
        if any(inside(*p) for p in r): out.append(f"S {main.get(t.get('name'),'way' if t['highway']!='footway' else 'path')} {f(r)}")
open(sys.argv[2],'w').write('# kinds of shops and public buildings, streets. (c) OpenStreetMap contributors, ODbL. Made by Tools~/shops.py; x east, z north, metres from the Great Buddha\n'+'\n'.join(out)+'\n'); print(len(out),n)
