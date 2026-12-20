// Prueba rápida del programa de llaveros (pestaña «Llaveros 3D»), sin navegador.
// Uso (desde la carpeta del repositorio):  node pruebas/llaveros.mjs
// Saca el código de index.html, arma un logo de prueba en todas las variantes
// y revisa que las piezas salgan cerradas (imprimibles) y que el 3MF traiga cada pieza en su filamento.
import fs from 'node:fs'; import vm from 'node:vm'; import zlib from 'node:zlib';
import path from 'node:path'; import {fileURLToPath} from 'node:url';

const here=path.dirname(fileURLToPath(import.meta.url));
const html=fs.readFileSync(path.join(here,'..','index.html'),'utf8');
const script=id=>{const m=html.match(new RegExp('<script id="'+id+'">([\\s\\S]*?)</script>'));if(!m)throw new Error('falta <script id="'+id+'">');return m[1]};
const ctx={console,TextEncoder,TextDecoder,Blob,Response,CompressionStream,Math,Date,setTimeout};
ctx.window=ctx;ctx.globalThis=ctx;ctx.document={};ctx.navigator={userAgent:'Mozilla/5.0 Chrome/120',appName:'Netscape'};
vm.createContext(ctx);
for(const id of['ll-lib-clipper','ll-lib-earcut','ll-core'])vm.runInContext(script(id),ctx,{filename:id});
const K=ctx.Llavero;

let fails=0;const ok=(cond,msg)=>{if(!cond){fails++;console.log('  FALLA:',msg)}};

// logo de prueba: fondo blanco, círculo rojo con contorno negro y una barra blanca adentro (con suavizado en las orillas)
function img(w,h,fn){const d=new Uint8ClampedArray(w*h*4);for(let y=0;y<h;y++)for(let x=0;x<w;x++){const c=fn(x,y),i=(y*w+x)*4;d[i]=c[0];d[i+1]=c[1];d[i+2]=c[2];d[i+3]=255}return{width:w,height:h,data:d}}
function logo(x,y){const acc=[0,0,0];for(let sy=0;sy<3;sy++)for(let sx=0;sx<3;sx++){const X=x+(sx+.5)/3,Y=y+(sy+.5)/3,r=Math.hypot(X-200,Y-150);let c=[255,255,255];
 if(r<110)c=[20,20,20];if(r<100)c=[220,30,40];if(r<100&&Math.abs(Y-150)<15&&Math.abs(X-200)<60)c=[255,255,255];for(let k=0;k<3;k++)acc[k]+=c[k]}return acc.map(v=>Math.round(v/9))}

const an=K.analyze(img(400,300,logo),{colors:4,removeBg:true});
const names=an.palette.map(c=>c.name);
console.log('Colores encontrados:',names.join(', '),'· fondo:',an.bgKind);
ok(an.bgKind==='color','el fondo blanco se debió quitar');
ok(names.length===3&&['Rojo','Negro','Blanco'].every(n=>names.includes(n)),'debían salir Rojo, Negro y Blanco (las orillas suavizadas no cuentan como color)');

const slot=n=>names.indexOf(n)+1;
for(const style of['una','reflejo','doble'])for(const hang of['agujero','oreja','ninguno'])for(const quitar of[false,true]){
 const cfg=JSON.parse(JSON.stringify(K.DEF));
 cfg.layers.style=style;cfg.hang.type=hang;
 cfg.colors=an.palette.map((c,i)=>({slot:i+1,mode:quitar&&c.name==='Negro'?'quitar':c.name==='Rojo'?'alto':'normal'}));
 cfg.baseSlot=slot('Negro');cfg.borderSlot=slot('Blanco');
 const D=K.design(an,cfg),tag=style+'/'+hang+(quitar?'/quitar':'');
 if(D.error){ok(false,tag+': '+D.error);continue}
 const M=K.meshes(D);let bad=0;for(const v of M)bad+=K.checkManifold(v.mesh).bad;
 ok(bad===0,tag+': hay piezas abiertas ('+bad+' orillas)');
 ok(Math.abs(Math.max(D.dims.w,D.dims.h)-cfg.size)<1.5||hang==='oreja','%s: el tamaño no es el pedido'.replace('%s',tag));
 const t=(style==='una'?0:cfg.layers.color)+cfg.layers.base+cfg.layers.color+cfg.layers.extra;
 ok(Math.abs(D.dims.t-t)<1e-6,tag+': grosor '+D.dims.t+' y debía ser '+t);
 if(quitar)ok(!M.some(v=>v.role==='color'&&v.name==='Negro'),tag+': «Quitar» dejó el negro arriba');
 console.log(' ',tag.padEnd(24),fmt(D.dims.w),'×',fmt(D.dims.h),'×',fmt(D.dims.t),'mm ·',M.length,'piezas ·',bad?'ABIERTAS':'cerradas');
}
function fmt(v){return v.toFixed(1)}

