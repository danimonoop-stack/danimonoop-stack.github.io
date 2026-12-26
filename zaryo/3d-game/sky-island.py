# 하늘섬 게임 장면 · 전부 코드로 만든 3D (Blender 5.x, 5.3.1에서 확인)
# 만든 사람: 단 @danimonoo · 코드는 클로드가 썼어요
#
# 쓰는 법
#   1) 블렌더에서 File > New > General 로 새 파일을 열어요. (이 코드는 지금 열린 장면의 물체를 비우고 시작해요)
#   2) 위쪽 Scripting 탭 > New > 이 코드를 전부 붙여 넣고 ▶ 버튼
#   3) F12 를 누르면 사진 한 장이 나와요. 영상은 Render > Render Animation
#
# 여기 숫자만 바꿔도 느낌이 달라져요
SEED = 7                    # 나무·돌 놓이는 자리. 숫자를 바꾸면 다른 섬이 돼요
FOG  = (.030, .105, .170)   # 먼 곳에 끼는 안개 색 (빨강, 초록, 파랑)
LENS = 30                   # 렌즈 mm. 작을수록 넓게, 클수록 가깝게
SIZE = (1080, 1920)         # 세로 영상 크기
PCT  = 100                  # 빠르게 볼 땐 50

import bpy, math, random
from mathutils import Vector, noise
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
S=bpy.context.scene; COL=S.collection; R=random.Random(SEED)
# ---------- 재질: 색 + 거리 안개 ----------
def mat(name,c,rough=.8,emit=0,metal=0,fog=True,vary=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; o=n['Material Output']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=emit
    if vary:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=.9; h=n.new('ShaderNodeHueSaturation'); h.inputs['Color'].default_value=(*c,1); r=n.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=1-vary; r.inputs['To Max'].default_value=1+vary
        g=n.new('ShaderNodeNewGeometry'); l.new(g.outputs['Position'],t.inputs['Vector']); l.new(t.outputs[0],r.inputs['Value']); l.new(r.outputs[0],h.inputs['Value']); l.new(h.outputs[0],b.inputs['Base Color'])
    if fog:
        cd=n.new('ShaderNodeCameraData'); r=n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=26; r.inputs['From Max'].default_value=150; r.inputs['To Max'].default_value=.86
        e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*FOG,1); mx=n.new('ShaderNodeMixShader'); l.new(cd.outputs['View Distance'],r.inputs['Value']); l.new(r.outputs[0],mx.inputs[0]); l.new(b.outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],o.inputs[0])
    return m
GRASS=mat('잔디',(.018,.075,.080),.6,vary=.4); GRASS2=mat('잔디밝음',(.05,.55,.45),emit=.35); ROCK=mat('바위',(.050,.055,.095),.55,vary=.5); DIRT=mat('흙길',(.10,.13,.20),.35,metal=.6); LEAF=[mat('잎1',(.015,.15,.16),.5,vary=.3),mat('잎2',(.02,.23,.21),.5,vary=.3),mat('잎3',(.17,.07,.42),.5,vary=.3),mat('잎4',(.08,.10,.42),.5,vary=.3)]
WOOD=mat('나무',(.06,.07,.12),.4,metal=.5); WALL=mat('벽',(.16,.19,.28),.4,metal=.3); ROOF=mat('지붕',(.045,.05,.10),.3,metal=.6); GLOW=mat('창문빛',(1,.42,.10),emit=2.6); MINT=mat('민트수정',(.02,.85,.58),.1,emit=1.25); LINE=mat('민트선',(.02,.90,.60),.3,emit=1.7); VIO=mat('보라선',(.34,.12,1),.3,emit=2.0); WATER=mat('폭포',(.02,.42,.52),.2,emit=.42); CLOUD=mat('구름',(.05,.10,.20),1,emit=.05); FUR=mat('사슴털',(.42,.47,.58),.28,metal=.75); CREAM=mat('사슴배',(.02,.90,.60),emit=1.5); RED=mat('빨간뿔',(1,.02,.03),.4,emit=.9); DARK=mat('검정',(.02,.02,.03),.3); STONE=mat('돌',(.12,.14,.22),.4,metal=.3,vary=.25); STAR=mat('별',(.75,.95,1),emit=6,fog=False); GRID=mat('격자',(.03,.75,.62),emit=1.3)
def obj(name,v,f,m,loc=(0,0,0),rot=(0,0,0),sc=(1,1,1),smooth=False,mi=None):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update()
    for q in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(q)
    if mi:
        for p,i in zip(me.polygons,mi): p.material_index=i
    if smooth: me.shade_smooth()
    o=bpy.data.objects.new(name,me); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=sc; return o
