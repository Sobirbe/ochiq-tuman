/* District profile details and report options. Reads the data the main page has
   already loaded (groups, labels, SERIES_NOTES, HIST); adds no new indicators. */
(()=>{
const $=id=>document.getElementById(id);
const T=(k,v={})=>Object.entries(v).reduce((s,[a,b])=>s.replace("{"+a+"}",b),window.OT?.t(k)??k);
const num=(v,d=1)=>window.OT?.format(v,{maximumFractionDigits:d})??String(v);
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const KEYS=["population","wage","unemployment","enterprises_rate","retail_pc","doctors_rate","beds_rate","water_share"];
const PERCENT=new Set(["unemployment","water_share"]);
const observed=r=>r!=null&&String(r).trim()!==""&&Number.isFinite(Number(r));
const rowsOf=code=>groups.get(code)??[];
const seriesOf=(code,k)=>rowsOf(code).filter(r=>observed(r[k])).map(r=>[Number(r.year),Number(r[k])]);
const unit=k=>k==="unemployment"||k==="water_share"?"%":k==="wage"||k==="retail_pc"?" "+T("söm"):"";
const updated=()=>Object.values(window.OT_SIAT_UPDATED??{}).sort().at(-1);
const dmy=s=>s?s.split("-").reverse().join("."):"";

/* A change is shown only between two consecutive years that can be compared. */
function change(code,k){
  const s=seriesOf(code,k);if(s.length<2)return null;
  const [y1,v1]=s.at(-1),[y0,v0]=s.at(-2);
  if(y1-y0!==1||(k==="doctors_rate"&&y1===2025)||(k==="unemployment"&&y0<2018&&y1>=2018)||(HIST.breaks[code]??[]).includes(y1)||(!PERCENT.has(k)&&!v0))return {text:T("Not compared with the previous year")};
  const d=PERCENT.has(k)?v1-v0:(v1/v0-1)*100,sign=d>0?"+":"";
  return {text:T(PERCENT.has(k)?"{x} percentage points since {year}":"{x}% since {year}",{x:sign+num(d),year:y0})};
}

/* Where each headline figure comes from, in the order the tiles are drawn. */
const TILES=[
  ["Official statistic","SIAT (National Statistics Committee), resident population."],
  ["Estimate","Calculated from research boundaries, not an official cadastral area."],
  ["Estimate","Official population divided by the estimated area."],
  ["Computed","Rank of the official population among districts and cities observed in the same year."]];

function header(code){
  let meta=$("pmeta");
  if(!meta){meta=el("p");meta.id="pmeta";$("soatoline").before(meta)}
  const text=[code.slice(4,5)==="4"?T("City"):T("District"),updated()?T("Data updated {date}",{date:dmy(updated())}):""].filter(Boolean).join(" · ");
  if(meta.textContent!==text)meta.textContent=text;
}
function tiles(){
  [...$("cards").children].slice(0,4).forEach((tile,i)=>{
    let box=tile.querySelector("details");
    if(!box){box=el("details",null,"tilesrc");box.append(el("summary"),el("p"));tile.append(box)}
    const [status,source]=TILES[i],a=box.firstChild,b=box.lastChild;
    if(a.textContent!==T(status))a.textContent=T(status);
    if(b.textContent!==T(source))b.textContent=T(source);
  });
}
function highlights(code){
  const rows=[...$("highlights")?.querySelectorAll("tr")??[]].filter(tr=>tr.children.length===3&&tr.children[0].tagName==="TD");
  const keys=window.OT_HIGHLIGHTS??[];
  rows.forEach((tr,i)=>{
    const c=keys[i]&&change(code,keys[i]);if(!c)return;
    let d=tr.children[2].querySelector(".change");
    if(!d){d=el("div",null,"change");tr.children[2].append(d)}
    if(d.textContent!==c.text)d.textContent=c.text;
  });
}
function popTable(code){
  const chart=$("chart");if(!chart)return;
  let box=$("popdata");
  if(!box){box=el("details");box.id="popdata";chart.parentElement.append(box)}
  const key=code+(window.OT?.lang()??"");
  if(box.dataset.key===key)return;
  const s=seriesOf(code,"population");if(!s.length)return;
  box.dataset.key=key;
  const table=el("table"),head=el("tr");
  for(const h of ["Year","Resident population","Note"])head.append(el("th",T(h)));
  table.append(head);
  for(const [y,v] of s){
    const tr=el("tr");
    tr.append(el("td",y),el("td",num(v,0)),el("td",(HIST.breaks[code]??[]).includes(y)?T("Boundary change: series break"):""));
    table.append(tr);
  }
  const link=el("button",T("Download CSV"));link.type="button";
  link.onclick=()=>save("population_"+code+".csv",[["soato_code","year","population","boundary_break"],...s.map(([y,v])=>[code,y,v,(HIST.breaks[code]??[]).includes(y)?1:0])]);
  box.replaceChildren(el("summary",T("Data table")),table,link);
}
function save(name,rows){
  const csv=rows.map(r=>r.map(c=>/[",\n]/.test(c)?'"'+String(c).replaceAll('"','""')+'"':c).join(",")).join("\n");
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\ufeff"+csv],{type:"text/csv;charset=utf-8"}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}

let queued=false;
function refresh(){
  if(queued)return;queued=true;
  requestAnimationFrame(()=>{
    queued=false;const code=$("district")?.value;if(!code)return;
    header(code);tiles();
    if(groups.size){highlights(code);popTable(code)}
  });
}
for(const id of ["cards","highlights","chart","name"]){const n=$(id);if(n)new MutationObserver(refresh).observe(n,{childList:true,subtree:true,characterData:true})}
addEventListener("ot-language-change",()=>setTimeout(refresh,0));
refresh();

/* ---------- report options ---------- */
const THEMES=[["people","People"],["economy","Economy & work"],["housing","Housing & services"],["health","Health"],["budget","Budget"],["composite","Composite index"],["trends","Trends"],["priorities","Priorities"],["environment","Environment"]];
const dialog=$("settings");if(!dialog)return;
const panel=el("details");panel.id="report-options";
function check(group,value,label,on){
  const l=el("label"),i=el("input");i.type="checkbox";i.value=value;i.checked=on;i.dataset.group=group;
  const span=el("span",T(label));span.dataset.label=label;l.append(i,span);return l;
}
function fieldset(legend,children){const f=el("fieldset"),l=el("legend",T(legend));l.dataset.label=legend;f.append(l,...children);return f}
const compare=el("select");compare.id="report-compare";
const from=el("select");from.id="report-from";
function label(text,control){const l=el("label"),s=el("span",T(text));s.dataset.label=text;l.append(s,control);return l}
panel.append(
  Object.assign(el("summary",T("Report options")),{}),
  fieldset("Include",[check("part","charts","Charts and maps",true),check("part","limits","Data limitations",true),check("part","sources","Sources and methodology",true)]),
  fieldset("Themes (analytical report)",THEMES.map(([id,name])=>check("theme",id,name,true))),
  fieldset("Comparison appendix",[label("Compare with",compare),label("From year",from),check("bench","region","Regional median",false),check("bench","national","National median",false),...KEYS.map(k=>check("key",k,labels[k],true))]));
panel.querySelector("summary").dataset.label="Report options";
dialog.querySelector("form").before(panel);
function fill(){
  for(const n of panel.querySelectorAll("[data-label]"))n.textContent=T(n.dataset.label);
  const c=compare.value,f=from.value;
  compare.replaceChildren(new Option(T("None"),""),...[...$("district").options].filter(o=>o.value).map(o=>new Option(o.textContent,o.value)));
  compare.value=c;
  from.replaceChildren(...Array.from({length:16},(_,i)=>new Option(2010+i,2010+i)));
  from.value=f||"2020";
}
$("configure")?.addEventListener("click",()=>{window.otLoadPanel?.();fill()});
addEventListener("ot-language-change",()=>setTimeout(fill,0));
const picked=group=>[...panel.querySelectorAll('input[data-group="'+group+'"]:checked')].map(i=>i.value);
const median=a=>{if(!a.length)return null;const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2};

function comparison(code){
  const other=compare.value,benches=picked("bench"),keys=picked("key");
  if((!other&&!benches.length)||!keys.length)return null;
  const y0=Number(from.value),page=el("div",null,"rpt-page rpt-compare"),table=el("table"),rows=[];
  const units=[[code,districtName(code)]];if(other&&other!==code)units.push([other,districtName(other)]);
  if(benches.includes("region"))units.push(["region",T("Regional median")]);
  if(benches.includes("national"))units.push(["national",T("National median")]);
  const head=el("tr");for(const h of ["Indicator","Territory"])head.append(el("th",T(h)));
  const lastHead=[String(y0),T("Latest year"),T("Change")];for(const h of lastHead)head.append(el("th",h));table.append(head);
  rows.push(["indicator","territory","from_year","from_value","latest_year","latest_value","change","change_unit"]);
  for(const k of keys){
    const latest=seriesOf(code,k).at(-1);if(!latest)continue;const y1=latest[0],places=["population","wage","retail_pc"].includes(k)?0:1;
    for(const [u,name] of units){
      const at=year=>{
        if(u!=="region"&&u!=="national")return seriesOf(u,k).find(p=>p[0]===year)?.[1]??null;
        const values=[];for(const c of groups.keys())if(u==="national"||c.slice(0,4)===code.slice(0,4)){const p=seriesOf(c,k).find(q=>q[0]===year);if(p)values.push(p[1])}
        return median(values);
      };
      const a=y0<y1?at(y0):null,b=at(y1);
      const broken=(k==="unemployment"&&y0<2018&&y1>=2018)||(k==="doctors_rate"&&y1===2025)||(HIST.breaks[u]??[]).some(y=>y>y0&&y<=y1);
      let d=null;if(a!=null&&b!=null&&!broken)d=PERCENT.has(k)?b-a:a?(b/a-1)*100:null;
      const dUnit=PERCENT.has(k)?T("percentage points"):"%";
      const tr=el("tr");
      for(const v of [T(labels[k]),name,a==null?"—":num(a,places)+unit(k),b==null?"—":num(b,places)+unit(k)+" ("+y1+")",broken?T("not comparable"):d==null?"—":(d>0?"+":"")+num(d)+" "+dUnit])tr.append(el("td",v));
      table.append(tr);
      rows.push([k,name,y0,a??"",y1,b??"",d==null?"":Math.round(d*100)/100,PERCENT.has(k)?"percentage_points":"percent"]);
    }
  }
  const csv=el("button",T("Download CSV"),"rpt-noprint");csv.type="button";csv.onclick=()=>save("comparison_"+code+".csv",rows);
  const scroll=el("div",null,"rpt-scroll");scroll.tabIndex=0;scroll.setAttribute("role","region");scroll.setAttribute("aria-label",T("Comparison appendix"));scroll.append(table);
  page.append(el("h2",T("Comparison appendix")),el("p",T("Medians are unweighted medians of districts and cities with an observation in that year."),"rpt-note"),scroll,csv);
  return page;
}
function limitations(code){
  const page=el("div",null,"rpt-page rpt-limits"),list=el("ul");
  for(const k of KEYS)if(SERIES_NOTES[k])list.append(el("li",T(labels[k])+": "+T(SERIES_NOTES[k])));
  for(const y of HIST.breaks[code]??[])list.append(el("li",T("Boundary change: series break")+" ("+y+")"));
  list.append(el("li",T("Area and density are estimates from research boundaries.")),el("li",T("A composite score shows relative position, not welfare; its rank depends on the weights.")));
  page.append(el("h2",T("Data limitations")),list);return page;
}
const doc=$("report-doc");
function apply(){
  if(!doc.firstElementChild||doc.dataset.applied)return;
  doc.dataset.applied="1";
  const code=$("district").value,parts=picked("part"),themes=new Set(picked("theme"));
  if(!parts.includes("charts"))for(const n of doc.querySelectorAll(".rpt-maps,.rpt-charts"))n.remove();
  for(const [id] of THEMES)if(!themes.has(id))doc.querySelector("#ana-"+id)?.remove();
  if(!parts.includes("sources"))doc.querySelector("#ana-methods")?.remove();
  if(!parts.includes("sources")){
    for(const h of doc.querySelectorAll("h2"))if(h.textContent.trim()===T("Methods and sources")){while(h.nextElementSibling?.classList.contains("rpt-note"))h.nextElementSibling.remove();h.remove()}
  }
  if($("report-level")?.value==="district"||!$("report-level")){
    const extra=comparison(code);if(extra)doc.append(extra);
    if(parts.includes("limits"))doc.append(limitations(code));
  }
}
new MutationObserver(()=>{if(!doc.firstElementChild){delete doc.dataset.applied;return}apply()}).observe(doc,{childList:true});
})();