// hueco para NFC: cerrado adentro de la base, en alturas de capa, y avisa si no cabe
ok(K.DEF.nfc.d===25.6&&K.DEF.nfc.h===0.6,'el hueco del NFC debe venir de 25.6 mm de diámetro y 0.6 mm de fondo');
{const mk=(size,layer,base)=>{const cfg=JSON.parse(JSON.stringify(K.DEF));cfg.size=size;if(base)cfg.layers.base=base;
  cfg.colors=an.palette.map((c,i)=>({slot:i+1,mode:'normal'}));cfg.baseSlot=slot('Negro');cfg.borderSlot=slot('Blanco');cfg.nfc=Object.assign({},K.DEF.nfc,{on:true,layer});return K.design(an,cfg)};
 for(const layer of[0.2,0.08]){const D=mk(50,layer),n=D.nfc;
  ok(n,'NFC '+layer+': no se hizo el hueco en un llavero de 50 mm');if(!n)continue;
  const M=K.meshes(D),bv=M.find(v=>v.role==='base');let bad=0;for(const v of M)bad+=K.checkManifold(v.mesh).bad;
  ok(bad===0,'NFC '+layer+': la base con hueco quedó abierta');
  ok(n.z0>=0.4-1e-9&&n.z1<=2.8-0.4+1e-9&&n.z1-n.z0>=K.DEF.nfc.h-1e-9,'NFC '+layer+': el hueco no deja piso y techo de al menos 0.4 mm ('+n.z0+'–'+n.z1+')');
  const onGrid=z=>Math.abs(((z-0.2)/layer)-Math.round((z-0.2)/layer))<1e-6;
  ok(onGrid(n.z0)&&onGrid(n.z1),'NFC '+layer+': el hueco no cae en alturas de capa');
  ok(Math.abs(n.pause-(n.z1+layer))<1e-6,'NFC '+layer+': la pausa debe ser en la primera capa que tapa el hueco');
  const dist=Math.hypot(n.at[0]-D.holeAt[0],n.at[1]-D.holeAt[1]);ok(dist>=n.r+D.holeR+1,'NFC '+layer+': el hueco se encima con el agujero para colgar');
  ok(bv&&bv.mesh.idx.length>K.extrude(bv.paths,bv.z0,bv.z1).idx.length,'NFC '+layer+': la base no trae el hueco por dentro');
  console.log('NFC capas de',layer,'mm: hueco de',fmt(2*n.r),'mm, de',n.z0,'a',n.z1,'mm de alto, pausa en',n.pause,'mm');}
 const chico=mk(30,0.2);ok(!chico.nfc&&chico.warnings.some(w=>/no cabe/.test(w)),'NFC: en 30 mm debía avisar que no cabe');
 const delgado=mk(50,0.2,1.0);ok(!delgado.nfc&&delgado.warnings.some(w=>/delgada/.test(w)),'NFC: con base de 1 mm debía avisar que está delgada');}

// sin huecos: con menos colores que los que trae el dibujo, todo lo que es dibujo queda de algún color (el más parecido)
{const rayas=(x,y)=>{const X=x-200,Y=y-150;if(Math.abs(X)>150||Math.abs(Y)>100)return[255,255,255];
  if(x===120||x===200||x===280||y===150)return[15,15,15];                        // líneas de 1 pixel entre colores
  if((x-60)**2+(y-70)**2<5)return[150,40,200];                                     // puntito morado chiquito
  return x<120?[220,30,40]:x<200?[250,200,20]:x<280?[40,90,220]:[30,160,70]};
 const a2=K.analyze(img(400,300,rayas),{colors:3,removeBg:true});
 const U=K._.union,Df=K._.diff;
 for(const on of[true,false]){const cfg=JSON.parse(JSON.stringify(K.DEF));cfg.border.on=on;cfg.hang.type='ninguno';
  cfg.colors=a2.palette.map((c,i)=>({slot:i+1,mode:'normal'}));cfg.baseSlot=1;cfg.borderSlot=a2.palette.length+1;
  const D=K.design(a2,cfg),m=new Uint8Array(a2.w*a2.h);for(let i=0;i<m.length;i++)if(a2.labels[i]>=0)m[i]=1;
  const bw=a2.box.x1-a2.box.x0,bh=a2.box.y1-a2.box.y0,cx=a2.box.x0+bw/2,cy=a2.box.y0+bh/2,sc=D.scale,fp=[];
  for(const L of K.traceMask(m,a2.w,a2.h,a2.box).map(L=>K.simplifyLoop(L,0.3))){const q=[];for(let i=0;i<L.length;i+=2)q.push({X:Math.round((L[i]-cx)*sc*1000),Y:Math.round(-(L[i+1]-cy)*sc*1000)});fp.push(q)}
  let reg=[];for(const r of D.top.regions)reg=U(reg,r);
  const hueco=K.areaMM(Df(U(fp,null,ctx.ClipperLib.PolyFillType.pftEvenOdd),reg));
  ok(a2.palette.length===3,'rayas: debían salir 3 colores y salieron '+a2.palette.length);
  ok(hueco<0.01,'rayas'+(on?'':' sin borde')+': quedaron '+hueco.toFixed(3)+' mm² de dibujo sin color');
  console.log('Sin huecos'+(on?'':' (sin borde)')+':',a2.palette.map(c=>c.name).join(', '),'· dibujo sin color:',hueco.toFixed(3),'mm²')}}