def cyl(name,r0,r1,h,n,m,loc,rot=(0,0,0),jit=0,**k):
    v=[(math.cos(2*math.pi*i/n)*r*(1+R.uniform(-jit,jit)),math.sin(2*math.pi*i/n)*r*(1+R.uniform(-jit,jit)),z) for r,z in ((r0,0),(r1,h)) for i in range(n)]
    return obj(name,v,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,loc,rot,**k)
def box(name,s,m,loc,rot=(0,0,0)):
    x,y,z=[q/2 for q in s]; return obj(name,[(a,b,c) for a in(-x,x) for b in(-y,y) for c in(-z,z)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,loc,rot)
def ball(name,r,m,loc,sc=(1,1,1),sub=2,smooth=True):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r,location=loc); o=bpy.context.object; o.name=name; o.scale=sc; o.data.materials.append(m)
    if smooth: o.data.shade_smooth()
    return o
# ---------- 섬: 윗면 잔디, 아래로 좁아지는 바위 ----------
ISL=[]
def top(x,y,c,r):
    d=min(1,math.hypot(x-c[0],y-c[1])/r); return c[2]+.55*noise.noise(Vector((x*.22,y*.22,c[0])))*(1-d*d)*min(1.6,r/6)
def island(c,r,depth,n=40):
    v=[];f=[];mi=[]; se=R.random()*99; rings=[.0001,.2,.4,.6,.78,.92,1.0]
    edge=[1+.20*noise.noise(Vector((math.cos(a)*1.4,math.sin(a)*1.4,se)))+R.uniform(-.03,.03) for a in [2*math.pi*i/n for i in range(n)]]
    for q in rings:
        for i in range(n):
            a=2*math.pi*i/n; x=c[0]+math.cos(a)*r*q*edge[i]; y=c[1]+math.sin(a)*r*q*edge[i]; v.append((x,y,top(x,y,c,r)-(0.12 if q==1 else 0)))
    prof=[(1.03,-.05),(.97,-.12),(.80,-.27),(.62,-.46),(.40,-.68),(.18,-.9),(.03,-1)]
    for k,(q,z) in enumerate(prof):
        for i in range(n):
            a=2*math.pi*i/n; j=1+(.26 if 1<k else .05)*noise.noise(Vector((math.cos(a)*2.6,math.sin(a)*2.6,k*.8+se))); v.append((c[0]+math.cos(a)*r*q*edge[i]*j,c[1]+math.sin(a)*r*q*edge[i]*j,c[2]+depth*z*(1+.22*noise.noise(Vector((a*2,k,se))))))
    m=len(rings)+len(prof)
    for k in range(m-1):
        for i in range(n): f.append((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)[::-1]); mi.append(0 if k<len(rings) else 1)
    ISL.append((c,r)); cu=bpy.data.curves.new('섬선','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.045*max(1,c[1]/22); sp=cu.splines.new('POLY'); sp.points.add(n-1); sp.use_cyclic_u=True
    for i in range(n): q=v[6*n+i]; sp.points[i].co=(c[0]+(q[0]-c[0])*1.015,c[1]+(q[1]-c[1])*1.015,q[2]+.03,1)
    cu.materials.append(LINE if len(ISL)%3 else VIO); COL.objects.link(bpy.data.objects.new('섬선',cu))
    return obj('섬',v,f,[GRASS,ROCK],mi=mi)
def tree(x,y,z,s,m):
    cyl('줄기',.13*s,.10*s,.7*s,6,WOOD,(x,y,z-.1))
    for k in range(4): cyl('잎',(.95-.2*k)*s,.05*s if k==3 else .28*s,.85*s,9,m,(x,y,z+(.45+.52*k)*s),(0,0,R.random()*6),jit=.09)
def crystal(x,y,z,s):
    for k in range(5):
        a=R.random()*6.3; h=s*R.uniform(.6,1.5)*(1.5 if k==0 else .8); rot=(R.uniform(-.4,.4)*(k>0),R.uniform(-.4,.4)*(k>0),a); q=(x+math.cos(a)*.3*s*(k>0),y+math.sin(a)*.3*s*(k>0),z-.1); r=.20*s
        v=[(math.cos(i*math.pi/3)*r*w,math.sin(i*math.pi/3)*r*w,t*h) for w,t in ((.7,0),(1,.7)) for i in range(6)]+[(0,0,h)]
        obj('수정',v,[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)]+[(6+i,6+(i+1)%6,12) for i in range(6)],MINT,q,rot)
    p=bpy.data.lights.new('민트빛','POINT'); p.color=(.2,1,.8); p.energy=90*s*s; p.shadow_soft_size=.5; o=bpy.data.objects.new('민트빛',p); o.location=(x,y,z+s*1.2); COL.objects.link(o)
