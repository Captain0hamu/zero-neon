from groove import *
from PIL import Image
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import sys

bg=np.load('bg.npy')
fps=20
N=10*fps
def gen(i):
    return frame(i*(20/N),bg)
def training():
    # Keep a few more samples for the skin tones and smaller highlighted details.
    samples=[]
    with ThreadPoolExecutor(3) as pool:
        for img in pool.map(gen,range(0,N,13)):
            samples.append(resize(img,480,270))
            samples.append(resize(img[210:750,660:1260],240,216))
    pts=np.concatenate([s.reshape(-1,3) for s in samples])
    mix=np.random.default_rng(72).permutation(pts,axis=0)[:1024*1024]
    data=mix.reshape(1024,1024,3)
    write('training.png',data)
    pal=Image.fromarray(data).quantize(colors=255,method=Image.Quantize.LIBIMAGEQUANT)
    colors=np.uint8(pal.getpalette()).reshape(-1,3)[:255]
    palette=np.zeros((256,4),np.uint8)
    palette[:255,:3]=colors
    palette[:255,3]=255
    palette[255]=[0,255,0,0]
    Image.fromarray(palette.reshape((16,16,4))).save('palette.png')

def encode(steps=N,name='dance.gif',pal='palette.png',scale=3):
    cmd=['./ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s',f'{WW}x{HH}','-framerate',str(fps),'-i','-','-i',pal,'-filter_complex',
        f'[0:v][1:v]paletteuse=dither=bayer:bayer_scale={scale}:diff_mode=rectangle','-loop','0','-gifflags','+offsetting+transdiff',name]
    with sp.Popen(cmd,stdin=sp.PIPE) as p, ThreadPoolExecutor(3) as pool:
        for pic in pool.map(gen,range(steps),buffersize=5):
            p.stdin.write(pic.data)
        p.stdin.close()
        assert p.wait()==0
    print(name,Path(name).stat().st_size)
if __name__=='__main__':
    t=perf_counter()
    if 'train' in sys.argv:training()
    if 'sample' in sys.argv:
        encode(10,'test.gif')
        im=Image.open('test.gif').convert('RGB')
        im.save('test-palette.png')
    if 'render' in sys.argv:encode()
    print('seconds:',perf_counter()-t)
