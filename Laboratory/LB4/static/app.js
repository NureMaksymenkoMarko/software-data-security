import {generatePair,deriveKey,encrypt,decrypt,example} from "./crypto.mjs";
const $=id=>document.getElementById(id);
let session=null, pair=null, users=[], keys=new Map(), timer=null, polling=false;
const node=(tag,text,klass)=>{const n=document.createElement(tag);n.textContent=text;if(klass)n.className=klass;return n;};
const error=message=>$("error").textContent=message;
async function api(action,data={}){
  const res=await fetch("/api/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const result=await res.json();
  if(!res.ok)throw Error(result.error);
  return result;
}
async function keyFor(peer){
  const cached=keys.get(peer.id);
  if(cached?.public===peer.public)return cached;
  const k=await deriveKey(peer.public,pair.secret,session.id,peer.id);
  const record={...k,public:peer.public};
  keys.set(peer.id,record);
  return record;
}
function message(name,text,mine=false){
  const area=$("messages");
  if(!area.querySelector(".message"))area.replaceChildren();
  const item=node("div","",mine?"message mine":"message");
  item.append(node("small",name),node("div",text));
  area.append(item);area.scrollTop=area.scrollHeight;
}
async function poll(){
  if(!session||polling)return;
  polling=true;const current=session;
  try{
    const state=await api("poll",{token:current.token});
    if(session!==current)return;
    users=state.users;
    $("count").textContent=users.length;
    $("users").replaceChildren(...users.map(u=>node("li",u.name+(u.id===current.id?" (ви)":""))));
    const others=users.filter(u=>u.id!==current.id);
    const list=[];
    for(const u of others){
      try {const k=await keyFor(u);list.push(node("li",u.name+" · "+k.fingerprint));}
      catch(e){list.push(node("li",u.name+" · ключ відхилено"));}
    }
    $("keys").replaceChildren(...list);
    for(const packet of state.messages){
      try{
        const k=await keyFor({id:packet.from,public:packet.public});
        message(packet.name,await decrypt(k.key,packet));
      }catch(e){message("Помилка","Не вдалося перевірити або розшифрувати повідомлення.");}
    }
    $("packets").replaceChildren(...state.packets.map(p=>{
      const row=node("div","","packet");
      row.append(node("small",p.from.slice(0,8)+" → "+p.to.slice(0,8)),node("code","IV: "+p.iv+" | "+p.ciphertext));
      return row;
    }));
    if(!state.packets.length)$("packets").append(node("p","Пакетів ще немає.","muted"));
    $("connection").textContent="Підключено";
    $("sendButton").disabled=others.length===0;
  }catch(e){
    if(session===current){error(e.message);$("connection").textContent="Помилка з’єднання";}
  }finally{polling=false;}
}
$("join").addEventListener("submit",async e=>{
  e.preventDefault();error("");
  const button=e.currentTarget.querySelector("button");button.disabled=true;
  try{
    pair=generatePair();
    const name=$("name").value.trim();
    session=await api("join",{name,public:pair.public});
    $("login").hidden=true;$("room").hidden=false;$("me").textContent=name;
    $("public").textContent=pair.public;
    $("messages").replaceChildren(node("p","Повідомлень поки немає.","muted"));
    $("sendButton").disabled=true;
    await poll();timer=setInterval(poll,900);
  }catch(e){error(e.message);}finally{button.disabled=false;}
});
$("send").addEventListener("submit",async e=>{
  e.preventDefault();if(!session)return;
  const text=$("message").value.trim();if(!text)return;
  const button=$("sendButton");button.disabled=true;error("");
  try{
    const from=session.id, to=users.filter(u=>u.id!==from);
    const envelopes=await Promise.all(to.map(async u=>encrypt((await keyFor(u)).key,text,from,u.id)));
    const result=await api("send",{token:session.token,envelopes});
    message($("me").textContent,text,true);
    $("message").value="";$("sendStatus").textContent="Зашифровано для "+result.delivered+" отримувачів.";
    await poll();
  }catch(e){error(e.message);}finally{button.disabled=false;}
});
$("leave").addEventListener("click",async ()=>{
  if(!session)return;
  clearInterval(timer);
  // Не змінюємо ключі, доки не завершиться поточне опитування.
  while(polling)await new Promise(r=>setTimeout(r,50));
  try{await api("leave",{token:session.token});}catch(e){}
  session=null;pair=null;users=[];keys.clear();
  $("room").hidden=true;$("login").hidden=false;$("connection").textContent="Не підключено";
  $("message").value="";$("sendStatus").textContent="";error("");
});
window.addEventListener("pagehide",()=>{if(session)navigator.sendBeacon("/api/leave",JSON.stringify({token:session.token}));});
function calculate(){
  const a=BigInt($("x1").value),b=BigInt($("x2").value);
  if(a<1n||a>21n||b<1n||b>21n)return;
  const r=example(a,b);
  $("calculation").replaceChildren(node("div",`Y₁ = 5^${a} mod 23 = ${r.A};   Y₂ = 5^${b} mod 23 = ${r.B}\nK₁ = ${r.B}^${a} mod 23 = ${r.ka};   K₂ = ${r.A}^${b} mod 23 = ${r.kb}\nСпільні ключі збігаються: ${r.ka===r.kb?"так":"ні"}`,"result"));
}
$("demo").addEventListener("submit",e=>{e.preventDefault();calculate();});calculate();