def cabin(x,y,z,rz,s=1):
    e=bpy.data.objects.new('집',None); COL.objects.link(e); P=[box('벽',(2.6,2.2,1.7),WALL,(0,0,.85)),box('굴뚝',(.35,.35,1.1),STONE,(.8,.3,2.75)),box('문',(.6,.08,1.1),WOOD,(0,-1.12,.55)),box('창',(.5,.08,.5),GLOW,(-.8,-1.12,1.0)),box('창',(.5,.08,.5),GLOW,(.8,-1.12,1.0)),box('창',(.08,.6,.5),GLOW,(-1.32,0,1.0)),box('창',(.08,.6,.5),GLOW,(1.32,0,1.0))]
    P.append(obj('박공',[(-1.3,-1.1,1.7),(1.3,-1.1,1.7),(0,-1.1,2.9),(-1.3,1.1,1.7),(1.3,1.1,1.7),(0,1.1,2.9)],[(0,1,2),(3,5,4),(0,2,5,3),(1,4,5,2)],WALL))
    for g in (-1,1): P.append(box('지붕',(2.1,2.8,.16),ROOF,(g*.76,0,2.35),(0,g*.745,0)))
    P.append(box('창',(.4,.06,.4),GLOW,(0,-1.13,2.15)))
    for k in (-1.25,1.25): P.append(box('기둥',(.14,.14,1.75),WOOD,(k,-1.12,.86)))
    for p in P: p.parent=e
    e.location=(x,y,z); e.rotation_euler=(0,0,rz); e.scale=(s,s,s)
    p=bpy.data.lights.new('집빛','POINT'); p.color=(1,.6,.25); p.energy=160*s*s; o=bpy.data.objects.new('집빛',p); o.parent=e; o.location=(0,-2.2,1.2); COL.objects.link(o)
