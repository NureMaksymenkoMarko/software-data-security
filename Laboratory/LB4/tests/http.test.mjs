import {spawn} from "node:child_process";
import {once} from "node:events";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";
import {generatePair,deriveKey,encrypt,decrypt} from "../static/crypto.mjs";

const root=fileURLToPath(new URL("../",import.meta.url));
const base="http://127.0.0.1:8000";
const child=spawn(process.env.PYTHON || "python",["server.py"],{cwd:root,stdio:["ignore","pipe","pipe"]});
const api=async(action,data)=>{
  const response=await fetch(base+"/api/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  assert.equal(response.status,200);
  return response.json();
};
try {
  const ready=await Promise.race([once(child.stdout,"data").then(()=>true),once(child,"exit").then(()=>false),new Promise(r=>setTimeout(()=>r(false),5000))]);
  assert.ok(ready,"Не вдалося запустити сервер; порт має бути вільним.");
  for(const path of ["/","/app.js","/style.css","/crypto.mjs"]){
    assert.equal((await fetch(base+path)).status,200);
  }
  console.log("PASS: HTTP сервер віддає всі 4 ресурси інтерфейсу.");
  const clients=[];
  for (const name of ["Марко","Олена","Іван","Анна"]){
    const pair=generatePair();
    clients.push({...await api("join",{name,public:pair.public}),...pair,name});
  }
  for (const client of clients){
    const state=await api("poll",{token:client.token});
    assert.equal(state.users.length,4);
    assert.ok(!JSON.stringify(state).includes('"secret"'));
    client.peers=state.users.filter(u=>u.id!==client.id);
  }
  console.log("PASS: 4 незалежні клієнти отримали відкриті ключі.");
  for (const sender of clients){
    const text="Привіт від "+sender.name+"! 🔐";
    const envelopes=[];
    for (const peer of sender.peers){
      const k=await deriveKey(peer.public,sender.secret,sender.id,peer.id);
      envelopes.push(await encrypt(k.key,text,sender.id,peer.id));
    }
    const result=await api("send",{token:sender.token,envelopes});
    assert.equal(result.delivered,3);
    for (const recipient of clients.filter(c=>c.id!==sender.id)){
      const state=await api("poll",{token:recipient.token});
      assert.equal(state.messages.length,1);
      assert.ok(!JSON.stringify(state).includes(text));
      const packet=state.messages[0];
      const k=await deriveKey(packet.public,recipient.secret,recipient.id,packet.from);
      assert.equal(await decrypt(k.key,packet),text);
    }
  }
  console.log("PASS: 4 відправники, 12 зашифрованих доставок, UTF-8 відновлено.");
  await api("leave",{token:clients[3].token});
  assert.equal((await api("poll",{token:clients[0].token})).users.length,3);
  console.log("PASS: вихід четвертого учасника оновлює список.");
} finally {
  // Завершуємо лише процес сервера, створений цим тестом.
  if (child.exitCode===null){child.kill();await once(child,"exit");}
}
