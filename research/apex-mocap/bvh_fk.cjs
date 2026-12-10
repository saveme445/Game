// Node.js, no dependencies; BVH local rotation channels applied in file order.
const fs=require('node:fs');
function parseBVH(s){
 const parts=s.split(/\bMOTION\b/);if(parts.length!==2)throw Error("MOTION section missing");
 const t=parts[0].match(/\{|\}|[^\s{}]+/g);let i=0,channels=0,ns=[];
 const pop=()=>t[i++],expect=x=>{let a=pop();if(a!==x)throw Error("expected "+x+" got "+a)};
 function joint(parent,type){let name=type==="End"?(expect("Site"),ns[parent].name+"_end"):pop();let n={name,parent,offset:null,channels:[],start:channels};let id=ns.push(n)-1;expect("{");while(t[i]!=="}"){let a=pop();if(a==="OFFSET")n.offset=[+pop(),+pop(),+pop()];else if(a==="CHANNELS"){let k=+pop();n.start=channels;n.channels=t.slice(i,i+k);channels+=k;i+=k}else if(a==="JOINT"||a==="End")joint(id,a);else throw Error("unknown "+a)}expect("}");return id}
 expect("HIERARCHY");expect("ROOT");joint(-1,"ROOT");if(i!==t.length)throw Error("header trailing");
 const lines=parts[1].trim().split(/\r?\n/);const count=+lines.shift().split(":")[1],dt=+lines.shift().split(":")[1];const frames=lines.filter(l=>l.trim()).map(l=>l.trim().split(/\s+/).map(Number));if(frames.length!==count||frames.some(f=>f.length!==channels||f.some(x=>!Number.isFinite(x))))throw Error("frame mismatch");
 return {ns,frames,dt,channels}
}
function fk(d,f){
 const ident=[1,0,0,0,1,0,0,0,1],mm=(a,b)=>Array.from({length:9},(_,i)=>{let r=Math.floor(i/3),c=i%3;return a[r*3]*b[c]+a[r*3+1]*b[c+3]+a[r*3+2]*b[c+6]}),mv=(a,b)=>[a[0]*b[0]+a[1]*b[1]+a[2]*b[2],a[3]*b[0]+a[4]*b[1]+a[5]*b[2],a[6]*b[0]+a[7]*b[1]+a[8]*b[2]],rot=(a,v)=>{let c=Math.cos(v),s=Math.sin(v);return a==="X"?[1,0,0,0,c,-s,0,s,c]:a==="Y"?[c,0,s,0,1,0,-s,0,c]:[c,-s,0,s,c,0,0,0,1]};
 let P=[],R=[];for(const n of d.ns){let v=n.offset.slice(),r=ident;for(let j=0;j<n.channels.length;j++){let ch=n.channels[j],x=f[n.start+j];if(ch.endsWith("position"))v["XYZ".indexOf(ch[0])]+=x;else if(ch.endsWith("rotation"))r=mm(r,rot(ch[0],x*Math.PI/180));else throw Error(ch)}
 if(n.parent<0){P.push(v);R.push(r)}else{P.push(mv(R[n.parent],v).map((x,k)=>x+P[n.parent][k]));R.push(mm(R[n.parent],r))}}
 return {P,R}
}
module.exports={parseBVH,fk};
if(require.main===module){const d=parseBVH(fs.readFileSync(process.argv[2],'utf8'));const poses=d.frames.slice(1).map(f=>fk(d,f).P);console.log(JSON.stringify({frameTime:d.dt,joints:d.ns,sourceRowOffset:2,positions:poses}));}