def bridge(a,b,sag=1.0):
    a,b=Vector(a),Vector(b); d=b-a; n=int(d.length/.42); rz=math.atan2(d.y,d.x); s=Vector((-d.y,d.x,0)).normalized(); P=[]
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t); p.z-=sag*4*t*(1-t); P.append(p); box('판자',(.32,1.3,.09),WOOD,p,(R.uniform(-.05,.05),-math.atan2(d.z-sag*4*(1-2*t),d.length),rz))
    for g in (-1,1):
        cu=bpy.data.curves.new('밧줄','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.045; sp=cu.splines.new('POLY'); sp.points.add(n)
        for i,p in enumerate(P): q=p+s*g*.66+Vector((0,0,.75)); sp.points[i].co=(*q,1)
        cu.materials.append(DIRT); COL.objects.link(bpy.data.objects.new('밧줄',cu))
        for i in range(0,n+1,3): cyl('밧줄기둥',.035,.035,.8,5,WOOD,P[i]+s*g*.66)
def fall(x,y,z,rz,w,h):
    v=[];n=26
    for i in range(n+1):
        t=i/n; out=.35+1.3*min(1,t*6)**.5+.4*t
        for k in range(7): u=(k/6-.5)*w*(1+.5*t); v.append((u,-out-.10*math.sin(k*2.1+i*.9),-h*t*t if t>.06 else .06))
    o=obj('폭포',v,[(i*7+k,i*7+k+1,(i+1)*7+k+1,(i+1)*7+k) for i in range(n) for k in range(6)],WATER,(x,y,z),(0,0,rz),smooth=True); return o
def cloud(x,y,z,s):
    for k in range(9): ball('구름',s*R.uniform(.45,1),CLOUD,(x+R.uniform(-1.7,1.7)*s,y+R.uniform(-.8,.8)*s,z+R.uniform(-.1,.35)*s),(1.25,1,.62),2)
# ---------- 배치: 모양과 위치를 숫자로 ----------
main=(0,0,0); island(main,7.5,8); island((-8.6,17,4.4),5.2,8); island((9.6,20,7.2),6.0,10); island((1.5,40,13),9.5,15)
for c,r,d in (((-27,58,17),6,10),((25,64,23),7,12),((-15,88,33),9,14),((38,98,15),9,14),((-46,100,9),10,16),((9,120,45),8,12)): island(c,r,d,26)
g=lambda x,y,i=0:top(x,y,*ISL[i])
cabin(-9.2,18.2,g(-9.2,18.2,1),.45,1.15); cabin(10.6,21.5,g(10.6,21.5,2),-.55,1.25); cabin(-1.5,41,g(-1.5,41,3),.2,1.5)
# 가운데 성 탑
for x,y,r,h in ((3.8,44,1.5,8.5),(6.4,42.5,1.1,6),(1.8,46.5,1.2,11)):
    z=13.; cyl('탑',r*1.1,r*.92,h,10,STONE,(x,y,z)); cyl('탑띠',r*1.15,r*1.2,.5,10,WALL,(x,y,z+h)); cyl('첨탑',r*1.35,.03,r*2.7,10,ROOF,(x,y,z+h+.5))
    for k in range(3): box('창',(.32,.1,.7),GLOW,(x,y-r*1.0,z+h*(.35+.22*k)))
    for k in (.12,.55,.97): cyl('탑선',r*1.13,r*1.13,.12,10,LINE,(x,y,z+h*k))
    cyl('안테나',.05,.03,3.2,5,LINE,(x,y,z+h+.4+r*2.6))
for i,(c,r) in enumerate(ISL):
    N=[13,15,17,24][i] if i<4 else 9
    for _ in range(N):
        for _ in range(30):
            a=R.random()*6.3; q=r*R.uniform(.35,.88); x,y=c[0]+math.cos(a)*q,c[1]+math.sin(a)*q
            if i==0 and (abs(x)<2.4 or y<-3.5): continue
            if i==1 and math.hypot(x+8.8,y-16.6)<2.9: continue
            if i==2 and math.hypot(x-10.2,y-19.8)<3.2: continue
            if i==3 and abs(x-2)<6 and y<48: continue
            tree(x,y,top(x,y,c,r),R.uniform(.75,1.35)*(1.25 if i>2 else 1),R.choice(LEAF[:2] if R.random()<.62 else LEAF[2:])); break
for x,y,i,s in ((-3.3,-1.6,0,1.0),(4.3,1.2,0,1.25),(-5.6,14.4,1,1.1),(6.6,17.2,2,1.3),(13.6,18.6,2,.9),(-4.5,37,3,1.8),(8.5,37.5,3,1.7)): crystal(x,y,g(x,y,i),s)
for k in range(9):
    y=-6+k*1.35; x=.5*math.sin(k*.7); cyl('디딤돌',.62+R.uniform(-.1,.1),.55,.14,8,DIRT,(x,y,g(x,y)+.0),(0,0,R.random()),jit=.1)
for _ in range(170):
    i=R.choice((0,0,0,1,2)); c,r=ISL[i]; a=R.random()*6.3; q=r*math.sqrt(R.random())*.93; x,y=c[0]+math.cos(a)*q,c[1]+math.sin(a)*q
    if i==0 and abs(x)<1: continue
    cyl('풀',.05,.01,R.uniform(.25,.5),4,GRASS2,(x,y,top(x,y,c,r)-.03),(R.uniform(-.3,.3),R.uniform(-.3,.3),0))
for _ in range(16):
    i=R.choice((0,1,2)); c,r=ISL[i]; a=R.random()*6.3; q=r*.9; x,y=c[0]+math.cos(a)*q,c[1]+math.sin(a)*q; ball('돌',R.uniform(.2,.5),STONE,(x,y,top(x,y,c,r)),(1.2,1,.7),1,False)
bridge((-3.2,6.4,.05),(-6.6,12.9,4.35),.8); bridge((3.6,6.2,.05),(7.0,15.3,7.1),1.0); bridge((-5.6,21.4,4.4),(-1.8,31.6,12.9),1.2)
fall(12.6,15.1,7.0,.45,1.6,15); fall(-5.0,13.0,4.3,.75,1.1,12); fall(1.5,31.0,12.8,0,2.4,20)
# 민트 보석(게임 아이템)
GEM=[]
for k,(x,y,z) in enumerate([(-1.2,-1.0,1.5),(.3,1.6,1.6),(1.5,4.2,1.7),(-5,9.7,3.3),(5.3,10.7,4.7)]):
    r=.27; o=obj('보석',[(0,0,.42),(0,0,-.42)]+[(math.cos(i*math.pi/2)*r,math.sin(i*math.pi/2)*r,0) for i in range(4)],[(0,2+i,2+(i+1)%4) for i in range(4)]+[(1,2+(i+1)%4,2+i) for i in range(4)],MINT,(x,y,z)); GEM.append(o)
    o.keyframe_insert('rotation_euler',frame=1); o.rotation_euler=(0,0,math.pi*6); o.keyframe_insert('rotation_euler',frame=300)
# 주인공 사슴(빨간 뿔)
D=bpy.data.objects.new('사슴',None); COL.objects.link(D); P=[ball('몸',.62,FUR,(0,0,1.25),(.78,1.25,.80)),ball('엉덩이',.2,CREAM,(0,-.78,1.42),(.8,.6,1)),cyl('목',.27,.20,.85,8,FUR,(0,.55,1.45),(-.45,0,0)),ball('머리',.33,FUR,(0,1.02,2.32),(.85,1.15,.9)),ball('코',.17,CREAM,(0,1.38,2.22)),ball('코끝',.07,DARK,(0,1.54,2.27))]
for x in (-.27,.27):
    for y in (-.45,.48): P+=[cyl('다리',.085,.12,.95,7,FUR,(x,y,.05)),cyl('발',.10,.09,.16,7,DARK,(x,y,0))]
    s=1 if x>0 else -1; P.append(ball('귀',.17,FUR,(s*.36,.92,2.52),(1.3,.4,.6)))
    for a,b in (((s*.14,.95,2.58),(s*.42,.88,3.10)),((s*.42,.88,3.10),(s*.40,.85,3.55)),((s*.34,.9,2.95),(s*.70,.9,3.20)),((s*.42,.88,3.15),(s*.72,.86,3.48))):
        v=Vector(b)-Vector(a); o=cyl('뿔',.06,.04,v.length,6,RED,a); o.rotation_mode='QUATERNION'; o.rotation_quaternion=v.to_track_quat('Z','Y'); P.append(o)
for p in P: p.parent=D
D.location=(.1,-3.0,g(.1,-3)+.05); D.rotation_euler=(0,0,-.16); D.scale=(.82,)*3
for x,y,z,s in ((-13,8,-7,4),(12,6,-8,4.5),(0,22,-9,6),(-20,30,-6,7),(20,36,-5,7),(-8,55,-2,9),(26,66,4,9),(-34,74,3,11),(8,90,6,14),(-14,30,16,2.2),(17,42,25,2.6),(-24,72,40,5),(20,86,50,5),(-6,-5,-8,4),(7,-4,-9,4)): cloud(x,y,z,s)
# 로봇 사슴 빛 줄, 바닥 격자, 별
for y in (-.32,.12,.52): o=cyl('사슴선',.60,.60,.035,24,LINE,(0,y,1.25),(math.pi/2,0,0)); o.scale=(.80*(1-.25*y*y),.82*(1-.25*y*y),1); o.parent=D
for k in range(-14,15):
    box('격자선',(.09,150,.03),GRID,(k*6,62,-16)); box('격자선',(170,.09,.03),GRID,(0,62+k*5.4,-16))
for _ in range(260):
    a=R.uniform(-1.0,1.0); e=R.uniform(.16,1.0); q=230; ball('별',R.uniform(.12,.36),STAR,(math.sin(a)*math.cos(e)*q,math.cos(a)*math.cos(e)*q,math.sin(e)*q),(1,1,1),1,False)
# ---------- 빛·하늘 ----------
su=bpy.data.lights.new('노을해','SUN'); su.color=(.55,.75,1); su.energy=2.6; su.angle=.03; o=bpy.data.objects.new('노을해',su); o.rotation_euler=(math.radians(58),0,math.radians(-52)); COL.objects.link(o)
fi=bpy.data.lights.new('보라채움','SUN'); fi.color=(.45,.30,1); fi.energy=.75; fi.use_shadow=False; o=bpy.data.objects.new('보라채움',fi); o.rotation_euler=(math.radians(50),0,math.radians(60)); COL.objects.link(o)
w=bpy.data.worlds.new('하늘'); S.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); cr=n.new('ShaderNodeValToRGB'); l.new(tc.outputs['Generated'],sx.inputs[0]); l.new(sx.outputs['Z'],cr.inputs[0]); l.new(cr.outputs[0],n['Background'].inputs[0]); e=cr.color_ramp.elements
e[0].position=0; e[0].color=(.035,.17,.22,1); e[1].position=.75; e[1].color=(.003,.005,.022,1)
for p,c in ((.10,(.030,.13,.20,1)),(.26,(.028,.045,.15,1)),(.45,(.012,.014,.065,1))): q=e.new(p); q.color=c
ca=bpy.data.cameras.new('카메라'); ca.lens=LENS; ca.sensor_fit='VERTICAL'; ca.sensor_height=36; C=bpy.data.objects.new('카메라',ca); COL.objects.link(C); S.camera=C; ca.clip_end=400
T=bpy.data.objects.new('목표',None); COL.objects.link(T); T.location=(.6,18,6.3); k=C.constraints.new('TRACK_TO'); k.target=T; k.track_axis='TRACK_NEGATIVE_Z'; k.up_axis='UP_Y'
for f,p in ((1,(-2.6,-16,6.2)),(150,(1.6,-13.2,5.2))): C.location=p; C.keyframe_insert('location',frame=f)
S.frame_end=150; S.render.fps=30; S.render.resolution_x,S.render.resolution_y,S.render.resolution_percentage=SIZE[0],SIZE[1],PCT
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'
try: S.view_settings.look='AgX - Medium High Contrast'
except: pass

E0=[i.identifier for i in S.render.bl_rna.properties['engine'].enum_items]
S.render.engine='BLENDER_EEVEE' if 'BLENDER_EEVEE' in E0 else 'BLENDER_EEVEE_NEXT'; S.eevee.taa_render_samples=48; S.eevee.use_raytracing=True
S.frame_set(75); print('하늘섬 완성! F12를 눌러 보세요.')
