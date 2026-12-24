// Data-driven film for the paper-collage engine (engine.js comes from the paper-collage-film skill, copied into
// the work folder by build.py). Everything about timing and layout is in plan.json.
import {set,put,paper,card3,scrap,card,crowd,tear,film,whenReady,tx,seg,inn,lin,wallWithHole} from './engine.js';
const plan=await (await fetch('plan.json')).json();
const drops=[];
for(const s of plan.scenes){
  const g=set(0,0,s.z,s.from,s.to);
  if(s.roll)g.rotation.z=s.roll*Math.PI/180;      // a tilted camera, made by tipping the set
  if(s.tear){
    wallWithHole(g,'#1b1817',0,0,-.06,26,18,0,0,s.tear.w*.96,s.tear.h*.97);
    const d={at:s.tear.at+1.95,mesh:null};drops.push(d);
    whenReady(()=>{d.mesh=put(g,paper(tx('redbg.jpg'),9,11),0,0,-.55)});
    tear(g,'',s.tear.w,s.tear.h,0,0,.03,{at:s.tear.at,hand:'hand.png'});
  }else whenReady(()=>put(g,card3(s.wall,26,18),0,0,-.4));
  for(const c of s.scraps)scrap(g,c.file,c.w,c.x,c.y,c.z,c.r,.07);
  for(const c of s.items)card(g,c.file,c.h,c.x,c.y,c.z,c.r,{in:c.in,kin:c.kin,d:c.d,...(c.pivot?{pivot:c.pivot}:{})});
  for(const w of s.words)w.x.forEach((x,i)=>card(g,w.pre+i+'.png',w.h,x,w.y+(i%2?.04:-.04),w.z+i*.02,(i%3-1)*.07,
    {in:w.t0+i*.07,...(w.out<999?{out:w.out,kout:'fly'}:{})}));
  if(s.crowd)crowd(g,[{z:1.7,y:-1.55,h:2.35,n:'RMBIDLCQFNJAO',dx:.6},{z:2.7,y:-2.2,h:2.45,n:'SHPEOKBGIM',dx:.68}],{leave:s.crowd.leave});
}
const front=set(0,0,0);
for(const w of plan.wipes)card(front,w.file,6.4,0,0,w.z,.04,{in:w.t-.22,d:.18,kin:'left',out:w.t+.07,od:.24,kout:'R'});
film({
  camera:plan.camera.map(k=>k.map(v=>v==='lin'?lin:v)),
  hits:plan.hits,
  pose:(s)=>{for(const d of drops)if(d.mesh)d.mesh.position.y=-13*inn(seg(s,d.at,d.at+.35))},
});
