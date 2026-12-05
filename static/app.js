"use strict";
const $=id=>document.getElementById(id);
const chat=$("chat"), answer=$("answer"), status=$("status");
let active=false,busy=false;
function controls(){
  $("start").disabled=busy;
  $("delete").disabled=busy;
  answer.disabled=!active||busy;
  $("send").disabled=!active||busy;
  $("stop").disabled=!active||busy;
}
function add(text,kind){
  const p=document.createElement("p");p.className=kind;p.textContent=text;chat.append(p);
}
async function api(path,data){
  const options=data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)};
  const response=await fetch(path,options);
  if(!response.ok) throw new Error("Request failed. Start a new demo if the session expired.");
  return response.json();
}
async function perform(fn){
  if(busy)return;busy=true;controls();status.textContent="";
  try{await fn()}catch(error){status.textContent=error.message}finally{busy=false;controls()}
}
async function finish(){
  active=false;
  const brief=await api("/brief");
  $("brief-text").textContent=Object.entries(brief).map(([k,v])=>k.replaceAll("_"," ")+": "+v).join("\n\n");
  $("brief").hidden=false;
}
$("start").onclick=()=>perform(async()=>{
  if(!$("consent").checked){status.textContent="Confirm fictional information only.";return}
  const result=await api("/start",{synthetic_only:true});
  chat.replaceChildren();$("brief").hidden=true;$("brief-text").textContent="";answer.value="";active=true;add(result.question,"question");
});
$("answer-form").onsubmit=e=>{e.preventDefault();perform(async()=>{
  if(!active||!answer.value.trim())return;
  const text=answer.value.trim(),r=await api("/respond",{text});
  add(text,"response");answer.value="";
  if(r.status==="active")add(r.question,"question");else await finish();
})};
$("stop").onclick=()=>perform(async()=>{const r=await api("/stop",{});active=false;add(r.message,"question");await finish()});
$("delete").onclick=()=>perform(async()=>{await api("/delete",{});active=false;answer.value="";chat.replaceChildren();$("brief-text").textContent="";$("brief").hidden=true;add("Session deleted.","question")});
controls();