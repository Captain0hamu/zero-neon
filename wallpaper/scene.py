from studio import *
from television import bezel,inlay

sm=1672/1280
lg=1536/1152
def colorize(c,scale,bias):
    return byte(c.astype(np.float32)*np.array(scale,np.float32)+np.array(bias,np.float32))
def detail(c,f=1.0,rad=3):
    return cv.addWeighted(c,1+f,cv.GaussianBlur(c,(0,0),rad),-f,0)
def feline(c,a):
    return colorize(detail(c,1.04,4),[1.28,1.15,1.24],[-13,-17,-6])
def silver(c,a):
    return colorize(detail(c,1.18,4),[1.40,1.41,1.64],[-12,-15,-9])
def ship(c,a):
    return colorize(detail(c,1.0,4),[1.26,1.29,1.29],[-21,-16,-30])
def extract():
    global cat,alien,head,ufo,cow,hand,shade
    cat=cut(src2,[(0,448),(31,457),(112,479),(222,501),(255,497),(309,443),
       (354,410),(365,380),(383,345),(394,311),(410,300),(426,225),(440,203),
       (465,203),(511,246),(550,263),(629,277),(699,304),(757,293),(801,296),
       (764,352),(783,382),(782,413),(795,442),(778,479),(743,517),(704,527),
       (644,554),(641,599),(637,654),(607,720),(0,720)],(560,389),unit=sm,feather=3.0,grade=feline)
    cig=cut(src2,[(612,476),(640,478),(701,516),(748,545),(753,559),(745,567),
      (732,567),(642,498)],(560,389),unit=sm,feather=1.5,grade=feline)
    cat.cig=cig
    shade=cut(src2,[(390,338),(397,316),(411,305),(437,297),(481,300),(538,311),(580,327),
      (601,336),(616,336),(634,339),(651,338),(682,338),(719,342),(746,353),(773,375),
      (785,402),(782,416),(754,420),(708,417),(663,405),(639,388),(626,362),(619,353),
      (608,350),(597,352),(581,362),(557,373),(531,378),(485,374),(438,362),(419,350),(409,332)],(586,347),unit=sm,feather=1.4,grade=feline)
    # Reflect the clean lens across the nose bridge to remove the cat's whiskers.
    px=shade.anchor+xy(24,-4)*sm
    h,w=shade.im.shape[:2]
    w+=80
    y,x=np.indices((h,w),np.float32)
    local=rot(-8)@np.stack([x.ravel()-px[0],y.ravel()-px[1]])
    local[0]=-np.abs(local[0])
    u,v=(rot(8)@local).reshape((2,h,w))
    shade.im=cv.remap(shade.im,u+px[0],v+px[1],cv.INTER_CUBIC)
    shade.anchor=px
    # Head, peace sign and arm of the alien can nod independently.
    aimg=cv.resize(src2,None,fx=2,fy=2,interpolation=cv.INTER_CUBIC)[908:1760,2432:3252]
    alien=cut(aimg,[(65,726),(81,562),(110,453),(140,397),(192,351),(261,317),(292,263),
       (366,293),(349,378),(455,403),(499,435),(570,472),(638,475),(700,459),
       (801,512),(816,566),(787,614),(681,680),(618,747),(450,800),(318,824),(172,798)],
       (438,645),feather=6,grade=silver)
    head=cut(aimg,[(225,131),(265,82),(340,48),(398,42),(470,60),(522,96),(549,155),
        (543,202),(521,236),(473,268),(422,308),(378,336),(340,332),(287,283),
        (240,215)],(341,298),feather=6,curved=True,grade=silver)
    hand=cut(aimg,[(614,545),(647,473),(640,365),(608,303),(597,231),(570,178),
       (592,157),(611,176),(639,257),(662,275),(678,241),(684,169),(697,147),(712,164),
       (702,263),(724,293),(749,309),(745,341),(716,398),(721,475),(737,542),(702,583),(655,580)],
       (670,546),feather=5,grade=silver)
    ufo=cut(src3,[(720,73),(741,59),(772,52),(787,36),(802,26),(825,20),(848,23),
       (872,33),(906,39),(919,48),(911,58),(882,68),(847,76),(804,83),(763,87),
       (733,85)],(824,69),unit=lg,curved=True,feather=1,grade=ship)
    cow=cut(src3,[(832,137),(839,134),(843,130),(842,126),(847,130),(856,131),
       (864,134),(892,138),(904,141),(902,151),(904,162),(902,168),(899,166),
       (899,154),(894,151),(892,156),(891,164),(890,167),(887,165),(887,157),
       (877,157),(871,154),(866,156),(866,161),(864,164),(862,162),(861,155),
       (855,155),(855,163),(851,165),(851,153),(847,150),(845,142),(840,138),
       (833,139)],(869,148),unit=lg,feather=.5,grade=ship)
