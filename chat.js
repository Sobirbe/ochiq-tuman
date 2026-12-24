/* AI chat: interface, site-data tools and server connection.
   Everything visual lives in a shadow root, so page styles and the page
   translator cannot touch messages. All text is inserted as text, never HTML. */
(()=>{
"use strict";
const cfg=window.OT_AI||{},NS="http://www.w3.org/2000/svg",STORE="ot-chat";
const t=k=>window.OT?.t(k)??k,lang=()=>window.OT?.lang?.()??"uz";
const num=(v,o)=>window.OT?.format(v,o)??String(v);
const h=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null));return e};
const s=(tag,a,...kids)=>{const e=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(a))e.setAttribute(k,v);e.append(...kids);return e};
const ICON={chat:"M4 5.5h16v11H11l-4.5 3.5v-3.5H4zM8.5 13v-2.2M12 13V8.6M15.5 13v-3.4",close:"M6 6l12 12M18 6L6 18",send:"M12 19V5.5M6 11l6-6 6 6",stop:"M8 8h8v8H8z",fresh:"M12 5v14M5 12h14",wide:"M14 5h5v5M10 19H5v-5M19 5l-6 6M5 19l6-6",copy:"M9 9h10v10H9zM5 15V5h10"};
const icon=n=>s("svg",{viewBox:"0 0 24 24",class:"i","aria-hidden":"true"},s("path",{d:ICON[n]}));

/* ---------- Site data ---------- */
let loading=null,db=null;
function csv(text){
  const lines=text.replace(/^\uFEFF/,"").trim().split(/\r?\n/),cut=l=>{const o=[];let v="",q=false;for(const c of l){if(c==='"')q=!q;else if(c===","&&!q){o.push(v);v=""}else v+=c}o.push(v);return o};
  const head=cut(lines[0]);return lines.slice(1).map(l=>{const r=cut(l);return Object.fromEntries(head.map((k,i)=>[k,r[i]]))});
}
function load(){
  return loading??=Promise.all(["SIAT_panel.csv","ai_catalog.json","district_names.json"].map(f=>fetch("data/"+f).then(r=>{if(!r.ok)throw Error(f+" "+r.status);return f.endsWith("csv")?r.text().then(csv):r.json()})))
    .then(([panel,cat,names])=>{
      const rows=new Map();for(const r of panel){if(!rows.has(r.soato_code))rows.set(r.soato_code,[]);rows.get(r.soato_code).push(r)}
      for(const l of rows.values())l.sort((a,b)=>a.year-b.year);
      db={rows,cat,ind:new Map(cat.indicators.map(i=>[i.id,i])),dist:new Map(names.districts.map(d=>[d.soato_code,d])),reg:new Map(names.regions.map(r=>[r.code,r]))};return db;
    }).catch(e=>{loading=null;throw e});
}
const nameKey=()=>({uz:"name_uz_lat",cy:"name_uz_cyrl",ru:"name_ru",en:"name_en",kaa:"name_uz_lat"})[lang()]||"name_uz_lat";
const dName=c=>db.dist.get(c)?.[nameKey()]||c,rName=c=>(db.reg.get(c)?.[nameKey()]||c).replace(/\s+/g," ");
const iName=k=>db.ind.get(k).labels[{uz:"uz-Latn",cy:"uz-Cyrl",ru:"ru",en:"en",kaa:"kaa"}[lang()]]||db.ind.get(k).labels.en;
const val=(r,k)=>r&&r[k]!==undefined&&r[k].trim()!==""&&Number.isFinite(+r[k])?+r[k]:null;
const MAIN=["population","wage","unemployment","doctors_rate","water_share"];