// sin reborde: la orilla se queda en la base y el logo sobresale; abajo (dos caras) queda plano
{for(const style of['una','reflejo']){const mk=relief=>{const cfg=JSON.parse(JSON.stringify(K.DEF));cfg.layers.style=style;cfg.border.relief=relief;
   cfg.colors=an.palette.map((c,i)=>({slot:i+1,mode:'normal'}));cfg.baseSlot=slot('Negro');cfg.borderSlot=slot('Blanco');return K.design(an,cfg)};
  const D0=mk(false),D1=mk(true),M1=K.meshes(D1);let bad=0;for(const v of M1)bad+=K.checkManifold(v.mesh).bad;
  const base1=D1.vols.find(v=>v.role==='base'),top=D1.vols.filter(v=>v.z0>=base1.z1-1e-6);let ta=0;for(const v of top)ta+=v.area;
  ok(bad===0,'sin reborde '+style+': hay piezas abiertas');
  ok(!D1.vols.some(v=>v.name.includes('Borde')),'sin reborde '+style+': no debía imprimirse el borde');
  ok(Math.abs(K.areaMM(D1.outline)-K.areaMM(D0.outline))<0.01,'sin reborde '+style+': la orilla de la base debía quedar igual');
  ok(ta<base1.area-50,'sin reborde '+style+': el logo debía quedar más chico que la base para sobresalir');
  if(style!=='una'){const bot=D1.vols.filter(v=>v.z0<1e-6);let ba=0;for(const v of bot)ba+=v.area;
   ok(Math.abs(ba-base1.area)<0.05,'sin reborde '+style+': la cara de abajo debía quedar plana y completa');
   ok(bot.filter(v=>v.role==='borde').every(v=>v.slot===slot('Negro')),'sin reborde '+style+': abajo la orilla va del color de la base')}
  console.log('Sin reborde ('+style+'):',D1.vols.length,'piezas · logo',Math.round(ta),'mm² sobre una base de',Math.round(base1.area),'mm²')}}

// el 3MF: cada pieza con su filamento y el zip bien formado
{const cfg=JSON.parse(JSON.stringify(K.DEF));cfg.colors=an.palette.map((c,i)=>({slot:i+1,mode:'normal'}));cfg.baseSlot=slot('Negro');cfg.borderSlot=slot('Blanco');
 const D=K.design(an,cfg),M=K.meshes(D),parts=M.map(v=>({name:v.name,slot:v.slot,mesh:v.mesh}));
 const objs=[{name:'a',cx:50,cy:50,parts},{name:'b',cx:110,cy:50,parts}];
 const files=K.files3MF(objs,{title:'prueba'});
 const byName=Object.fromEntries(files.map(f=>[f.name,typeof f.data==='string'?f.data:new TextDecoder().decode(f.data)]));
 for(const n of['[Content_Types].xml','_rels/.rels','3D/3dmodel.model','3D/_rels/3dmodel.model.rels','Metadata/model_settings.config','3D/Objects/object_1.model','3D/Objects/object_2.model'])ok(n in byName,'falta '+n+' en el 3MF');
 const conf=byName['Metadata/model_settings.config']||'';
 const ex=[...conf.matchAll(/<part id="\d+"[^>]*>[\s\S]*?key="extruder" value="(\d+)"/g)].map(m=>+m[1]);
 ok(ex.length===parts.length*2,'el 3MF debía traer '+parts.length*2+' piezas con filamento y trae '+ex.length);
 ok(ex.slice(0,parts.length).every((e,i)=>e===parts[i].slot),'algún filamento del 3MF no coincide con su pieza');
 ok(!/colorgroup|basematerials/.test(byName['3D/3dmodel.model']||''),'el 3MF no debe traer colores estándar (Bambu Studio borraría los filamentos)');
 const zip=Buffer.from(await (await K.zip(files)).arrayBuffer());
 let off=0,n=0;while(zip.readUInt32LE(off)===0x04034b50){const method=zip.readUInt16LE(off+8),crc=zip.readUInt32LE(off+14),cs=zip.readUInt32LE(off+18),nl=zip.readUInt16LE(off+26),xl=zip.readUInt16LE(off+28);
  const raw=zip.subarray(off+30+nl+xl,off+30+nl+xl+cs),data=method===8?zlib.inflateRawSync(raw):raw;ok(K.crc32(new Uint8Array(data))===crc,'zip: CRC mal en '+zip.toString('utf8',off+30,off+30+nl));off+=30+nl+xl+cs;n++}
 ok(n===files.length,'zip: debía traer '+files.length+' archivos y trae '+n);
 console.log('3MF:',files.length,'archivos,',ex.length,'piezas con filamento, zip de',zip.length,'bytes');
 const stl=K.stl(M[0].mesh);ok(stl.byteLength===84+50*M[0].mesh.idx.length/3,'el STL no tiene el tamaño correcto');}

console.log(fails?'\n'+fails+' cosa(s) fallaron.':'\nTodo bien.');
process.exit(fails?1:0);
