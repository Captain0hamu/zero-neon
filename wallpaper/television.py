from studio import *

# Perspective of the TV is fixed; only the picture inside the glass moves.
quad=np.float32([[-18,252],[191,290],[185,445],[-18,462]])
screenW,screenH=436,398
transform=cv.getPerspectiveTransform(np.float32([[0,0],[screenW,0],[screenW,screenH],[0,screenH]]),quad*S)
offset=int(241*S)
transform[1]-=offset*transform[2]
rect=(round(210*S),round(230*S))
yy,xx=np.indices((screenH,screenW),np.float32)
glass=cv.warpPerspective(np.full((screenH,screenW),255,np.uint8),transform,rect)
reflection=np.exp(-((xx+yy*.58-126)/66)**2)*.055
corners=((xx/screenW-.5)**2+(yy/screenH-.5)**2)
crt=1+reflection-.23*corners

def bezel(dest):
    center=quad.mean(axis=0)
    def panel(w,h,color):
        corners=center+(quad-center)*[w,h]
        cv.fillConvexPoly(dest,pts(corners*S),color,cv.LINE_AA)
    cv.line(dest,pts(xy(49,395)*S),pts(xy(49,523)*S),(28,17,51),round(12*S))
    panel(1.091,1.133,(32,23,56))
    panel(1.078,1.112,(70,51,87))
    panel(1.063,1.096,(26,17,48))
    panel(1.018,1.029,(81,46,108))
    panel(1.0,1.0,(166,94,196))
    cv.line(dest,pts(xy(-4,244)*S),pts(xy(200,281)*S),(94,73,124),2,cv.LINE_AA)
    cv.circle(dest,pts(xy(27,463)*S),2,(62,238,213),-1,cv.LINE_AA)
    for i in range(11):
        cv.circle(dest,pts(xy(41+i*4,462-i*.33)*S),1,(11,8,25),-1,cv.LINE_AA)

# Local landmarks in 3x coordinates of the supplied TV still.
original=src3[620:970,:353]
original=cv.addWeighted(original,1.69,cv.GaussianBlur(original,(0,0),2),-.69,0)
def patch():
    y,x=np.indices((724,760),np.float32)*2
    x-=330; y-=267
    x=np.where(x<6,12-x,x)
    x=np.where(x>858,1716-x,x)
    # Remove slanted frame and foreground paw in the source still.
    top=np.maximum(0,120+.211*x-y)
    x+=np.clip((x-415)/235,-.54,.18)*top
    x=np.maximum(5,x)
    y+=top*1.13
    w=ramp(x,535,639)*ramp(y,856-.21*x,930-.21*x)
    ty=np.where(y>920,920-(y-920)*.52,y)
    a=cv.remap(original,x/3,ty/3,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    left=cv.remap(original,np.abs(823-x)/3,ty/3,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    a=mix(a.astype(np.float32),left,w[...,None])
    return byte(a.astype(np.float32)*[1.16,1.1,1.1]+[-32,-43,-19])
girl=patch()

def inlay(out,b,period=20,drive=0):
    wave=2*pi*b/period
    beat=pi*b
    swing=sin(beat+.5)
    # Alternate bobs and slower tilts; hair trails the face.
    angle=radians(7.4*sin(beat-.41)+4*sin(2*wave)+2*drive*swing-3)
    scale=1+.04*cos(2*beat)+.04*sin(wave*2)
    u=((xx/screenW-.5)*1000-43*swing-13*sin(2*wave))/scale
    v=((yy/screenH-.5)*851-23*cos(2*beat-.6)-17*cos(wave*2))/scale
    x=cos(angle)*u+sin(angle)*v+413
    y=-sin(angle)*u+cos(angle)*v+485
    hair=ramp(np.abs(x-413),255,400)
    x+=hair*(21+3*drive)*np.sin(beat+.004*y)
    x+=ramp(y,370,169)*13*cos(beat-.9)
    px=x.copy()
    py=y.copy()
    # Sing short and long vowels with a smile between syllables.
    opening=(.5+.5*cos(2*beat-.74))**.83
    openness=.085+opening*(.92+.22*cos(beat)+.08*drive)
    dx=x-414
    inner=627+26*openness
    v=y-inner-18*(1-openness)*(1-(dx/72)**2).clip(0,1)*np.exp(-((y-inner)/91)**4)
    m=np.exp(-(dx/97)**6)
    width=1.15-.24*openness+.1*sin(beat)
    px+=dx*(1/width-1)*m*np.exp(-(v/142)**4)
    vmap=np.interp(v,[-2000,-160,-71*openness,80*openness,142,1500],
        [-2000,-160,590-inner,742-inner,142,1500])
    py+=m*(vmap+inner-y)
    # The original lashes and highlights close to a thin arc. One eye
    # stays open on the long wink; both blink together on shorter beats.
    blink=bell(b%4,2.84,.155)
    wink=bell(b%4,1.32,.38)**1.4
    gleams=np.zeros_like(x)
    closed=np.zeros_like(x)
    for side,ex,ey in [(-1,224,401),(1,594,416)]:
        amount=max(blink,wink if (side==-1)==(int(b/4)%2==0) else 0)
        lid=1.55+.25*sin(beat+.7)+.12*drive
        aperture=lid*(1-amount)+.072*amount
        exx=x-ex
        ally=np.exp(-(exx/122)**6)
        bow=16*(exx/100)**2
        ev=y-ey-bow*amount
        old=np.interp(ev,[-1500,-124,-30*aperture,28*aperture,121,1500],[-1500,-124,-30,28,121,1500])
        py+=ally*(old+ey-y)
        px+=ally*np.exp(-(ev/48)**2)*13*sin(beat-.82)
        closed+=ramp(amount,.68,.95)*np.exp(-((ev+4)/8)**2-(exx/94)**8)
        gleams+=ramp(aperture,.47,1.14)*np.exp(-((exx+15+11*sin(beat-.82))/13)**2-((ev-9)/11)**2)
    img=cv.remap(girl,(px+330)/2,(py+267)/2,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    smile=ramp(openness,.33,.095)*np.exp(-(v/7)**2-(dx/70)**8)
    shade=np.maximum(smile,closed)
    img=mix(img.astype(np.float32),np.float32([111,47,149]),shade[...,None]*.92)
    img+=gleams[...,None]*[165,178,121]
    # Glass tint and a soft raster bar passing behind the bezel.
    scan=np.exp(-((yy/screenH-(1.6*((b/4)%1)-.3))/.066)**2)
    img*=((crt+.047*scan)*(1+.058*np.cos(yy*1.29)))[...,None]
    img=byte(img)
    # Small pop of light beside the winking eye.
    if wink>.02:
        cx=45 if int(b/4)%2==0 else screenW-53
        twinkle.draw(img,(cx/S,(113+29*wink)/S),a=12*sin(beat),k=1.2*wink,opacity=wink,add=True)
    content=cv.warpPerspective(img,transform,rect,flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    painted=premul(content,glass)
    put(out,painted,0,offset)
