/* CLAUSUS motion rough: editable key poses, fixed-foot IK, weapon linked to solved wrist. Not final art. */
const RIG={
  "duration": 2200,
  "feet": [
    [
      306,
      422
    ],
    [
      433,
      422
    ]
  ],
  "femur": 85,
  "shin": 81,
  "upperArm": 62,
  "forearm": 61,
  "sword": 131,
  "body": 103,
  "keyframes": [
    {
      "t": 0,
      "stage": "ready",
      "hip": [
        365,
        292
      ],
      "lean": 0,
      "hand": [
        413,
        229
      ],
      "blade": 55,
      "look": 0
    },
    {
      "t": 300,
      "stage": "anticipation",
      "hip": [
        352,
        302
      ],
      "lean": -12,
      "hand": [
        307,
        214
      ],
      "blade": -155,
      "look": -5
    },
    {
      "t": 580,
      "stage": "load",
      "hip": [
        340,
        306
      ],
      "lean": -20,
      "hand": [
        280,
        201
      ],
      "blade": -170,
      "look": -8
    },
    {
      "t": 720,
      "stage": "accelerate",
      "hip": [
        357,
        296
      ],
      "lean": -8,
      "hand": [
        363,
        176
      ],
      "blade": -92,
      "look": 0
    },
    {
      "t": 820,
      "stage": "contact",
      "hip": [
        381,
        285
      ],
      "lean": 16,
      "hand": [
        460,
        211
      ],
      "blade": -5,
      "look": 8
    },
    {
      "t": 960,
      "stage": "follow",
      "hip": [
        393,
        299
      ],
      "lean": 23,
      "hand": [
        475,
        257
      ],
      "blade": 56,
      "look": 12
    },
    {
      "t": 1280,
      "stage": "settle",
      "hip": [
        380,
        301
      ],
      "lean": 12,
      "hand": [
        446,
        259
      ],
      "blade": 77,
      "look": 6
    },
    {
      "t": 1800,
      "stage": "recover",
      "hip": [
        365,
        292
      ],
      "lean": 0,
      "hand": [
        413,
        229
      ],
      "blade": 55,
      "look": 0
    },
    {
      "t": 2200,
      "stage": "ready",
      "hip": [
        365,
        292
      ],
      "lean": 0,
      "hand": [
        413,
        229
      ],
      "blade": 55,
      "look": 0
    }
  ]
};
function sample(r,t){
 const K=r.keyframes; t=Math.max(0,Math.min(r.duration,t));let i=0;while(i<K.length-2&&t>K[i+1].t)i++;const a=K[i],b=K[i+1];let u=(t-a.t)/(b.t-a.t);u=u*u*(3-2*u);
 const mix=(x,y)=>x+(y-x)*u,v=(x,y)=>[mix(x[0],y[0]),mix(x[1],y[1])];
 const hip=v(a.hip,b.hip),lean=mix(a.lean,b.lean)*Math.PI/180,angle=mix(a.blade,b.blade)*Math.PI/180;
 const chest=[hip[0]+Math.sin(lean)*r.body,hip[1]-Math.cos(lean)*r.body],head=[chest[0]+Math.sin(lean)*36,chest[1]-Math.cos(lean)*36];
 const shoulder=[chest[0]+16,chest[1]+12],hand=v(a.hand,b.hand);
 function solve(p,q,L,M,side){let dx=q[0]-p[0],dy=q[1]-p[1],d=Math.hypot(dx,dy)||.00001,ux=dx/d,uy=dy/d;let D=Math.max(Math.abs(L-M)+.001,Math.min(L+M-.001,d));let x=(L*L-M*M+D*D)/(2*D),y=Math.sqrt(Math.max(0,L*L-x*x));return {joint:[p[0]+ux*x-uy*y*side,p[1]+uy*x+ux*y*side],end:[p[0]+ux*D,p[1]+uy*D],clamped:Math.abs(d-D)>.01}}
 let legs=r.feet.map((f,i)=>{let p=[hip[0]+(i?12:-12),hip[1]];let s=solve(p,f,r.femur,r.shin,i?1:-1);return {root:p,knee:s.joint,ankle:s.end,clamped:s.clamped}});
 let arm=solve(shoulder,hand,r.upperArm,r.forearm,-1),otherShoulder=[chest[0]-17,chest[1]+13],other=solve(otherShoulder,[hip[0]-33,hip[1]-24],r.upperArm,r.forearm,1);
 let tip=[arm.end[0]+Math.cos(angle)*r.sword,arm.end[1]+Math.sin(angle)*r.sword];
 return {t,stage:u<.5?a.stage:b.stage,hip,chest,head,legs,shoulder,elbow:arm.joint,hand:arm.end,armClamped:arm.clamped,otherShoulder,otherElbow:other.joint,otherHand:other.end,tip,angle};
}
function paths(p){return [[p.legs[0].root,p.legs[0].knee,p.legs[0].ankle],[p.legs[1].root,p.legs[1].knee,p.legs[1].ankle],[p.hip,p.chest,p.head],[p.otherShoulder,p.otherElbow,p.otherHand],[p.shoulder,p.elbow,p.hand],[p.hand,p.tip]]}
if(typeof module!=="undefined")module.exports={RIG,sample,paths};
