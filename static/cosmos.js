const c=document.getElementById('space'),x=c.getContext('2d'),home=document.body.classList.contains('home');
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
let W,H;const size=()=>{W=c.width=innerWidth;H=c.height=innerHeight};size();onresize=size;
const stars=Array.from({length:150},()=>({x:Math.random(),y:Math.random(),r:Math.random()*1.4+.3,v:Math.random()*2e-4+5e-5}));
const orbs=[{R:.17,k:.45,r:8,s:.0009,c:'#c4b5fd',a:0},{R:.26,k:.5,r:13,s:.0006,c:'#5eead4',a:2},{R:.36,k:.4,r:6,s:.0004,c:'#f0abfc',a:4}];
function draw(t){x.clearRect(0,0,W,H);x.fillStyle='#fff';
 for(const s of stars){if(!still)s.y=(s.y+s.v)%1;x.globalAlpha=.35+.45*Math.sin(t/700+s.x*9);x.beginPath();x.arc(s.x*W,s.y*H,s.r,0,7);x.fill()}
 x.globalAlpha=1;
 if(home&&W>800){const cx=W*.72,cy=H*.5,u=Math.min(W,H)*1.1;
  const g=x.createRadialGradient(cx,cy,5,cx,cy,u*.1);g.addColorStop(0,'#c084fc');g.addColorStop(1,'#7c3aed00');x.fillStyle=g;x.beginPath();x.arc(cx,cy,u*.1,0,7);x.fill();
  for(const o of orbs){const a=o.a+t*o.s,rx=o.R*u,ry=rx*o.k;
   x.strokeStyle='#8b5cf655';x.lineWidth=1.5;x.beginPath();x.ellipse(cx,cy,rx,ry,-.4,0,7);x.stroke();
   const px=Math.cos(a)*rx,py=Math.sin(a)*ry,cs=Math.cos(-.4),sn=Math.sin(-.4);
   x.fillStyle=o.c;x.shadowColor=o.c;x.shadowBlur=18;x.beginPath();x.arc(cx+px*cs-py*sn,cy+px*sn+py*cs,o.r,0,7);x.fill();x.shadowBlur=0}}
 if(!still)requestAnimationFrame(draw)}
requestAnimationFrame(draw);
