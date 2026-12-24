/* Visual layer over the published figures: landing choropleth, indicator cards,
   chart axes and pointer read-outs. It only draws values the page already
   holds; missing values stay missing and are never drawn as zero. */
(()=>{
"use strict";
const $id=id=>document.getElementById(id),NS="http://www.w3.org/2000/svg";
const t=k=>window.OT?.t(k)??k;
const num=(v,o)=>window.OT?.format(v,o)??String(v);
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
const sv=(tag,attrs,text)=>{const e=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;return e};
const printCss=el("style");printCss.media="print";printCss.textContent=".fx{display:none!important}";document.head.append(printCss);

const tip=el("div","maptip fx");tip.hidden=true;document.body.append(tip);
function showTip(text,x,y){
  tip.textContent=text;tip.hidden=false;
  tip.style.left=Math.max(8,Math.min(x+14,innerWidth-tip.offsetWidth-8))+"px";
  tip.style.top=Math.max(8,y-tip.offsetHeight-12)+"px";
}
/* Pointer read-out for a line chart: points are [x, y, text] in viewBox units. */
function readout(svg,getPoints,top,bottom){
  svg.addEventListener("pointermove",e=>{
    const pts=getPoints();if(!pts.length)return;
    const m=svg.getScreenCTM();if(!m)return;
    const x=(e.clientX-m.e)/m.a,p=pts.reduce((a,b)=>Math.abs(b[0]-x)<Math.abs(a[0]-x)?b:a);
    let g=svg.querySelector(".cursor");
    if(!g){g=sv("g",{class:"cursor fx","pointer-events":"none"});g.append(sv("line",{y1:top,y2:bottom}),sv("circle",{r:5}));svg.append(g)}
    const line=g.firstChild,dot=g.lastChild;
    line.setAttribute("x1",p[0]);line.setAttribute("x2",p[0]);
    dot.setAttribute("cx",p[0]);dot.setAttribute("cy",p[1]??-50);
    showTip(p[2],e.clientX,e.clientY);
  });
  svg.addEventListener("pointerleave",()=>{svg.querySelector(".cursor")?.remove();tip.hidden=true});
}

/* ---------- Home page ---------- */
if($id("landing")&&typeof groups!=="undefined"){
  const KEYS=["population","wage","unemployment","doctors_rate","water_share"];
  const RAMP=["#1f6572","#2f8a93","#63b3ae","#a9d8c2","#f7edbd"];
  const lmap=$id("landingmap");
  let key="population";
  const label=k=>t(labels[k]);

  const chips=el("div","chips fx");chips.setAttribute("role","group");
  const legend=el("div","livelegend fx");
  const stage=el("div","stage");lmap.before(stage);stage.append(chips,lmap,legend);
  const tops=el("section","tops fx");$id("landing").after(tops);

  /* Latest year in which nearly all districts that ever report have a value. */
  function snapshot(k){
    const byYear=new Map();
    for(const[code,rows]of groups)for(const r of rows)if(valid(r[k])){
      const y=Number(r.year);if(!byYear.has(y))byYear.set(y,new Map());byYear.get(y).set(code,Number(r[k]));
    }
    const best=Math.max(0,...[...byYear.values()].map(m=>m.size));
    const year=Math.max(...[...byYear].filter(([,m])=>m.size>=best*.9).map(([y])=>y));
    return{year,values:byYear.get(year)||new Map()};
  }
  function paint(){
    if(!groups.size)return;
    chips.replaceChildren(...KEYS.map(k=>{
      const b=el("button","",label(k));b.type="button";b.setAttribute("aria-pressed",String(k===key));
      b.addEventListener("click",()=>{key=k;paint();chips.querySelector("[aria-pressed=true]").focus()});return b;
    }));
    const{year,values}=snapshot(key),sorted=[...values.values()].sort((a,b)=>a-b);
    if(!sorted.length)return;
    const cuts=[.2,.4,.6,.8].map(q=>sorted[Math.min(sorted.length-1,Math.floor(q*sorted.length))]);
    const cls=v=>cuts.filter(c=>v>=c).length;
    const paths=[...lmap.children].filter(p=>p.tagName==="path");
    (geoFeatures||[]).forEach((f,i)=>{
      const p=paths[i];if(!p)return;
      const codes=f.properties.map_group.split("+"),have=codes.filter(c=>values.has(c));
      const classes=new Set(have.map(c=>cls(values.get(c))));
      /* One polygon covers two districts: colour it only when they agree. */
      p.style.fill=have.length===codes.length&&classes.size===1?RAMP[[...classes][0]]:"#6d8791";
      p.dataset.name=codes.map(c=>districtName(c)+" · "+regionName(c.slice(0,4))+"\n"+label(key)+": "+(values.has(c)?num(values.get(c)):t("Ma’lumot yo‘q"))+" · "+year).join("\n");
      p.querySelector("title")?.remove();
    });
    const short=v=>num(v,Math.abs(v)>=10000?{notation:"compact",maximumFractionDigits:1}:{maximumFractionDigits:1});
    legend.replaceChildren(el("b","",label(key)+" · "+year));
    const scale=el("div","scale");
    RAMP.forEach((c,i)=>{
      const s=el("span"),sw=el("i");sw.style.background=c;
      s.append(sw,i===0?"< "+short(cuts[0]):i===4?"≥ "+short(cuts[3]):short(cuts[i-1])+"–"+short(cuts[i]));scale.append(s);
    });
    legend.append(scale);

    const order=[...values].sort((a,b)=>b[1]-a[1]),max=Math.max(...sorted.map(Math.abs))||1;
    const board=(title,list)=>{
      const box=el("div");box.append(el("h3","",t(title)));const ol=el("ol");
      for(const[code,v]of list){
        const li=el("li"),b=el("button");b.type="button";
        const name=el("span","n",districtName(code));name.append(el("small","",regionName(code.slice(0,4))));
        const bar=el("span","bar"),fill=el("i");fill.style.width=100*Math.abs(v)/max+"%";bar.append(fill);
        b.append(name,bar,el("strong","",num(v)));b.addEventListener("click",()=>window.openDistrict?.(code));
        li.append(b);ol.append(li);
      }
      box.append(ol);return box;
    };
    const h=el("h2","",label(key)+" · "+year),cols=el("div","cols");
    cols.append(board("Highest values",order.slice(0,5)),board("Lowest values",order.slice(-5).reverse()));
    tops.replaceChildren(h,cols);
  }
  new MutationObserver(paint).observe(lmap,{childList:true});
  new MutationObserver(paint).observe($id("district"),{childList:true});
  window.addEventListener("ot-language-change",()=>requestAnimationFrame(paint));

  /* ---------- District profile ---------- */
  const rowsOf=()=>groups.get($id("district").value)||[];
  const series=k=>rowsOf().filter(r=>valid(r[k])).map(r=>[Number(r.year),Number(r[k])]).sort((a,b)=>a[0]-b[0]);
  const breaks=()=>(typeof HIST!=="undefined"&&HIST.breaks?.[$id("district").value])||[];

  function spark(k,W=240){
    const pts=series(k);if(pts.length<3)return null;
    const y0=pts[0][0],y1=pts.at(-1)[0],vs=pts.map(p=>p[1]),lo=Math.min(...vs),hi=Math.max(...vs);
    const X=y=>6+(W-12)*(y-y0)/(y1-y0),Y=v=>hi===lo?24:40-32*(v-lo)/(hi-lo);
    const svg=sv("svg",{viewBox:"0 0 "+W+" 60",class:"spark fx",role:"img","aria-label":label(k)+" "+y0+"–"+y1});
    for(const y of breaks())if(y>y0&&y<=y1){
      const l=sv("line",{x1:X(y),x2:X(y),y1:4,y2:44,class:"brk"});
      l.append(sv("title",{},t("Chegara o‘zgarishi {year}: qator uzilishi, o‘sish emas").replace("{year}",y)));svg.append(l);
    }
    /* A missing year breaks the line instead of being bridged. */
    let d="",prev=null;for(const[y,v]of pts){d+=(prev!==null&&y-prev===1?"L":"M")+X(y).toFixed(1)+" "+Y(v).toFixed(1);prev=y}
    svg.append(sv("path",{d}),sv("circle",{cx:X(y1),cy:Y(vs.at(-1)),r:3.5}),
      sv("text",{x:6,y:57},y0),sv("text",{x:W-6,y:57,"text-anchor":"end"},y1));
    readout(svg,()=>pts.map(([y,v])=>[X(y),Y(v),y+": "+num(v)]),4,44);
    return svg;
  }
  function decorateCards(){
    for(const tr of document.querySelectorAll("tr[data-k]")){
      const k=tr.dataset.k,td=tr.children[2];if(!td||td.querySelector(".fx"))continue;
      const last=series(k).at(-1),line=td.querySelector(".bench"),s=spark(k,tr.matches("#highlights tr:first-child")?500:240);
      if(s)td.insertBefore(s,line);
      const b=last&&bench(k,last[0],last[1]);
      if(b&&Number.isFinite(b.pct)){
        const track=el("div","pos fx"),dot=el("i");dot.style.left=b.pct+"%";track.append(dot);
        track.setAttribute("role","img");track.title=t("Position among districts")+": #"+b.rank+"/"+b.n;track.setAttribute("aria-label",track.title);
        td.insertBefore(track,line);
      }
    }
  }
  function ring(){
    const box=$id("compblock"),score=typeof COMP!=="undefined"?COMP.districts[$id("district").value]?.score:null;
    if(!box||score==null||box.querySelector(".ring"))return;
    const c=2*Math.PI*52,svg=sv("svg",{viewBox:"0 0 130 130",class:"ring fx","aria-hidden":"true"});
    svg.append(sv("circle",{cx:65,cy:65,r:52,class:"bg"}),
      sv("circle",{cx:65,cy:65,r:52,class:"fg",transform:"rotate(-90 65 65)","stroke-dasharray":c*score/100+" "+c}),
      sv("text",{x:65,y:73,"text-anchor":"middle"},num(score,{maximumFractionDigits:1})),
      sv("text",{x:65,y:90,"text-anchor":"middle",class:"of"},"/ 100"));
    box.prepend(svg);
  }
  /* Axes for the population chart, using the same scale as the page's own line. */
  let popPoints=[];
  function popAxes(){
    const svg=$id("chart"),pts=series("population");popPoints=[];if(!svg||!pts.length||svg.querySelector(".axes"))return;
    const proj=typeof PROJ!=="undefined"?PROJ.districts[$id("district").value]:null;
    const max=Math.max(...pts.map(p=>p[1]),proj?proj.series.at(-1)[2]:1,1),y0=pts[0][0],end=proj?2035:pts.at(-1)[0],span=Math.max(1,end-y0);
    const X=y=>20+560*(y-y0)/span,Y=v=>160-140*v/max;
    svg.setAttribute("viewBox","-30 0 640 180");
    const g=sv("g",{class:"axes fx"});
    for(const q of[0,.5,1]){
      g.append(sv("line",{x1:20,x2:580,y1:Y(max*q),y2:Y(max*q)}));
      if(q)g.append(sv("text",{x:14,y:Y(max*q)+4,"text-anchor":"end"},num(max*q,{notation:"compact",maximumFractionDigits:1})));
    }
    for(let y=y0;y<=end-(proj?1:0);y+=5)g.append(sv("text",{x:X(y),y:175,"text-anchor":"middle"},y));
    g.append(sv("path",{class:"area",d:"M"+pts.map(p=>X(p[0])+" "+Y(p[1])).join("L")+"L"+X(pts.at(-1)[0])+" 160L"+X(y0)+" 160Z"}));
    svg.prepend(g);
    popPoints=pts.map(([y,v])=>[X(y),Y(v),y+": "+num(v)]);
    if(proj)proj.series.forEach((s,i)=>popPoints.push([X(2027+i),Y(s[1]),(2027+i)+": "+num(s[1])+" ("+num(s[0])+"–"+num(s[2])+")\n"+t("Prognoz — kuzatuv emas")]));
  }
  readout($id("chart"),()=>popPoints,14,160);
  const cmp=el("a","comparelink fx");$id("maplink").parentNode.after(cmp);
  function profile(){
    decorateCards();ring();popAxes();
    cmp.textContent=t("Compare with another district");cmp.href="history.html?soato="+encodeURIComponent($id("district").value);
  }
  new MutationObserver(profile).observe($id("cards"),{childList:true});
  /* If the boundaries arrived before language.js, the Aral context was skipped. */
  if(geoFeatures&&!lmap.querySelector(".aral-context")){drawLandingMap();drawLocator()}
  paint();if(groups.size)profile();
}

/* ---------- Thematic map page: say what is on the map ---------- */
if($id("bandtitle")){
  const update=()=>{
    const i=$id("indicator"),y=$id("year");
    $id("bandtitle").textContent=i.selectedOptions[0]?.textContent||t("Map");
    $id("bandyear").textContent=y.selectedOptions[0]?.textContent||"";
    const rows=[...document.querySelectorAll("#ranking tr[data-v]")],vs=rows.map(r=>Number(r.dataset.v)),max=Math.max(0,...vs);
    /* Bars need a common zero, so they are skipped when values go below it. */
    const ok=max>0&&Math.min(...vs)>=0;
    rows.forEach((r,j)=>r.style.setProperty("--w",ok?100*vs[j]/max+"%":"0%"));
  };
  const slider=$id("yearslider"),fill=()=>slider.style.setProperty("--p",100*(slider.value-slider.min)/Math.max(1,slider.max-slider.min)+"%");
  slider.addEventListener("input",fill);
  new MutationObserver(()=>{update();fill()}).observe($id("ranking"),{childList:true});
  window.addEventListener("ot-language-change",()=>requestAnimationFrame(update));
  update();
}

/* ---------- Historical page ---------- */
if($id("histchartpage")){
  const svg=$id("chart");
  readout(svg,()=>{
    const names=[...document.querySelectorAll("#head th")].slice(1).map(x=>x.textContent),rows=[...document.querySelectorAll("#body tr")];
    return rows.map((r,i)=>[75+650*i/Math.max(1,rows.length-1),null,r.children[0].textContent+"\n"+names.map((n,j)=>n+": "+r.children[j+1].textContent).join("\n")]);
  },30,280);
}

/* Topic tabs. The page rebuilds the buttons on every change, so the marker is
   drawn on the bar itself and slides from the old place to the new one. */
{
  const bar=$id("sectorbar");
  if(bar){
    bar.setAttribute("role","tablist");
    let refocus=0,placed=false;
    const edges=()=>{const m=bar.scrollWidth-bar.clientWidth;bar.classList.toggle("more-l",bar.scrollLeft>4);bar.classList.toggle("more-r",bar.scrollLeft<m-4)};
    const place=()=>{
      const a=bar.querySelector("button.active");bar.classList.toggle("slides",!!a&&a.offsetWidth>0);if(!a||!a.offsetWidth)return;
      bar.style.setProperty("--x",a.offsetLeft+"px");bar.style.setProperty("--w",a.offsetWidth+"px");
      for(const b of bar.children)b.tabIndex=b===a?0:-1;
      const to=a.offsetLeft-(bar.clientWidth-a.offsetWidth)/2,calm=matchMedia("(prefers-reduced-motion:reduce)").matches;
      if(bar.scrollWidth>bar.clientWidth)bar.scrollTo({left:to,behavior:placed&&!calm?"smooth":"instant"});
      if(!placed){placed=true;requestAnimationFrame(()=>requestAnimationFrame(()=>bar.classList.add("moves")))}
      if(performance.now()<refocus&&document.activeElement===document.body)a.focus({preventScroll:true}); // the rebuild dropped focus
      edges();
    };
    bar.addEventListener("click",e=>{if(e.target.closest("button"))refocus=performance.now()+1500},true);
    bar.addEventListener("keydown",e=>{
      const all=[...bar.querySelectorAll("button")],i=all.indexOf(document.activeElement);if(i<0)return;
      const n={ArrowRight:(i+1)%all.length,ArrowLeft:(i-1+all.length)%all.length,Home:0,End:all.length-1}[e.key];
      if(n===undefined)return;e.preventDefault();all[n].click();
    });
    bar.addEventListener("scroll",edges,{passive:true});
    new MutationObserver(place).observe(bar,{childList:true});new ResizeObserver(place).observe(bar);place();
  }
}
})();
