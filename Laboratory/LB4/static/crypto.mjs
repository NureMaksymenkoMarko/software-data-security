// RFC 3526, група 14. Генератор 2 підгрупи великого простого порядку.
export const P = BigInt("0x" + `
FFFFFFFF FFFFFFFF C90FDAA2 2168C234 C4C6628B 80DC1CD1
29024E08 8A67CC74 020BBEA6 3B139B22 514A0879 8E3404DD
EF9519B3 CD3A431B 302B0A6D F25F1437 4FE1356D 6D51C245
E485B576 625E7EC6 F44C42E9 A637ED6B 0BFF5CB6 F406B7ED
EE386BFB 5A899FA5 AE9F2411 7C4B1FE6 49286651 ECE45B3D
C2007CB8 A163BF05 98DA4836 1C55D39A 69163FA8 FD24CF5F
83655D23 DCA3AD96 1C62F356 208552BB 9ED52907 7096966D
670C354E 4ABC9804 F1746C08 CA18217C 32905E46 2E36CE3B
E39E772C 180E8603 9B2783A2 EC07A28F B5C55DF0 6F4C52C9
DE2BCBF6 95581718 3995497C EA956AE5 15D22618 98FA0510
15728E5A 8AACAA68 FFFFFFFF FFFFFFFF`.replace(/\s/g, ""));
export const G = 2n;
const ORDER = (P-1n)/2n;
const enc = new TextEncoder();
const dec = new TextDecoder();
const hex = bytes => Array.from(bytes, b => b.toString(16).padStart(2,"0")).join("");
const b64 = bytes => btoa(String.fromCharCode(...bytes));
const unb64 = value => Uint8Array.from(atob(value), c => c.charCodeAt(0));

export function modPow(base, exponent, modulus) {
  if (modulus <= 1n || exponent < 0n) throw Error("Некоректні параметри");
  let result = 1n;
  base = ((base % modulus) + modulus) % modulus;
  while (exponent > 0n) {
    if (exponent & 1n) result = result * base % modulus;
    base = base * base % modulus;
    exponent >>= 1n;
  }
  return result;
}
export function generatePair() {
  let secret;
  do {
    secret = BigInt("0x" + hex(crypto.getRandomValues(new Uint8Array(32))));
  } while (secret < 2n);
  return {secret, public: modPow(G, secret, P).toString(16)};
}
export function sharedSecret(publicHex, secret) {
  if (!/^[0-9a-f]{1,512}$/.test(publicHex)) throw Error("Некоректний відкритий ключ");
  const y = BigInt("0x" + publicHex);
  if (y <= 1n || y >= P-1n || modPow(y, ORDER, P) !== 1n)
    throw Error("Відкритий ключ поза допустимою підгрупою");
  return modPow(y, secret, P);
}
export async function deriveKey(publicHex, secret, id1, id2) {
  const bytes = Uint8Array.from(sharedSecret(publicHex, secret).toString(16).padStart(512,"0").match(/../g), x=>parseInt(x,16));
  const material = await crypto.subtle.importKey("raw", bytes, "HKDF", false, ["deriveBits"]);
  const info = enc.encode("LB4 pair v1:" + [id1,id2].sort().join(":"));
  const raw = await crypto.subtle.deriveBits({name:"HKDF", hash:"SHA-256", salt:new Uint8Array(32), info}, material, 256);
  const key = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["encrypt","decrypt"]);
  const fingerprint = hex(new Uint8Array(await crypto.subtle.digest("SHA-256",raw))).slice(0,16);
  return {key, fingerprint};
}
const aad = (from,to) => enc.encode("LB4 message v1:" + from + ":" + to);
export async function encrypt(key, text, from, to) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ciphertext = await crypto.subtle.encrypt({name:"AES-GCM",iv,additionalData:aad(from,to)}, key, enc.encode(text));
  return {to,iv:b64(iv),ciphertext:b64(new Uint8Array(ciphertext))};
}
export async function decrypt(key, packet) {
  const bytes = await crypto.subtle.decrypt({name:"AES-GCM",iv:unb64(packet.iv),additionalData:aad(packet.from,packet.to)},key,unb64(packet.ciphertext));
  return dec.decode(bytes);
}
export function example(a,b) {
  const p=23n,g=5n,A=modPow(g,a,p),B=modPow(g,b,p);
  return {A,B,ka:modPow(B,a,p),kb:modPow(A,b,p)};
}