extract()

def ghostface(dst):
    # Photographic double exposure, tinted by the clouds.
    gh=src1[:620].copy()
    y,x=np.mgrid[:620,:1280]
    alpha=(gh[:,:,3]/255)*ramp(y,615,415)*ramp(y,0,45)*ramp(np.abs(x-640),640,445)
    value=cv.cvtColor(gh,cv.COLOR_RGBA2GRAY).astype(np.float32)
    value=(value-112)*1.35
    image=byte(value[...,None]*[1,.84,.92]+[149,109,195])
    sp=Sprite(premul(image,byte(122*alpha)),(640,291))
    sp.draw(dst,(972,90),a=6,k=.715)

def background():
    rng=np.random.default_rng(5706)
    def noise(w,h):
        return cv.resize(rng.standard_normal((h,w),dtype=np.float32),(WW,HH),interpolation=cv.INTER_CUBIC)
    y,x=np.indices((HH,WW),np.float32)/S
    sunset=(884,343)
    u=x-sunset[0];v=y-sunset[1]
    def gradient(pts,cols,t):
        return np.dstack([np.interp(t,pts,cs) for cs in zip(*cols)]).astype(np.float32)
    cloudfield=noise(9,12)*.6+noise(24,44)*.37+noise(54,116)*.21+noise(109,269)*.105+noise(250,498)*.057
    clouds=cloudfield*9+noise(4,4)*6
    base=gradient([0,95,214,288,345,405,458,575],
       [[46,37,103],[86,63,141],[145,91,176],[204,111,164],[252,152,139],[255,141,101],[125,66,106],[40,25,62]],y+clouds)
    light=np.exp(-((u/260)**2+(v/103)**2))
    base+=light[...,None]*np.array([30,57,4],np.float32)
    base+=((cloudfield+noise(11,26)*.4)*(7+5*ramp(y,100,300)))[...,None]
    base+=noise(64,720)[...,None]*1.4
    # The sunset and its reflection from the supplied photograph.
    field=cv.remap(src2,((u*.84+940)*sm).astype('float32'),((v*.99+311)*sm).astype('float32'),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    border=ramp(u,-167,-87)*ramp(u,344,221)*ramp(v,-104,-38)*ramp(v,56,21)
    base=mix(base,colorize(field,[1.10,.97,1.08],[1,0,1]),border[...,None]*.88)
    base+=np.exp(-((u/131)**2+(v/58)**2))[...,None]*np.array([20,17,2],np.float32)
    # Silhouettes and lake.
    ridge=401+noise(10,1)*8+noise(31,1)*3.2+noise(165,1)*1.7+noise(540,1)*.62
    ridge+=light*5
    base=mix(base,np.array([73,45,89])+light[...,None]*[87,24,1]+cloudfield[...,None]*3,ramp(y-ridge,0,2)[...,None])
    ridge2=421+noise(13,1)*7+noise(44,1)*2+noise(455,1)*.8
    base=mix(base,np.array([46,36,71])+light[...,None]*[55,8,5]+cloudfield[...,None]*3,ramp(y-ridge2,0,1)[...,None])
    reflection=noise(120,750)*.32+noise(230,900)*.19+noise(32,300)*.28
    lakeglow=np.exp(-((u+reflection*20)/(57+reflection*21))**2)
    water=np.array([134,74,132])+reflection[...,None]*16+light[...,None]*[130,80,0]+lakeglow[...,None]*[138,135,45]
    base=mix(base,water,ramp(y,441,443)[...,None])
    out=byte(base)
    for i in range(370):
        sx=rng.uniform(0,WW);sy=rng.uniform(0,345*S)
        br=rng.uniform(0,1)**2*ramp(sy/S,345,115)
        if br<.055:continue
        twinkle.draw(out,(sx/S,sy/S),0,rng.uniform(.04,.20),opacity=.93*br,add=True)
    ghostface(out)
    # The skyline monster from the second collage
    dinosaur=cut(src3,[(983,248),(985,242),(995,236),(1005,232),(1014,227),
        (1023,226),(1037,232),(1043,232),(1050,239),(1058,239),(1063,248),
        (1069,245),(1071,254),(1079,251),(1086,260),(1092,255),(1089,264),
        (1097,261),(1101,271),(1110,266),(1113,275),(1123,271),(1117,282),
        (1129,278),(1136,286),(1148,282),(1146,297),(1152,297),(1152,422),
        (1092,418),(1037,394),(1017,378),(1014,348),(1024,343),(1029,326),
        (1024,303),(1017,287),(1009,270),(998,267),(986,267),(984,263),(1004,255),
        (1008,249),(1002,248),(993,248)],(1008,251),unit=lg,feather=1.1)
    dinosaur.draw(out,(1110,251),a=-3,k=1.28,opacity=.94)
    # Use lit apartment blocks, tiled with changes in height, perspective and exposure.
    texture=src3[661:776,334:509]
    def building(left,top,width,height,z,lean=0):
        l=round(left*S);t=round(top*S);w=round(width*S);h=round(height*S)
        b=np.empty((h,w,3),np.uint8)
        unitw=round((125 if z==0 else 73)*S);unith=round(unitw*.68)
        til=resize(texture,unitw,unith)
        til=np.tile(til,(h//unith+2,w//unitw+2,1))
        off=rng.integers(0,unitw//2);tile=til[:h,off:off+w]
        color=(32,24,61) if z==0 else (64,45,92)
        b[:]=colorize(tile,([.69,.55,.78] if z==0 else [.57,.44,.61]),([-15,-8,-7] if z==0 else [15,11,16]))
        b=byte(b.astype('float32')*rng.uniform(.71,1.08))
        b=byte(b.astype('float32')*(1-np.linspace(0,.55,h)[...,None,None]))
        led=rng.integers(1,4)
        for i in range(led):
            u=int(rng.uniform(.08,.83)*w)
            v=int(rng.uniform(3,12)*S)
            cv.rectangle(out,(l+u,t-v),(l+u+w//8,t+4),color,-1)
            if rng.uniform()<.6:
                n=int(rng.uniform(3,25)*S)
                cv.line(out,(l+u+5,t-v),(l+u+5,t-v-n),color,2,cv.LINE_AA)
                if n>18:cv.circle(out,(l+u+5,t-v-n),1,(255,92,139),-1,cv.LINE_AA)
        cv.rectangle(b,(0,0),(w,3),color,-1)
        cv.line(b,(0,7),(w,7),(123,84,120),1)
        l0=max(l,0);w0=min(l+w,WW)-l0
        if w0>0:out[t:t+h,l0:l0+w0]=b[:,l0-l:l0-l+w0]
    px=-40
    while px<W:
        width=int(rng.integers(45,121));top=rng.integers(380,453)
        if px+width>727 and px<1015:top=rng.integers(484,523)
        building(px,top,width,551-top,1);px+=width-2
    for x0,y0,w0 in [(-42,333,171),(112,366,145),(240,420,119),(353,441,106),
          (447,482,103),(532,465,151),(658,499,108),(740,520,213),(939,502,134),
          (1009,437,106),(1098,401,147),(1229,363,84)]:
        building(x0,y0,w0,566-y0,0)
    # Neon screen and guard rail.
    bezel(out)
    inlay(out,0)
    rail=(42,31,65)
    cv.line(out,(0,int(535*S)),(WW,int(535*S)),rail,round(3*S),cv.LINE_AA)
    for x0 in range(0,1300,75):cv.line(out,(int(x0*S),int(535*S)),(int(x0*S),int(569*S)),rail,3,cv.LINE_AA)
    cv.rectangle(out,(0,int(557*S)),(WW,int(571*S)),(28,20,52),-1)
    cv.line(out,(0,int(557*S)),(WW,int(557*S)),(162,96,134),2)
    # Reflected neon on the wet roof
    sky=out.copy()
    hh=round(570*S)
    floor=y[hh:]-570; fx=x[hh:];rn=reflection[hh:]
    rv=cv.remap(cv.GaussianBlur(sky,(0,0),4),((fx+rn*18)*S).astype('float32'),
        ((475-floor*.87+rn*48)*S).astype('float32'),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    layers=noise(43,470)[hh:]*.32+noise(975,840)[hh:]*.16+noise(160,566)[hh:]*.28+noise(15,80)[hh:]*.27
    blaze=np.exp(-((fx-887+layers*80)/164)**2)
    neon=np.exp(-((fx-155+layers*50)/180)**2)
    lights=blaze[...,None]*[107,63,14]+neon[...,None]*[64,18,70]
    sidewalk=np.array([29,21,53])+rv*(.28+layers[...,None]*.15)+lights*(.46+layers[...,None]*.27)+layers[...,None]*13
    sidewalk*=.78+.27*np.exp(-floor[...,None]/55)
    out[hh:]=byte(sidewalk)
    for i in range(-5,6):
        cv.line(out,(int((640+i*120)*S),hh),(int((640+i*260)*S),HH),(39,28,60),2,cv.LINE_AA)
    for i in [573,584,602,632,681]:
        cv.line(out,(0,int(i*S)),(WW,int(i*S)),(36,26,56),2,cv.LINE_AA)
    out=cv.GaussianBlur(out,(5,5),.73)
    grain=rng.standard_normal(out.shape[:2],dtype='float32')*3.9
    vignette=np.clip((x-640)**2/820**2+(y-352)**2/535**2,0,1)
    return byte((out.astype(np.float32)+grain[...,None])*(1.02-.18*vignette[...,None]))

def makebeam():
    y,x=np.ogrid[:512,-320:321]
    p=y/512
    edges=np.exp(-((np.abs(x)/(58+p*211))**4))
    beam=ramp(p,1,.64)*edges*(.66-.32*p)*(.97+.04*np.cos(53*x/(100+p*260)))
    return Sprite(byte(beam[...,None]*[151,134,94]),(320,0),2)
beam=makebeam()
lamp=radiant(63,[255,192,125],1.8)
fire=radiant(25,[236,81,20],2)
flash=radiant(68,[216,36,186],1.45)
def skyshow(out,b,period=20,drive=0):
    inlay(out,b,period,drive)
    wave=2*b*pi/period
    for i,(x,y) in enumerate([(70,253),(405,63),(771,133),(346,186),(600,52),(1202,83),(483,238),(59,68),(749,294),(375,342),(829,44)]):
        a=(.5+.5*sin(wave*(6+i%4)+i*9))**5
        twinkle.draw(out,(x,y),a=8*sin(wave*4),k=.18+.52*a,opacity=.22+.60*a,add=True)
    angle=-11+8*sin(wave*2)
    center=xy(218+62*sin(wave)+16*cos(wave*3),96+20*cos(2*wave)+8*cos(wave*5))
    beam.draw(out,center,a=angle,k=1.06,ky=1.16,opacity=.98,add=True)
    ufo.draw(out,center,a=4+6*sin(wave*2),k=1.26)
    lamp.draw(out,center,k=1.55,ky=.85,opacity=.55+.15*cos(b*pi),add=True)
    twinkle.draw(out,center,angle,1.1,opacity=.8,add=True)
    loc=center+rot(angle)@xy(sin(3*wave)*22,138+48*cos(3*wave)+8*sin(wave*7))
    cow.draw(out,loc,a=8+18*sin(wave*3+1),k=1.43+.13*cos(3*wave))
    # Pink light like the cutout from the second reference.
    power=sum(ramp(b,t,t+.34)*ramp(b,t+2.86,t+2.55) for t in ([-1.25,6,12,18.75] if period==20 else [-1.25,2.75,6.75]))
    if power>0:
        y0=int(180*S);y1=int(511*S);x0=int(335*S);x1=int(1181*S)
        end=xy(370,455+36*sin(2*wave))
        cutout=out[y0:y1,x0:x1]
        p=tuple(pts(xy(1110,251)*S-[x0,y0]));q=tuple(pts(end*S-[x0,y0]))
        line=np.zeros(cutout.shape[:2],np.uint8)
        cv.line(line,p,q,255,4,cv.LINE_AA)
        large=cv.GaussianBlur(resize(line,line.shape[1]//5,line.shape[0]//5),(0,0),2.5)
        hot=cv.GaussianBlur(line,(0,0),1.4)
        core=cv.GaussianBlur(line,(0,0),5.0)
        glow=resize(large,line.shape[1],line.shape[0])
        cutout[:]=byte(cutout+power*(hot[...,None]*[.46,.64,.37]+core[...,None]*[.97,.09,.94]+glow[...,None]*[1.38,.0,.98]))
        flash.draw(out,(1110,251),k=.61,opacity=power*.75,add=True)
        twinkle.draw(out,(1110,251),k=.57,opacity=power,add=True)
        flash.draw(out,end,k=1.6,opacity=power*.8,add=True)
        twinkle.draw(out,end,a=18*b,k=1.45+.37*cos(2*pi*b),opacity=power,add=True)

def crowd(out,b,period=20):
    # Lower left: selfie cat with a wobbling paw and a curl of smoke.
    wave=2*b*pi/period
    roll=4*sin(b*pi-.6)+3*sin(2*wave)-1.2
    k=.675+.015*cos(4*wave)
    p=xy(210+11*sin(3*wave)+7*sin(b*pi),520+6*cos(2*pi*b)+14*cos(2*wave))
    cat.draw(out,p,roll,k)
    cat.cig.draw(out,p,roll,k)
    tip=p+rot(roll)@xy(184,168)*k
    fire.draw(out,tip,k=.87,opacity=.74+.23*cos(b*pi),add=True)
    glint=(.5+.5*cos(wave*4))**12
    twinkle.draw(out,p+rot(roll)@xy(-109,-75)*k,a=12,k=1.05,opacity=.81*glint,add=True)
    steam=np.zeros((244,132,3),np.uint8)
    u=np.linspace(0,1,65)
    x=66+13*np.sin(u*10-3*wave)*u+22*np.sin(u*6-5*wave)*u
    y=239-u*232
    for i in range(64):
        a=1-u[i]
        cv.line(steam,(round(x[i]),round(y[i])),(round(x[i+1]),round(y[i+1])),
                tuple(int(j*a) for j in (44,46,55)),round(4+18*u[i]),cv.LINE_AA)
    put(out,cv.GaussianBlur(steam,(0,0),5.1),round(tip[0]*S-66),round(tip[1]*S-241),add=True)
    # Lower right: a nod and a moving peace sign.
    off=xy(1102+7*sin(3*wave),656+5*cos(b*2*pi+.6)+6*sin(wave*4))
    scale=.418
    tilt=2*sin(b*pi)
    alien.draw(out,off,tilt,scale)
    head.draw(out,off+rot(tilt)@xy(-97,-347)*scale,tilt+9*sin(b*pi-.32)+3*sin(wave*4),scale*1.04)
    hand.draw(out,off+rot(tilt)@xy(232,-99)*scale,tilt+7*sin(b*pi+1),scale)
    twinkle.draw(out,off+rot(tilt)@xy(-143,-472)*scale,k=.36,opacity=.44*glint,add=True)

if __name__=='__main__':
    bg=background()
    np.save('bg.npy',bg)
    skyshow(bg,0)
    crowd(bg,0)
    write('layout.jpg',resize(bg,1280,720))