function snapshot(k){
  const by=new Map();for(const[c,l]of db.rows)for(const r of l){const v=val(r,k);if(v===null)continue;if(!by.has(r.year))by.set(r.year,new Map());by.get(r.year).set(c,v)}
  const best=Math.max(...[...by.values()].map(m=>m.size)),year=Math.max(...[...by].filter(([,m])=>m.size>=best*.9).map(([y])=>+y));
  return{year,values:by.get(String(year))};
}
const needInd=k=>{if(!db.ind.has(k))throw Error("Unknown indicator: "+k+". Use an id from list_indicators.");return k};
const needDist=c=>{c=String(c);if(!db.rows.has(c))throw Error("Unknown soato: "+c+". Use find_districts first.");return c};
const plain=v=>v.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[‘’ʻʼ`´']/g,"");
const describe=k=>({indicator:k,label:iName(k),unit:db.ind.get(k).unit});
const place=c=>({soato:c,name:dName(c),region:rName(c.slice(0,4))});

/* Tools the AI may call. They run in the browser on published files only.
   Missing figures come back as null and must be reported as missing. */
const TOOLS={
  list_indicators:{description:"List all district indicators with id, label and unit. Call this when you are not sure which indicator id matches the question.",
    input_schema:{type:"object",properties:{},required:[],additionalProperties:false},
    run:()=>({indicators:[...db.ind.keys()].map(describe)})},
  find_districts:{description:"Find districts and cities by name in any script (Latin, Cyrillic, Russian, English). Returns SOATO codes needed by the other tools.",
    input_schema:{type:"object",properties:{query:{type:"string"}},required:["query"],additionalProperties:false},
    run:({query})=>{const q=plain(String(query)).trim();if(!q)throw Error("query is empty");
      return{districts:[...db.dist.values()].filter(d=>[d.name_uz_lat,d.name_uz_cyrl,d.name_ru,d.name_en].some(n=>n&&plain(n).includes(q))).slice(0,15).map(d=>place(d.soato_code))}}},
  get_district:{description:"Latest published values of the chosen indicators for one district, each with its year and national rank (1 = highest value, not best).",
    input_schema:{type:"object",properties:{soato:{type:"string"},indicators:{type:"array",items:{type:"string"}}},required:["soato"],additionalProperties:false},
    run:({soato,indicators})=>{const c=needDist(soato),keys=(indicators?.length?indicators:MAIN).slice(0,12).map(needInd);
      return{...place(c),values:keys.map(k=>{
        const r=[...db.rows.get(c)].reverse().find(r=>val(r,k)!==null);if(!r)return{...describe(k),value:null,year:null};
        const v=val(r,k),all=[...db.rows.values()].map(l=>val(l.find(x=>x.year===r.year),k)).filter(x=>x!==null);
        return{...describe(k),value:v,year:+r.year,rank:1+all.filter(x=>x>v).length,of:all.length};
      })}}},
  rank_districts:{description:"Districts with the highest or lowest values of one indicator, in the latest year with near-complete coverage. Optional region is a 4-digit code (first 4 digits of SOATO). tied_at_cutoff counts further districts sharing the last value shown.",
    input_schema:{type:"object",properties:{indicator:{type:"string"},order:{type:"string",enum:["highest","lowest"]},limit:{type:"integer"},region:{type:"string"}},required:["indicator","order"],additionalProperties:false},
    run:({indicator,order,limit=5,region})=>{const k=needInd(indicator);if(region&&!db.reg.has(String(region)))throw Error("Unknown region: "+region);
      const{year,values}=snapshot(k),sign=order==="lowest"?1:-1;
      const all=[...values].filter(([c])=>!region||c.startsWith(region)).sort((a,b)=>sign*(a[1]-b[1])),n=Math.max(1,Math.min(20,Math.trunc(+limit)||5)),top=all.slice(0,n);
      return{...describe(k),year,order:order==="lowest"?"lowest":"highest",region:region?rName(region):null,rows:top.map(([c,v])=>({...place(c),value:v})),tied_at_cutoff:all.slice(n).filter(x=>x[1]===top.at(-1)?.[1]).length,of:all.length}}},
  compare_districts:{description:"Compare 2 to 4 districts side by side. Each indicator uses the latest year in which every chosen district has a value.",
    input_schema:{type:"object",properties:{soato:{type:"array",items:{type:"string"}},indicators:{type:"array",items:{type:"string"}}},required:["soato"],additionalProperties:false},
    run:({soato,indicators})=>{if(!Array.isArray(soato)||soato.length<2||soato.length>4)throw Error("Give 2 to 4 soato codes");
      const cs=soato.map(needDist),keys=(indicators?.length?indicators:MAIN).slice(0,12).map(needInd);
      return{districts:cs.map(place),rows:keys.map(k=>{
        const years=cs.map(c=>new Map(db.rows.get(c).filter(r=>val(r,k)!==null).map(r=>[+r.year,val(r,k)]))),common=[...years[0].keys()].filter(y=>years.every(m=>m.has(y))),y=common.length?Math.max(...common):null;
        return{...describe(k),year:y,values:years.map(m=>y===null?null:m.get(y))};
      })}}},
  get_series:{description:"Yearly series of one indicator for 1 to 3 districts. boundary_breaks lists years when a district's borders changed: never describe a change across such a year as growth.",
    input_schema:{type:"object",properties:{soato:{type:"array",items:{type:"string"}},indicator:{type:"string"}},required:["soato","indicator"],additionalProperties:false},
    run:({soato,indicator})=>{if(!Array.isArray(soato)||!soato.length||soato.length>3)throw Error("Give 1 to 3 soato codes");const k=needInd(indicator);
      return{...describe(k),series:soato.map(needDist).map(c=>({...place(c),boundary_breaks:db.cat.boundary_breaks[c]||[],points:db.rows.get(c).filter(r=>val(r,k)!==null).map(r=>[+r.year,val(r,k)])}))}}}
};
async function runTool(name,input){await load();if(!Object.hasOwn(TOOLS,name))throw Error("Unknown tool: "+name);return TOOLS[name].run(input||{})}
window.OTChatTools={definitions:Object.entries(TOOLS).map(([name,x])=>({name,description:x.description,input_schema:x.input_schema})),run:runTool};

/* ---------- Result cards ---------- */
const link=(text,href)=>{const a=h("a","go",text);a.href=href;return a};
const profile=c=>"./?soato="+c+"&lang="+lang();
const CARDS={
  rank_districts(r){
    const max=Math.max(...r.rows.map(x=>Math.abs(x.value)))||1,ol=h("ol","rank");
    for(const x of r.rows){const a=h("a","",h("span","n",x.name,h("small","",x.region)),h("strong","",num(x.value))),b=h("span","bar",h("i"));b.firstChild.style.width=100*Math.abs(x.value)/max+"%";a.append(b);a.href=profile(x.soato);ol.append(h("li","",a))}
    return[h("h4","",r.label),h("p","sub",[r.year,t(r.order==="lowest"?"Lowest values":"Highest values"),r.region].filter(Boolean).join(" · ")),ol,
      r.tied_at_cutoff?h("p","sub",t("{n} more districts have the same value").replace("{n}",num(r.tied_at_cutoff))):null];
  },
  get_district(r){
    const g=h("div","facts");
    for(const v of r.values)g.append(h("div","",h("span","",v.label),h("strong","",v.value===null?"—":num(v.value)),h("small","",v.value===null?t("Ma’lumot yo‘q"):v.year+" · #"+v.rank+"/"+v.of)));
    return[h("h4","",r.name),h("p","sub",r.region),g,h("p","links",link(t("Tumanni ko‘rish"),profile(r.soato)))];
  },
  compare_districts(r){
    const tb=h("table","",h("thead","",h("tr","",h("th"),...r.districts.map(d=>h("th","",d.name))))),b=h("tbody");
    for(const x of r.rows)b.append(h("tr","",h("th","",x.label,h("small","",String(x.year??""))),...x.values.map(v=>h("td","",v===null?"—":num(v)))));
    tb.append(b);return[h("div","scroll",tb),h("p","links",...r.districts.map(d=>link(d.name,profile(d.soato))))];
  },
  get_series(r){
    const pts=r.series.flatMap(x=>x.points);if(!pts.length)return[h("h4","",r.label),h("p","sub",t("Ma’lumot yo‘q"))];
    const ys=pts.map(p=>p[0]),vs=pts.map(p=>p[1]),y0=Math.min(...ys),y1=Math.max(...ys),hi=Math.max(...vs,0),lo=Math.min(...vs,0);
    const X=y=>44+300*(y-y0)/Math.max(1,y1-y0),Y=v=>150-132*(v-lo)/((hi-lo)||1),svg=s("svg",{viewBox:"0 0 360 176",class:"line",role:"img","aria-label":r.label+" "+y0+"–"+y1});
    for(const q of[lo,(lo+hi)/2,hi])svg.append(s("line",{x1:44,x2:344,y1:Y(q),y2:Y(q),class:"grid"}),s("text",{x:38,y:Y(q)+4,"text-anchor":"end"},num(q,{notation:"compact",maximumFractionDigits:1})));
    svg.append(s("text",{x:44,y:170},String(y0)),s("text",{x:344,y:170,"text-anchor":"end"},String(y1)));
    let broke=[];
    r.series.forEach((x,i)=>{
      for(const y of x.boundary_breaks)if(y>=y0&&y<=y1){broke.push(y);svg.append(s("line",{x1:X(y),x2:X(y),y1:14,y2:150,class:"brk"}))}
      let d="",p=null;for(const[y,v]of x.points){d+=(p!==null&&y-p===1?"L":"M")+X(y).toFixed(1)+" "+Y(v).toFixed(1);p=y}
      svg.append(s("path",{d,class:"s"+i}));
      for(const[y,v]of x.points)svg.append(s("circle",{cx:X(y),cy:Y(v),r:3.2,class:"s"+i},s("title",{},x.name+", "+y+": "+num(v))));
    });
    const key=h("p","key",...r.series.map((x,i)=>h("span","k"+i,x.name+(x.points.length?" · "+num(x.points.at(-1)[1]):""))));
    return[h("h4","",r.label),h("p","sub",y0+"–"+y1),svg,key,...[...new Set(broke)].map(y=>h("p","sub warn",t("Chegara o‘zgarishi {year}: qator uzilishi, o‘sish emas").replace("{year}",y))),
      h("p","links",link(t("Historical Explorer"),"history.html?soato="+r.series[0].soato+"&lang="+lang()))];
  }
};
function card(name,result){const make=CARDS[name];if(!make)return null;return h("div","card",...make(result).filter(Boolean),h("p","src",t("Manba:")+" SIAT"))}

/* ---------- Answers without AI: plain look-ups ---------- */
const WORDS={population:["aholi","аҳоли","ахоли","населен","population","xalıq"],wage:["maosh","oylik","ish haqi","маош","ойлик","зарплат","wage","salar"],unemployment:["ishsiz","ишсиз","безработ","unemploy"],doctors_rate:["shifokor","vrach","шифокор","врач","doctor"],water_share:["suv","сув","вод","water"]};
function parse(text){
  const q=" "+plain(text).replace(/[^\p{L}\p{N}]+/gu," ").trim()+" ",has=w=>q.includes(" "+plain(w));
  let ind=Object.keys(WORDS).find(k=>WORDS[k].some(has))||null;
  if(!ind)for(const i of db.cat.indicators)for(const l of Object.values(i.labels)){const ws=plain(l).split(/[^\p{L}]+/u).filter(w=>w.length>4);if(ws.length&&ws.slice(0,2).every(w=>has(w.slice(0,Math.max(5,w.length-2))))){ind??=i.id}}
  const stem=n=>plain(n).replace(/(^| )(tumani|shahri|тумани|шаҳри|шахри|район|город|district|city)(?= |$)/g," ").trim();
  let rest=q;const found=[];
  const cand=[...db.dist.values()].flatMap(d=>[d.name_uz_lat,d.name_uz_cyrl,d.name_ru,d.name_en].filter(Boolean).flatMap(n=>[[plain(n),d.soato_code],[stem(n),d.soato_code]])).filter(x=>x[0].length>3).sort((a,b)=>b[0].length-a[0].length);
  const region=[...db.reg.values()].find(r=>[r.name_uz_lat,r.name_uz_cyrl,r.name_ru,r.name_en].some(n=>n&&q.includes(" "+plain(n).replace(/\s+/g," "))))?.code;
  if(!region)for(const[n,c]of cand)if(found.length<4&&!found.includes(c)&&rest.includes(" "+n)){found.push(c);rest=rest.replace(n," ")}
  const low=/ (eng past|eng kam|энг паст|энг кам|самы[йе] низк|наименьш|lowest|least|eń tómen)/.test(q);
  const time=/(dinamik|yillar|динамик|йиллар|годам|trend|over time|tarix|ozgar)/.test(q);
  if(found.length>1&&time&&ind)return["get_series",{soato:found.slice(0,3),indicator:ind}];
  if(found.length>1)return["compare_districts",{soato:found,...(ind&&{indicators:[...new Set([ind,...MAIN])]})}];
  if(found.length===1)return time?["get_series",{soato:found,indicator:ind||"population"}]:["get_district",{soato:found[0],...(ind&&{indicators:[...new Set([ind,...MAIN])]})}];
  if(ind)return["rank_districts",{indicator:ind,order:low?"lowest":"highest",limit:5,...(region&&{region})}];
  return null;
}

/* ---------- Conversation state ---------- */
let log=[],convo=null,busy=null;
try{const o=JSON.parse(sessionStorage.getItem(STORE)||"null");if(o){log=o.log;convo=o.convo}}catch{}
const save=()=>{try{sessionStorage.setItem(STORE,JSON.stringify({log:log.slice(-40),convo}))}catch{}};

/* ---------- Interface ---------- */
const host=document.createElement("div");host.id="ot-chat";document.body.append(host);
const root=host.attachShadow({mode:"open"}),css=h("link");css.rel="stylesheet";css.href="chat.css";
const wrap=h("div","wrap");wrap.hidden=true;css.onload=()=>{wrap.hidden=false};root.append(css,wrap);
const btn=(cls,ic,fn)=>{const b=h("button",cls,icon(ic));b.type="button";b.addEventListener("click",fn);return b};
const fabText=h("span"),fab=btn("fab","chat",()=>open());fab.append(fabText);
const title=h("h2"),state=h("p","state"),stateText=h("span");state.append(h("i"),stateText);
const bNew=btn("tool","fresh",()=>{busy?.abort();log=[];convo=null;save();render();box.focus()}),bWide=btn("tool wide","wide",()=>{const on=panel.classList.toggle("big");bWide.setAttribute("aria-pressed",String(on))}),bClose=btn("tool","close",()=>close());
const feed=h("div","feed");feed.setAttribute("role","log");feed.setAttribute("aria-live","polite");
const box=h("textarea");box.rows=1;box.maxLength=2000;
const send=btn("send","send",()=>busy?busy.abort():submit()),note=h("p","note");
const form=h("div","composer",box,send);
const panel=h("section","panel",h("header","",h("span","mark",icon("chat")),h("div","ttl",title,state),bNew,bWide,bClose),feed,h("div","foot",form,note));
panel.setAttribute("role","dialog");panel.hidden=true;wrap.append(fab,panel);

const here=()=>{for(const id of["district","a"]){const v=document.getElementById(id)?.value;if(v&&(document.getElementById(id).closest("[hidden]")===null)&&!document.body.classList.contains("landing"))return v}return new URLSearchParams(location.search).get("soato")};
function ideas(){
  const c=db.dist.has(here())?here():[...db.dist.values()].find(d=>d.name_uz_lat==="Samarqand shahri")?.soato_code,peer=[...db.dist.keys()].find(x=>x.startsWith(c.slice(0,4))&&x!==c);
  const k=document.getElementById("bandtitle")&&db.ind.has(document.getElementById("indicator")?.value)?document.getElementById("indicator").value:"wage";
  return[
    [iName(k)+": "+t("Highest values").toLowerCase(),["rank_districts",{indicator:k,order:"highest",limit:5}]],
    [dName(c)+": "+t("Asosiy ko‘rsatkichlar").toLowerCase(),["get_district",{soato:c}]],
    [t("Compare")+": "+dName(c)+", "+dName(peer),["compare_districts",{soato:[c,peer]}]],
    [dName(c)+": "+t("Aholi soni dinamikasi").toLowerCase(),["get_series",{soato:[c],indicator:"population"}]]
  ];
}
function chips(){const d=h("div","ideas");for(const[text,call]of ideas()){const b=h("button","",text);b.type="button";b.addEventListener("click",()=>ask(text,call));d.append(b)}return d}

/* Small safe Markdown subset: paragraphs, "- " / "1. " lists and **bold**. */
function rich(text){
  const out=h("div","text"),line=(e,str)=>{str.split(/(\*\*[^*]+\*\*)/).forEach(p=>e.append(p.startsWith("**")&&p.endsWith("**")&&p.length>4?h("b","",p.slice(2,-2)):p));return e};
  for(const block of text.split(/\n{2,}/)){let list=null,p=null;
    for(const l of block.split("\n")){const m=l.match(/^\s*(?:([-*•])|\d+[.)])\s+(.*)/);
      if(m){p=null;const tag=m[1]?"ul":"ol";if(list?.localName!==tag){list=h(tag);out.append(list)}list.append(line(h("li"),m[2]))}
      else if(l.trim()){list=null;if(p)p.append(h("br"));else{p=h("p");out.append(p)}line(p,l.replace(/^#+\s*/,""))}}}
  return out;
}
async function bubble(m){
  if(m.role==="user")return h("div","msg user",h("p","",m.text));
  const e=h("div","msg bot");if(m.key)e.append(rich(t(m.key)));if(m.text)e.append(rich(m.text));
  for(const[n,i]of m.calls||[])try{const c=card(n,await runTool(n,i));if(c)e.append(c)}catch{}
  if(m.ideas)e.append(chips());
  if(m.error){const b=h("button","retry",t("Try again"));b.type="button";b.addEventListener("click",async()=>{if(busy)return;const q=log.findLast(x=>x.role==="user");log=log.slice(0,log.lastIndexOf(q));await render();ask(q.text,q.call)});e.classList.add("err");e.append(b)}
  else if(m.text){const b=btn("copy","copy",async()=>{try{await navigator.clipboard.writeText(m.text);b.classList.add("ok")}catch{}});b.setAttribute("aria-label",t("Copy answer"));b.title=t("Copy answer");e.append(b)}
  return e;
}
const down=()=>{feed.scrollTop=feed.scrollHeight};
let turn=0;
async function render(){
  const id=++turn;
  fabText.textContent=title.textContent=t("AI assistant");panel.setAttribute("aria-label",t("AI assistant"));fab.setAttribute("aria-label",t("AI assistant"));
  stateText.textContent=t(cfg.endpoint?"Works with this site’s data":"AI not connected · site data only");state.classList.toggle("off",!cfg.endpoint);
  box.placeholder=t("Ask about a district or an indicator");box.setAttribute("aria-label",box.placeholder);
  note.textContent=t(cfg.endpoint?"AI can make mistakes. Check important figures against the source.":"Every figure is shown with its year and source.");
  for(const[b,k]of[[bNew,"New chat"],[bWide,"Expand"],[bClose,"Close"]]){b.setAttribute("aria-label",t(k));b.title=t(k)}
  setBusy(busy);
  if(panel.hidden)return;
  try{await load()}catch{if(id===turn)feed.replaceChildren(h("div","msg bot err",rich(t("Unable to load data."))));return}
  const items=log.length?await Promise.all(log.map(bubble)):[h("div","hello",h("h3","",t("What would you like to know about the districts?")),h("p","",t("Name a district, choose an indicator, or start with one of these questions.")),chips())];
  if(id!==turn)return;feed.replaceChildren(...items);if(log.length)down();
}
function setBusy(c){busy=c;send.replaceChildren(icon(c?"stop":"send"));send.classList.toggle("on",!!c);send.setAttribute("aria-label",t(c?"Stop":"Send"));send.title=t(c?"Stop":"Send");send.disabled=!c&&!box.value.trim()}
const grow=()=>{box.style.height="auto";box.style.height=Math.min(box.scrollHeight,140)+"px";setBusy(busy)};
box.addEventListener("input",grow);
box.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!busy)submit()}});
panel.addEventListener("keydown",e=>{if(e.key==="Escape"){e.stopPropagation();close()}});
function submit(){const q=box.value.trim();if(!q||busy)return;box.value="";grow();ask(q)}
function open(q){panel.hidden=false;fab.hidden=true;document.documentElement.classList.add("ot-chat-open");const r=render();if(q)r.then(()=>ask(q));else box.focus()}
function close(){panel.hidden=true;fab.hidden=false;document.documentElement.classList.remove("ot-chat-open");fab.focus()}

async function ask(text,call){
  if(busy)return;
  const ctl=new AbortController();setBusy(ctl);
  if(!log.length)feed.replaceChildren();
  const user={role:"user",text,call},bot={role:"bot",text:"",calls:[]};log.push(user);feed.append(await bubble(user));
  const wait=h("div","msg bot wait",h("span","dots",h("i"),h("i"),h("i")),h("span","sr",t("Looking up the data…")));feed.append(wait);down();
  try{
    await load();
    if(cfg.endpoint)await remote(text,bot,ctl.signal,wait);
    else{const c=call||parse(text);if(c){bot.key="Found in the site’s data:";bot.calls.push(c)}else{bot.key="AI is not connected yet, so I can only look up a district or an indicator by name. For example:";bot.ideas=true}}
  }catch(e){if(e.name==="AbortError"){if(!bot.text&&!bot.calls.length)bot.key="Stopped."}else{bot.error=true;bot.key="The answer could not be loaded. Check the connection and try again."}}
  setBusy(null);if(!log.includes(user))return; // a new chat was started meanwhile
  log.push(bot);save();
  if(!panel.hidden){wait.replaceWith(await bubble(bot));down()}
}
/* Server protocol: newline-delimited JSON events, see docs/AI_CHAT.md. */
async function remote(text,bot,signal,live){
  let body={message:text};
  for(let round=0;round<8;round++){
    const res=await fetch(cfg.endpoint,{method:"POST",signal,headers:{"Content-Type":"application/json"},body:JSON.stringify({conversation_id:convo,lang:lang(),context:{page:location.pathname.split("/").pop()||"index.html",soato:here()||null},...body})});
    if(!res.ok||!res.body)throw Error("HTTP "+res.status);
    const calls=[],reader=res.body.pipeThrough(new TextDecoderStream()).getReader();let buf="",ended=false;
    const handle=line=>{if(!line.trim())return;const ev=JSON.parse(line);
      if(ev.type==="start")convo=ev.conversation_id;
      else if(ev.type==="text"){bot.text+=ev.text;live.className="msg bot";live.replaceChildren(rich(bot.text));down()}
      else if(ev.type==="tool_call")calls.push(ev);
      else if(ev.type==="error")throw Error(ev.message||"server");
      else if(ev.type==="done")ended=true};
    for(;;){const{value,done}=await reader.read();if(done)break;buf+=value;const l=buf.split("\n");buf=l.pop();l.forEach(handle)}
    handle(buf);
    if(!ended)throw Error("Connection closed early");
    if(!calls.length)return;
    const results=[];
    for(const c of calls)try{const r=await runTool(c.name,c.input);results.push({id:c.id,result:r});if(CARDS[c.name])bot.calls.push([c.name,c.input])}catch(e){results.push({id:c.id,is_error:true,result:e.message})}
    if(bot.text)bot.text+="\n\n";
    body={tool_results:results};
  }
  throw Error("Too many tool rounds");
}

/* Question field on the home page */
const tasks=document.querySelector("#landing .tasks");
if(tasks){
  const f=h("form","askbar fx"),i=h("input"),b=h("button","",t("Ask")),l=h("label","",t("AI assistant"));
  i.type="text";i.id="askinput";i.maxLength=2000;i.autocomplete="off";l.htmlFor="askinput";b.type="submit";f.append(l,i,b);tasks.before(f);
  const words=()=>{l.textContent=t("AI assistant");b.textContent=t("Ask");i.placeholder=i.dataset.i18nPh=t("Ask about a district or an indicator")};words();
  window.addEventListener("ot-language-change",words);
  f.addEventListener("submit",e=>{e.preventDefault();const q=i.value.trim();i.value="";open(q)});
}
window.addEventListener("ot-language-change",render);
window.OTChat={open,close};render();
})();
