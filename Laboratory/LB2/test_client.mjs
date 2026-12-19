import assert from "node:assert/strict";
import {generateKeys,publicWire,parsePublic,encryptText,decryptText,modPow,inverse,probablePrime} from "./web/rsa.mjs";
assert.equal(modPow(65n,17n,3233n),2790n);
assert.equal(modPow(2790n,2753n,3233n),65n);
assert.equal(inverse(17n,3120n),2753n);
assert.equal(probablePrime(7919n),true);
assert.equal(probablePrime(561n),false);
const client=await generateKeys();
assert.equal(client.publicKey.n.toString(2).length,2048);
for(const message of ["Привіт, RSA! 🔐","\u0000hello","\ufeff","А".repeat(2048)]){
  assert.equal(decryptText(encryptText(message,client.publicKey),client.privateKey),message);
}
assert.throws(()=>encryptText("",client.publicKey));
assert.throws(()=>decryptText(["0".repeat(512)],client.privateKey));
console.log("JavaScript RSA: PASS (known vector, inverse, primes, key size, UTF-8, limits)");
if(process.argv[2]){
  const url=process.argv[2];
  const key=parsePublic((await (await fetch(url+"/api/public-key")).json()).publicKey);
  const text="Привіт! Це тест RSA. "+"А".repeat(300);
  const request={clientPublicKey:publicWire(client.publicKey),ciphertext:encryptText(text,key)};
  const response=await fetch(url+"/api/exchange",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(request)});
  assert.equal(response.status,200);
  const result=await response.json();
  assert.equal(decryptText(result.ciphertext,client.privateKey),text);
  console.log("HTTP JavaScript ↔ Python encrypted exchange: PASS");
}
