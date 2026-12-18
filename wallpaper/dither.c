#include <stdint.h>
#include <float.h>
typedef unsigned char U;
// Choose a line segment in the global palette, then sample it at the
// stationary blue noise threshold. Leave small temporal fluctuations alone.
static inline float norm(float a,float b,float c){
    return a*a+.95f*c*c+1.24f*b*b;
}
void pack(int n, U *src, U *last, U *indices, U *lut, U *colors, float *noise, int first) {
    for(int i=0;i<n;i++,src+=3,last+=3) {
        int r=src[0],g=src[1],b=src[2];
        if(!first && norm(last[0]-r,last[1]-g,last[2]-b)<28)continue;
        last[0]=r; last[1]=g; last[2]=b;
        U *tab=lut+(((r>>2)*4096+(g>>2)*64+(b>>2))*8);
        float best=FLT_MAX;
        int a=0;
        for(int j=0;j<5;j++){
            U *p=colors+3*tab[j];
            float v=norm(r-p[0],g-p[1],b-p[2]);
            if(v<best){best=v;a=tab[j];}
        }
        const U *p=colors+3*a;
        int red=r-p[0],green=g-p[1],blue=b-p[2];
        int alt=a;
        float alpha=0, improve=0;
        for(int j=0;j<8;j++){
            U *s=colors+3*tab[j];
            float x=s[0]-p[0],y=s[1]-p[1],z=s[2]-p[2];
            float dd=norm(x,y,z);
            float diff=x*red+1.24f*y*green+.95f*z*blue-.073f*dd;
            if(diff>0 && diff*diff>improve*dd) {
                improve=diff*diff/dd;
                alpha=diff/(dd*.854f);
                alt=tab[j];
            }
        }
        indices[i]=alpha>noise[i]?alt:a;
    }
}
