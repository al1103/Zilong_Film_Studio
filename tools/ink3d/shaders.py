"""Các chương trình tô (GLSL 4.10): nền 3D, mặt sân có phản chiếu và gợn nước, bầu trời, ghép lớp nhân vật, loé sáng, chỉnh màu."""

COMMON = """
#version 410
uniform vec3 eye; uniform vec3 moon; uniform float time; uniform float amb; uniform float moonI;
uniform sampler2D gen;
uniform vec4 md; uniform vec3 fogA,fogB,skyLo,skyHi,halo,disc3,cloudA,cloudB,ambC,sunC; uniform float starK; uniform int below;
#define MD md.xyz
vec3 sky(vec3 d){
  float h=clamp(d.z,-.05,1.); vec3 c=mix(skyLo,skyHi,pow(smoothstep(0.,.75,h),.7));
  float m=dot(d,MD); vec3 w=disc3;
  vec2 q=vec2(atan(d.y,d.x)*1.1,d.z*2.2);
  float az=atan(d.y,d.x)/6.2831853; float cl=textureLod(gen,vec2(az*2.+time*.0012,q.y*.55),0.).r*.65+textureLod(gen,vec2(az*6.,q.y*1.3)+3.,0.).a*.35;
  float band=smoothstep(.46,.60,cl)*smoothstep(.95,.1,h);
  c+=fogB*.74*pow(max(m,0.),10.)*.9+halo*pow(max(m,0.),90.)*.55;
  float disc=smoothstep(md.w-.0001,md.w+.0001,m); float cr=texture(gen,d.xz*1.8+.2).r*.5+texture(gen,d.xz*4.+.2).g*.5;
  float st=step(.9965,fract(sin(dot(floor(d*230.),vec3(12.9,78.2,37.7)))*43758.5))*smoothstep(.12,.5,h); c+=vec3(.5,.6,.62)*st*(1.-band)*.7*starK;
  c=mix(c,w*(.86+.30*smoothstep(.35,.62,cr)),disc);
  vec3 cc=mix(cloudA,cloudB,pow(max(m,0.),6.)); cc*=.72+.55*smoothstep(.5,.75,cl);
  c=mix(c,cc,band*.80*(1.-.55*disc)); return c; }
vec3 fogit(vec3 c,vec3 p){ vec3 v=p-eye; float d=length(v); vec3 dir=v/d; float m=max(dot(dir,MD),0.);
  float k=1.-exp(-d*.0125*exp(-max(p.z,0.)*.035)); vec3 f=mix(fogA,fogB,pow(m,5.)); return mix(c,f,clamp(k,0.,.94)); }
"""
VS = """#version 410
uniform mat4 vp; uniform mat4 fall; uniform int fallTag; uniform float flip; uniform float time;
in vec3 pos; in vec3 nor; in vec2 uv; in float mat; in float tag;
out vec3 P; out vec3 N; out vec2 U; out vec3 L; flat out int M; flat out int T;
void main(){ T=int(tag+.5); M=int(mat+.5); L=pos; vec3 p=pos,n=nor; if(fallTag>0&&(T==fallTag||T==fallTag+19)){p=(fall*vec4(p,1)).xyz;n=mat3(fall)*n;} if(M>=12){ float k=p.z*p.z*.0022; p.xy+=k*vec2(sin(time*.055+p.x*.5+p.y*.3),cos(time*.047+p.y*.6)); if(M==12) p.xyz+=.035*sin(time*.23+pos.yzx*7.); } P=p;N=n;U=uv; gl_Position=vp*vec4(p,1); gl_ClipDistance[0]=flip<0.?p.z+.002:1.; }"""
FS = (
    COMMON
    + """
in vec3 P; in vec3 N; in vec2 U; in vec3 L; flat in int M; flat in int T; out vec4 o;
uniform sampler2D lm0,lm1,lm2; uniform vec3 lamp[8]; uniform float lampW[8]; uniform float cI; uniform vec3 warm; uniform int fallTag;
uniform vec3 dl[3]; uniform vec3 dlc[3]; uniform vec2 colp[8]; uniform float colOn[8]; uniform float flash;
float sh(vec2 a,vec2 b){ float s=1.; vec2 d=b-a; float l=dot(d,d); for(int i=0;i<8;i++){ vec2 c=colp[i]-a; float t=clamp(dot(c,d)/l,0.,1.); if(t<.03) continue; float q=length(c-d*t); s*=mix(1.,smoothstep(.28,.52,q),colOn[i]); } return s; }
vec3 tri(vec3 p,vec3 n,float s){ vec3 w=pow(abs(n),vec3(4.)); w/=w.x+w.y+w.z; vec4 a=texture(gen,p.yz*s)*w.x+texture(gen,p.xz*s)*w.y+texture(gen,p.xy*s)*w.z; return a.rga*0.+vec3(a.r,a.b,a.a); }
void main(){ vec3 n=normalize(N); vec3 V=normalize(eye-P); if(dot(n,V)<0.) n=-n;
 if(M==8){ vec3 t=tri(L*vec3(1,1,.5),n,.06); float d=max(dot(n,moon),0.); vec3 a=mix(vec3(.10,.13,.14),vec3(.10,.17,.13),smoothstep(.45,.6,t.x)); 
   float cut=smoothstep(.05,.62,d+.22*(t.y-.5)); vec3 c=a*(ambC*.94+sunC*1.02*cut*moonI)*(.75+.5*t.y); c=fogit(c,P); float low=smoothstep(3.5,-1.,P.z); c=mix(c,skyLo,low*.55*smoothstep(8.,30.,length(P.xy-eye.xy))); o=vec4(c,1); return; }
 if(M==12||M==13){ float hh=clamp(P.z/9.,0.,1.); vec3 t=tri(L,n,.5); float d=dot(n,moon); float back=pow(max(dot(-V,MD),0.),3.);
   vec3 a=M==12?mix(vec3(.075,.150,.055),vec3(.21,.29,.085),smoothstep(.35,.75,t.y*.55+hh*.5)):mix(vec3(.105,.170,.060),vec3(.20,.25,.085),t.x);
   float cut=M==12?smoothstep(.15,.40,abs(d)*.8+.25*(t.x-.4)):smoothstep(.18,.34,d);
   vec3 c=a*(ambC*(.75+.8*hh)*amb*1.5+sunC*moonI*(cut*(.35+.75*hh)*1.15)); if(M==12) c+=a*fogB*back*2.6*moonI; float node=M==13?smoothstep(.06,.0,abs(fract(L.z*1.1)-.5)):0.; c*=1.-.45*node;
   for(int i=0;i<8;i++){ vec3 q=lamp[i]-P; float d2=dot(q,q); if(lampW[i]>0.&&lamp[i].z>0.) c+=a*warm*lampW[i]*.20/(1.+d2*.35); }
   for(int i=0;i<3;i++){ vec3 q=dl[i]-P; if(dlc[i].r>0.) c+=a*dlc[i]*.4/(.6+dot(q,q)); }
   c=fogit(c,P); c+=flash*a*.5; o=vec4(c,1); return; }
 vec3 t=tri(L,n,.42); vec3 t2=tri(L,n,1.6); float br=(t.y-.5)*.55+(t.x-.5)*.5+(t2.z-.5)*.35;
 vec3 a;
 if(M==1){ float ang=atan(L.y-round(L.y),1.); float wear=smoothstep(.56,.70,t.x*.55+t2.z*.45+.16*smoothstep(2.0,.5,L.z)); a=vec3(.235,.040,.036)*(1.+.9*br); a=mix(a,vec3(.17,.125,.10)*(1.+br),wear); a*=.55+.45*smoothstep(.5,1.5,L.z); float rg=smoothstep(.03,.0,abs(L.z-4.45))+smoothstep(.03,.0,abs(L.z-1.0)); a=mix(a,vec3(.42,.30,.10),clamp(rg,0.,1.)*.8);}
 else if(M==3){ a=vec3(.125,.050,.040)*(1.+1.0*br); }
 else if(M==4){ float an=atan(L.y,L.x)*30.; float s=abs(fract(an)-.5)*2.; float r=length(L.xy); float st=fract(r*2.6); a=vec3(.085,.115,.135)*(1.+.9*br)*(.45+.75*s)*(.70+.35*smoothstep(0.,.35,st)); n=normalize(n+.35*(fract(an)-.5)*vec3(-L.y,L.x,0)/r); }
 else if(M==6){ a=vec3(.055,.05,.05)*(1.+br); }
 else if(M==7){ a=vec3(.25,.255,.25)*(1.+1.0*br); a=mix(a,vec3(.12,.17,.11),.6*smoothstep(.55,.68,t.x)*step(L.z,.5)); }
 else if(M==11){ a=vec3(.20,.21,.20)*(1.+1.2*br); a=mix(a,vec3(.085,.165,.060)*(1.+br),smoothstep(.15,.62,n.z*.8+.5*(t.x-.4)+.15)); }
 else if(M==14){ a=mix(vec3(.30,.25,.12),vec3(.17,.20,.09),t.x)*(1.+br); }
 else if(M==9){ a=vec3(.22,.06,.05)*(1.+br);} else if(M==10){ a=vec3(.30,.19,.07)*(1.+br);} 
 else a=vec3(.27,.295,.305)*(1.+1.1*br);
 vec4 A=texture(lm0,U),B=texture(lm1,U),C=texture(lm2,U); float sk=A.g; float mo=A.r*moonI;
 vec3 E=ambC*sk*amb+sunC*mo*.9;
 float w=A.b*cI*1.15; w+=A.a*lampW[0]+B.r*lampW[1]+B.g*lampW[2]+B.b*lampW[3]+B.a*lampW[4]+C.r*lampW[5]+C.g*lampW[6]+C.b*lampW[7]; E+=warm*w;
 if(fallTag>0&&(T==fallTag||T==fallTag+19)) E=ambC*.77*amb+sunC*.97*max(dot(n,moon),0.)*moonI*.8+warm*cI*max(dot(n,normalize(vec3(0,0,1.5)-P)),0.)*.8/(1.+dot(P.xy,P.xy)*.2);
 for(int i=0;i<3;i++){ vec3 q=dl[i]-P; float d2=dot(q,q); if(dlc[i].r<=0.) continue; float s=sh(P.xy+n.xy*.45,dl[i].xy); E+=dlc[i]*max(dot(n,q/sqrt(d2))*.85+.15,0.)*s/(.35+d2); }
 vec3 c=a*E*1.0; vec3 Hh=normalize(V+moon); c+=sunC*.83*pow(max(dot(n,Hh),0.),40.)*.10*mo;
 if(M==5){ float lv=0.; float hz=0.; for(int i=0;i<8;i++) if(T==20+i){ lv=lampW[i]; hz=lamp[i].z-.09; } float rib=.82+.18*smoothstep(.0,.35,abs(fract(L.z*17.)-.5)*2.); float hot=smoothstep(.36,.0,abs(L.z-hz)); vec3 em=mix(vec3(.95,.30,.06),vec3(1.7,1.05,.42),hot)*rib; c=mix(vec3(.20,.17,.13)*E*1.6,em*1.25,clamp(lv*1.4,0.,1.)); }
 c=fogit(c,P); c+=flash*a*.6; o=vec4(c,1); }"""
)
FLOOR = (
    COMMON
    + """
in vec3 P; in vec3 N; in vec2 U; in vec3 L; flat in int M; flat in int T; out vec4 o;
uniform sampler2D lm0,lm1,lm2,ftex,refl; uniform float lampW[8]; uniform float cI; uniform vec3 warm; uniform vec2 res; uniform vec4 rip[24]; uniform vec3 dl[3]; uniform vec3 dlc[3]; uniform vec2 colp[8]; uniform float colOn[8]; uniform float flash; uniform sampler2D shm;
float sh(vec2 a,vec2 b){ float s=1.; vec2 d=b-a; float l=dot(d,d); for(int i=0;i<8;i++){ vec2 c=colp[i]-a; float t=clamp(dot(c,d)/l,0.,1.); if(t<.03) continue; float q=length(c-d*t); s*=mix(1.,smoothstep(.28,.52,q),colOn[i]); } return s; }
void main(){ vec3 V=eye-P; float dist=length(V); V/=dist; vec2 g=vec2(0); float cre=0.;
 vec2 q=P.xy; g+=(vec2(texture(gen,q*.11+time*.006).r,texture(gen,q*.11+.37-time*.005).r)-.5)*.050; g+=(vec2(texture(gen,q*.5+time*.011).g,texture(gen,q*.5+.6-time*.013).g)-.5)*.022;
 for(int i=0;i<24;i++){ float A=rip[i].w; if(A<=0.) continue; vec2 d=q-rip[i].xy; float r=length(d)+1e-3; float ag=rip[i].z; float R=.12+1.9*ag/(1.+.35*ag); float x=(r-R)/(.10+.10*ag); float e=exp(-x*x)*A/(1.+3.*ag); float w=sin(x*2.4); g+=d/r*e*w*.55; x=(r-R*.62)/(.10+.08*ag); float e2=exp(-x*x)*A*.6/(1.+3.*ag); g+=d/r*e2*sin(x*2.4)*.5; cre+=.35*e*smoothstep(.55,.95,cos(x*0.+ (r-R)/(.10+.10*ag)))*.9; }
 vec4 f=texture(ftex,abs(mod(U+g*.006+1.,2.)-1.)); float wet=f.a;
 vec4 A=texture(lm0,U),B=texture(lm1,U),C=texture(lm2,U); float mo=A.r*moonI;
 vec4 sd=vec4(0); vec2 su=P.xy/22.4+.5; for(int i=0;i<5;i++){ float a=float(i)*2.4; sd+=texture(shm,su+vec2(cos(a),sin(a))*.0016*sqrt(float(i))); } sd*=.2;
 vec3 E=ambC*A.g*amb*(1.-.75*sd.a)+sunC*mo*.9*(1.-.9*sd.r); float w=A.b*cI*1.15*(1.-.85*sd.g); w+=A.a*lampW[0]+B.r*lampW[1]+B.g*lampW[2]+B.b*lampW[3]+B.a*lampW[4]+C.r*lampW[5]+C.g*lampW[6]+C.b*lampW[7]; E+=warm*w;
 for(int i=0;i<3;i++){ vec3 l=dl[i]-P; float d2=dot(l,l); if(dlc[i].r<=0.) continue; E+=dlc[i]*(1.-.8*sd.b)*(l.z/sqrt(d2))*sh(P.xy,dl[i].xy)/(.35+d2); }
 vec3 c=f.rgb*f.rgb*1.7*E*mix(1.15,.72,wet);
 vec3 n=normalize(vec3(-g*(.4+.6*wet),1)); float fr=mix(.10,.95,pow(1.-max(dot(n,V),0.),2.6))*mix(.25,1.,wet)*smoothstep(.0,.3,wet);
 vec2 s=gl_FragCoord.xy/res; vec3 rf=vec3(0); float bl=mix(5.,1.,wet); vec2 off=g*vec2(.55,1.1)*mix(.35,1.,smoothstep(1.,6.,dist))*(1.+2./dist);
 for(int i=-2;i<=2;i++) rf+=texture(refl,clamp(s+off+vec2(0.,float(i)*.0022*bl),.001,.999)).rgb*.2;
 c=mix(c,rf*vec3(.86,.95,.97),fr*.92); c+=(sunC*.64*(moonI*.6+.2)+warm*w*.35)*clamp(cre,0.,1.)*.55;
 c=fogit(c,P); c+=flash*.15; o=vec4(c,1); }"""
)
QV = """#version 410
in vec2 p; out vec2 s; void main(){ s=p*.5+.5; gl_Position=vec4(p,0,1);} """
SKY = (
    COMMON
    + """
in vec2 s; out vec4 o; uniform vec3 cr,cu,cf; uniform vec2 tanh_; uniform vec2 sh_;
vec3 wood(vec3 d,vec3 c){ // hai lớp tán rừng xa che chân trời
  float az=atan(d.y,d.x); vec2 v=normalize(d.xy); float m=max(dot(vec3(v,0.),normalize(vec3(MD.xy,.0))),0.);
  for(int i=0;i<2;i++){ float k=float(i); float top=(.20-.07*k)+.13*(textureLod(gen,vec2(az*(1.1+k)*.8+k*.37,.3+k*.2),0.).r-.5)+.05*(textureLod(gen,vec2(az*5.+k,.7),0.).g-.5);
    float stem=smoothstep(.30,.70,textureLod(gen,vec2(az*(9.+7.*k),d.z*.35+k),0.).a); vec3 t=mix(fogA,fogB,pow(m,4.)); t=mix(t*(.95-.35*k),ambC*vec3(.35,.55,.30),.35+.30*k)*(.80+.35*stem);
    c=mix(c,t,smoothstep(top+.012,top-.012,d.z)); } return c; }
void main(){ vec2 q=(s*2.-1.)-sh_; vec3 d=normalize(cf+cr*q.x*tanh_.x+cu*q.y*tanh_.y); if(d.z<0.){ // mat ho
   vec3 P=eye+d*(max(eye.z+.9,.1)/-d.z); vec2 g=(vec2(texture(gen,P.xy*.05+time*.004).r,texture(gen,P.xy*.05+.4).r)-.5); vec3 rd=normalize(vec3(d.xy+g*.10,-d.z)); float fr=.12+.8*pow(1.-max(-d.z,0.),4.); float gl=pow(max(dot(normalize(vec3(rd.xy+g*.3,rd.z)),MD),0.),60.); vec3 c=mix(ambC*.15,sky(rd)*.75,fr)+disc3*.65*gl*.35; c=fogit(c,P); if(below==1) c=wood(d,c); o=vec4(c,1);} else { vec3 c=sky(d); if(below==1) c=wood(d,c); o=vec4(c,1); } gl_FragDepth=.99999; }"""
)
TONE = """#version 410
in vec2 s; out vec4 o; uniform sampler2D t; uniform float expo; uniform vec3 tint;
void main(){ vec3 c=texture(t,s).rgb*expo*tint; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); o=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1);} """
SPR = """#version 410
in vec2 s; out vec4 o; uniform sampler2D t; uniform sampler2D dep; uniform float z; uniform float soft; uniform vec2 nf; uniform float gain; uniform float fogk; uniform vec3 fogS; uniform vec4 zy;
void main(){ vec4 c=texture(t,vec2(s.x,1.-s.y)); if(c.a<=.001&&c.r<=.001) discard; float d=texture(dep,s).r*2.-1.; float lz=2.*nf.x*nf.y/(nf.y+nf.x-d*(nf.y-nf.x)); float zz=z; if(zy.w>0.) zz=mix(z,zy.x,smoothstep(zy.y,zy.z,1.-s.y)); float v=z<=0.?1.:smoothstep(zz-soft,zz+.02,lz); c.rgb=mix(c.rgb,fogS*c.a,fogk); o=vec4(c.rgb*gain,c.a)*v; }"""
DOWN = """#version 410
in vec2 s; out vec4 o; uniform sampler2D t; uniform vec2 d; uniform float th;
void main(){ vec3 c=vec3(0); for(int x=-1;x<=2;x++)for(int y=-1;y<=2;y++) c+=texture(t,s+(vec2(x,y)-.5)*d).rgb; c/=16.; float l=max(c.r,max(c.g,c.b)); c*=th>0.?smoothstep(th,th+.35,l):1.; o=vec4(c,1);} """
FINAL = """#version 410
in vec2 s; out vec4 o; uniform sampler2D t,b1,b2,b3; uniform float seed; uniform float bloom; uniform vec2 zc; uniform float zb; uniform float ca; uniform float sat; uniform float vig; uniform vec3 fade; uniform float fk;
float h(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23))+seed)*43758.5);} 
void main(){ vec3 c; if(zb>0.){ c=vec3(0); for(int i=0;i<10;i++){ c+=texture(t,mix(s,zc,zb*float(i)/10.)).rgb; } c*=.1; } else if(ca>0.) { vec2 d=(s-.5)*ca; c=vec3(texture(t,s+d).r,texture(t,s).g,texture(t,s-d).b);} else c=texture(t,s).rgb;
 vec3 b=texture(b1,s).rgb*.30+texture(b2,s).rgb*.38+texture(b3,s).rgb*.42; c=c+b*bloom*(1.-c*.65);
 float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,sat); vec2 q=s-.5; c*=1.-vig*smoothstep(.30,.95,length(q*vec2(1.15,1.)));
 c=mix(c,c*c*(3.-2.*c),.35); c+=(h(gl_FragCoord.xy)-.5)*.022; c=mix(c,fade,fk); o=vec4(c,1);} """
