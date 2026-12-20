import test from "node:test";
import assert from "node:assert/strict";
import {P,G,modPow,example,generatePair,sharedSecret,deriveKey,encrypt,decrypt} from "../static/crypto.mjs";
const a=generatePair(),b=generatePair(),c=generatePair();
test("Навчальний приклад: Y1=8, Y2=19, K=2",()=>assert.deepEqual(example(6n,15n),{A:8n,B:19n,ka:2n,kb:2n}));
test("2048-бітний модуль та генератор",()=>{assert.equal(P.toString(2).length,2048);assert.equal(G,2n);});
test("Три попарні секрети збігаються з обох боків",()=>{
  for(const [x,y] of [[a,b],[a,c],[b,c]])assert.equal(sharedSecret(x.public,y.secret),sharedSecret(y.public,x.secret));
});
test("Некоректні публічні ключі відхиляються",()=>{
  for(const y of ["0","1",(P-1n).toString(16),P.toString(16),"xyz"])assert.throws(()=>sharedSecret(y,a.secret));
});
test("Однаковий відбиток ключа з обох боків",async()=>{
  const x=await deriveKey(b.public,a.secret,"a","b"),y=await deriveKey(a.public,b.secret,"b","a");
  assert.equal(x.fingerprint,y.fingerprint);
});
test("Шифрування UTF-8 для двох отримувачів",async()=>{
  for(const [id,peer] of [["b",b],["c",c]]){
    const k=await deriveKey(peer.public,a.secret,"a",id),r=await deriveKey(a.public,peer.secret,id,"a");
    const text="Привіт, світе! 🔐";
    const packet=await encrypt(k.key,text,"a",id);
    assert.notEqual(packet.ciphertext,text);
    assert.equal(await decrypt(r.key,{...packet,from:"a"}),text);
  }
});
test("Чужий ключ, змінений шифротекст і неправильний AAD відхиляються",async()=>{
  const k=await deriveKey(b.public,a.secret,"a","b"),other=await deriveKey(c.public,a.secret,"a","c");
  const packet={...await encrypt(k.key,"тест","a","b"),from:"a"};
  await assert.rejects(decrypt(other.key,packet));
  const bytes=Uint8Array.from(atob(packet.ciphertext),c=>c.charCodeAt(0));bytes[0]^=1;
  await assert.rejects(decrypt(k.key,{...packet,ciphertext:btoa(String.fromCharCode(...bytes))}));
  await assert.rejects(decrypt(k.key,{...packet,from:"c"}));
});
test("Новий IV для кожного повідомлення",async()=>{
  const k=await deriveKey(b.public,a.secret,"a","b");
  assert.notEqual((await encrypt(k.key,"x","a","b")).iv,(await encrypt(k.key,"x","a","b")).iv);
});
