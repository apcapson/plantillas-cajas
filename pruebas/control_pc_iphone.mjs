// Usa la app como lo haría un iPhone. Antes: python pruebas/pc_de_mentira.py
import assert from "node:assert";
import {createRequire} from "node:module";
const {chromium,devices}=createRequire(import.meta.url)("playwright");
const dir=process.argv[2];
const b=await chromium.launch();
const ctx=await b.newContext({...devices["iPhone 15"],colorScheme:process.argv[3]||"light"});
const p=await ctx.newPage();const errs=[];
p.on("pageerror",e=>errs.push(e.message));
p.on("console",m=>{if(m.type()=="error"&&!/fonts\.g|ERR_|401/.test(m.text()+m.location().url))errs.push(m.text())});
const enviados=[];p.on("websocket",w=>w.on("framesent",f=>enviados.push(String(f.payload))));
const foto=n=>dir&&p.screenshot({path:`${dir}/${n}.png`});
const ordenes=t=>enviados.map(x=>JSON.parse(x)).filter(x=>x.t==t);
await p.goto("http://127.0.0.1:8787/");
await p.fill("#codigo","mala");await p.click("#entrar button");
await p.waitForFunction(()=>document.querySelector("#entrar .err").textContent.includes("no es"));await foto("entrar");
await p.fill("#codigo","prueb aprue");await p.click("#entrar button");
await p.waitForFunction(()=>[...document.querySelectorAll(".mon img")].filter(i=>i.naturalWidth).length==3);await foto("pantallas");
await p.click(".mon:nth-child(2)");await p.waitForTimeout(900);
const pix=()=>p.evaluate(()=>{const c=document.querySelector("#lienzo canvas");return[...c.getContext("2d").getImageData(c.width*.42,c.height*.48,1,1).data]});
assert((await pix())[0]>180,"no se ve la pantalla");await foto("visor");
const r=await p.locator("#lienzo").boundingBox(),mx=r.x+r.width/2,my=r.y+r.height/2;
await p.touchscreen.tap(mx,my);await p.waitForTimeout(200);
let c=ordenes("clic").at(-1);assert(c.b=="left"&&Math.abs(c.x-.5)<.01&&Math.abs(c.y-.5)<.01,JSON.stringify(c));
const cdp=await ctx.newCDPSession(p);
const toque=(type,...pts)=>cdp.send("Input.dispatchTouchEvent",{type,touchPoints:pts.map(([x,y],id)=>({x,y,id}))});
// pellizcar acerca y pide solo el pedazo visible
await toque("touchStart",[mx-20,my],[mx+20,my]);for(let i=1;i<=8;i++)await toque("touchMove",[mx-20-i*8,my],[mx+20+i*8,my]);await toque("touchEnd");
await p.waitForTimeout(500);let v=ordenes("vista").at(-1);assert(v.w<.3&&v.px>1000,JSON.stringify(v));await foto("zoom");
const n=ordenes("clic").length;
// dejar el dedo = clic derecho
await toque("touchStart",[mx,my]);await p.waitForTimeout(700);await toque("touchEnd");
assert(ordenes("clic").length==n+1&&ordenes("clic").at(-1).b=="right");
// arrastrar
await p.click('#modos [data-k=left]');
await toque("touchStart",[mx,my]);for(let i=1;i<=5;i++){await toque("touchMove",[mx+i*12,my]);await p.waitForTimeout(30)}await toque("touchEnd");await p.waitForTimeout(100);
assert.deepEqual(ordenes("boton").map(x=>x.abajo),[true,false]);assert(ordenes("mover").at(-1).x>ordenes("boton")[0].x);
await p.click('#modos [data-k=rueda]');
await toque("touchStart",[mx,my]);for(let i=1;i<=5;i++)await toque("touchMove",[mx,my+i*12]);await toque("touchEnd");assert(ordenes("rueda").at(-1).d>0);
await p.click("#btec");await p.fill("#teclado textarea","hola ñ");await p.click("#teclado form button");await p.click("text=Laminar placa");await foto("teclado");
assert(ordenes("texto").at(-1).v=="hola ñ"&&ordenes("teclas").at(-1).v=="ctrl+r");
await p.click("#btec");
// pantalla completa girada: lo que tocas sigue cayendo donde es
await p.click("#modos [data-k=tocar]");await p.click("#mons button:nth-child(2)");await p.click("#bcomp");await p.waitForTimeout(700);
assert(await p.isHidden("#abajo")&&await p.isVisible("#flota"));await foto("completa");
const f=await p.locator("#lienzo").boundingBox();assert(f.width==393&&f.height>600,JSON.stringify(f));
const ancho=f.height>f.width*16/9?f.width*16/9:f.height; // largo de la imagen a lo alto del iPhone
await p.touchscreen.tap(f.width/2+ancho*9/16*.25,f.y+(f.height-ancho)/2+ancho*.1);await p.waitForTimeout(500);
c=ordenes("clic").at(-1);assert(c.b=="left"&&Math.abs(c.x-.1)<.01&&Math.abs(c.y-.25)<.01,JSON.stringify(c));
await p.click("#flota");await foto("completa_controles");
// modo mouse: mueve la flechita sin saltar y hace clic donde está
await p.click("#modos [data-k=mouse]");assert(await p.isHidden("#abajo"));
const k=ordenes("clic").length;
await toque("touchStart",[200,300]);for(let i=1;i<=5;i++){await toque("touchMove",[200,300+i*20]);await p.waitForTimeout(30)}await toque("touchEnd");await p.waitForTimeout(150);
const mv=ordenes("mover").at(-1);assert(mv.x>.2&&mv.x<.4&&Math.abs(mv.y-.25)<.01,JSON.stringify(mv));
assert(ordenes("clic").length==k);await p.touchscreen.tap(100,300);await p.waitForTimeout(100);
assert(ordenes("clic").at(-1).b=="left"&&!("x"in ordenes("clic").at(-1)));
// con teclado se endereza
await p.click("#flota");await p.click("#btec");await p.waitForTimeout(200);assert(!await p.evaluate(()=>document.querySelector("#visor").classList.contains("girada")));await foto("completa_teclado");
await p.click("text=Pasar a otro monitor");assert(ordenes("teclas").at(-1).v=="win+shift+right");
await p.click("#btec");
// monitor vertical con el iPhone parado: no se gira
await p.click("#mons button:nth-child(1)");await p.waitForTimeout(200);assert(!await p.evaluate(()=>document.querySelector("#visor").classList.contains("girada")));
await p.click("#salir");await p.click("nav [data-p=impresiones]");
await p.setInputFiles("#archivo",{name:"Llavero dragón.3mf",mimeType:"application/octet-stream",buffer:Buffer.alloc(2.4e6)});
await p.waitForSelector(".con button");await foto("impresiones");
await p.click(".con button");await p.waitForSelector("#visor:not([hidden])",{timeout:8000});
assert(await p.getAttribute("#mons button:nth-child(2)","aria-pressed")=="true","no fue al monitor del laminador");
await p.click("#salir");await p.click("nav [data-p=programas]");await p.waitForSelector(".estrella");await foto("programas");
await p.fill("#buscar","bloc");await p.click("#lista .n");await p.waitForSelector("#visor:not([hidden])",{timeout:8000});
assert(await p.getAttribute("#mons button:nth-child(3)","aria-pressed")=="true");
await p.setViewportSize({width:852,height:393});await p.waitForTimeout(500);await foto("acostado");
assert.deepEqual(errs,[]);console.log("bien");await b.close();
