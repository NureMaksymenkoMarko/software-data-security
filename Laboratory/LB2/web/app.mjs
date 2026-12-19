import {generateKeys,publicWire,parsePublic,encryptText,decryptText} from "./rsa.mjs";
const $=id=>document.getElementById(id);
let client=null,server=null,request=null,response=null,busy=false;
const status=(message,error=false)=>{$("status").textContent=message;$("status").classList.toggle("error",error);};
function update(){
  $("generate").disabled=busy;$("load").disabled=busy;$("message").disabled=busy;
  $("encrypt").disabled=busy||!client||!server;
  $("send").disabled=busy||!request;
  $("decrypt").disabled=busy||!response;
}
function reset(){
  request=response=null;
  for(const id of ["sent","received","result"])$(id).value="";
  update();
}
async function action(fn){
  busy=true;update();
  try{await fn();}catch(e){status(e.message,true);}finally{busy=false;update();}
}
$("generate").onclick=()=>action(async()=>{
  reset();client=null;$("clientKey").value="";$("clientInfo").textContent="Генерація...";
  status("Генерація 2048-бітових ключів браузера...");
  client=await generateKeys();
  $("clientKey").value=JSON.stringify(publicWire(client.publicKey),null,2);
  $("clientInfo").textContent="2048 біт, e = 65537";
  status("Ключі браузера сформовано.");
});
$("load").onclick=()=>action(async()=>{
  reset();server=null;$("serverKey").value="";$("serverInfo").textContent="Завантаження...";
  const res=await fetch("/api/public-key");
  if(!res.ok)throw Error("Сервер недоступний.");
  server=parsePublic((await res.json()).publicKey);
  $("serverKey").value=JSON.stringify(publicWire(server),null,2);
  $("serverInfo").textContent="2048 біт, e = 65537";
  status("Відкритий ключ сервера отримано.");
});
$("message").addEventListener("input",()=>{reset();status("Повідомлення змінено. Зашифруйте його.");});
$("encrypt").onclick=()=>action(async()=>{
  reset();const text=$("message").value;
  request={clientPublicKey:publicWire(client.publicKey),ciphertext:encryptText(text,server)};
  $("sent").value=request.ciphertext.join("\n");status("Повідомлення зашифровано відкритим ключем сервера.");
});
$("send").onclick=()=>action(async()=>{
  response=null;$("received").value="";$("result").value="";
  const res=await fetch("/api/exchange",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(request)});
  const value=await res.json();if(!res.ok)throw Error(value.error||"Помилка сервера.");
  response=value.ciphertext;$("received").value=response.join("\n");
  status("HTTP "+res.status+": сервер розшифрував запит і зашифрував відповідь відкритим ключем браузера.");
});
$("decrypt").onclick=()=>action(async()=>{
  const restored=decryptText(response,client.privateKey);$("result").value=restored;
  status(restored===$("message").value?"RESULT: PASS — відповідь збігається з повідомленням.":"RESULT: FAIL — повідомлення не збігаються.",restored!==$("message").value);
});
update();
