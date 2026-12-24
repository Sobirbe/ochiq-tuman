/* Home-page interface helpers: district search suggestions and map tooltip.
   Uses the globals of index.html (DISTRICTS, ADMIN, groups, render, norm).
   If this file fails to load, the original search behaviour still works. */
(()=>{
"use strict";
const input=document.getElementById("search"),landing=document.getElementById("landing");
if(!input||!landing||typeof DISTRICTS==="undefined")return;
const t=k=>window.OT?.t(k)??k;
const fold=s=>norm(s).replace(/['\s-]/g,"");

/* The search field sits in the hero on the landing page, in the header elsewhere. */
const box=document.createElement("div");box.className="searchbox";
const headerSlot=document.createComment("search");
input.before(headerSlot);
const list=document.createElement("ul");
list.className="suggest";list.id="suggest";list.setAttribute("role","listbox");list.hidden=true;
box.append(input,list);
for(const[k,v]of Object.entries({role:"combobox","aria-autocomplete":"list","aria-expanded":"false","aria-controls":"suggest",autocomplete:"off"}))input.setAttribute(k,v);
function place(){
  const slot=document.getElementById("herosearch"),inHero=document.body.classList.contains("landing");
  if(inHero&&box.parentNode!==slot)slot.append(box);
  else if(!inHero&&box.previousSibling!==headerSlot)headerSlot.after(box);
  /* language.js re-applies the first key it saw, so keep that key in step. */
  const key=inHero?"Type a district name (in any script) — or pick it on the map.":"Search district";
  input.dataset.i18nPh=input.dataset.i18nAria=key;
  input.placeholder=t(key);input.setAttribute("aria-label",t(key));
}
place();
new MutationObserver(place).observe(document.body,{attributes:true,attributeFilter:["class"]});

const index=DISTRICTS.districts.map(d=>({code:d[0],names:[...d.slice(1),...(ADMIN?.aliases?.[d[0]]?.aliases||[])].filter(x=>typeof x==="string").map(fold),
  region:(regionRec(d[0].slice(0,4))||[]).slice(1).map(fold)}));
let hits=[],active=-1;
function find(q){
  const score=d=>d.names.some(n=>n.startsWith(q))?0:d.names.some(n=>n.includes(q))||d.code===q?1:d.region.some(n=>n.startsWith(q))?2:9;
  return index.map(d=>[score(d),d.code]).filter(x=>x[0]<9).sort((a,b)=>a[0]-b[0]||districtName(a[1]).localeCompare(districtName(b[1]))).map(x=>x[1]);
}
function close(){list.hidden=true;active=-1;input.setAttribute("aria-expanded","false");input.removeAttribute("aria-activedescendant")}
function mark(i){
  active=i;
  [...list.children].forEach((li,j)=>li.setAttribute("aria-selected",String(j===i)));
  const li=list.children[i];
  if(li){input.setAttribute("aria-activedescendant",li.id);li.scrollIntoView({block:"nearest"})}
}
function open(){
  const q=fold(input.value.trim());
  if(!q){close();return}
  hits=find(q);list.replaceChildren();
  hits.forEach((code,i)=>{
    const li=document.createElement("li"),b=document.createElement("b"),s=document.createElement("small");
    li.id="suggest-"+i;li.setAttribute("role","option");
    b.textContent=districtName(code);s.textContent=regionName(code.slice(0,4));
    li.append(b,s);
    li.addEventListener("mousedown",e=>e.preventDefault());
    li.addEventListener("click",()=>choose(code));
    list.append(li);
  });
  if(!hits.length){const li=document.createElement("li");li.className="none";li.textContent=t("No matching district");list.append(li)}
  list.hidden=false;input.setAttribute("aria-expanded","true");
  if(hits.length)mark(0);
}
function choose(code){
  if(!groups.has(code))return;
  const sel=document.getElementById("district");
  for(const o of sel.options)o.hidden=false;
  sel.value=code;input.value="";close();render();window.showProfile?.(true);
  input.blur();window.scrollTo(0,0);
}
/* Capture phase: replaces the page's jump-to-first-match on every keystroke. */
document.addEventListener("input",e=>{if(e.target===input){e.stopImmediatePropagation();open()}},true);
input.addEventListener("focus",()=>{if(input.value.trim())open()});
input.addEventListener("blur",close);
input.addEventListener("keydown",e=>{
  if(e.key==="Escape"){close();return}
  if(list.hidden||!hits.length)return;
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();mark((active+(e.key==="ArrowDown"?1:-1)+hits.length)%hits.length)}
  else if(e.key==="Enter"){e.preventDefault();choose(hits[Math.max(0,active)])}
});

window.openDistrict=choose;

/* District name (and value, set by views.js) follows the pointer on the map. */
const map=document.getElementById("landingmap"),tip=document.createElement("div");
tip.className="maptip";tip.hidden=true;document.body.append(tip);
map.addEventListener("pointermove",e=>{
  const p=e.target.closest("path"),name=p?.dataset.name||p?.querySelector("title")?.textContent;
  if(!name){tip.hidden=true;return}
  if(tip.textContent!==name)tip.textContent=name;
  tip.hidden=false;
  tip.style.left=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8)+"px";
  tip.style.top=Math.max(8,e.clientY-tip.offsetHeight-12)+"px";
});
for(const ev of["pointerleave","click"])map.addEventListener(ev,()=>{tip.hidden=true});
})();
