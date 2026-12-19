// Educational textbook RSA only; no OAEP, authentication or real security.
const E = 65537n;
const BITS = 2048;
const MAX = 4096;
const small = [2n,3n,5n,7n,11n,13n,17n,19n,23n,29n,31n,37n,41n,43n,47n,53n];

export function modPow(base, exponent, modulus) {
  let result = 1n;
  base %= modulus;
  while (exponent > 0n) {
    if (exponent & 1n) result = (result * base) % modulus;
    base = (base * base) % modulus;
    exponent >>= 1n;
  }
  return result;
}

function gcd(a,b) { while (b) [a,b] = [b,a%b]; return a; }
export function inverse(a,m) {
  let r=m, next=a, t=0n, u=1n;
  while(next) {
    const q=r/next;
    [r,next]=[next,r-q*next];
    [t,u]=[u,t-q*u];
  }
  if(r!==1n) throw Error("Обернений елемент не існує.");
  return (t%m+m)%m;
}

function randomBits(bits) {
  const bytes=crypto.getRandomValues(new Uint8Array(Math.ceil(bits/8)));
  return BigInt("0x"+Array.from(bytes,x=>x.toString(16).padStart(2,"0")).join("")) & ((1n<<BigInt(bits))-1n);
}
function below(limit) {
  let v;
  do { v=randomBits(limit.toString(2).length); } while(v>=limit);
  return v;
}
export function probablePrime(n, rounds=32) {
  if(n<2n) return false;
  for(const p of small) if(n%p===0n) return n===p;
  let d=n-1n,s=0;
  while(!(d&1n)){d>>=1n;s++;}
  for(let i=0;i<rounds;i++){
    const a=below(n-3n)+2n;
    let x=modPow(a,d,n);
    if(x===1n||x===n-1n)continue;
    let passed=false;
    for(let j=1;j<s;j++){
      x=x*x%n;
      if(x===n-1n){passed=true;break;}
    }
    if(!passed)return false;
  }
  return true;
}
async function prime(bits){
  let tries=0;
  for(;;){
    const n=randomBits(bits)|(3n<<BigInt(bits-2))|1n;
    if(gcd(n-1n,E)===1n&&probablePrime(n))return n;
    if(++tries%12===0)await new Promise(r=>setTimeout(r,0));
  }
}
export async function generateKeys(){
  const p=await prime(BITS/2);
  let q;
  do{q=await prime(BITS/2);}while(p===q);
  const n=p*q,phi=(p-1n)*(q-1n),d=inverse(E,phi);
  return {publicKey:{n,e:E},privateKey:{n,d}};
}
export function publicWire(key){return {n:key.n.toString(16),e:Number(key.e)};}
export function parsePublic(value){
  if(!value||typeof value.n!=="string"||!/^[89a-f][0-9a-f]{511}$/.test(value.n)||value.e!==65537)
    throw Error("Некоректний відкритий ключ.");
  const n=BigInt("0x"+value.n);
  if(!(n&1n))throw Error("Некоректний модуль.");
  return {n,e:E};
}
function sizes(n){const bits=n.toString(2).length;return [Math.floor((bits-1)/8)-1,Math.ceil(bits/8)*2];}
export function encryptText(text,key){
  const data=new TextEncoder().encode(text),[size,width]=sizes(key.n);
  if(!data.length||data.length>MAX||size<1)throw Error("Введіть від 1 до 4096 байтів UTF-8.");
  const blocks=[];
  for(let i=0;i<data.length;i+=size){
    let m=1n;
    for(const b of data.slice(i,i+size)) m=(m<<8n)|BigInt(b);
    blocks.push(modPow(m,key.e,key.n).toString(16).padStart(width,"0"));
  }
  return blocks;
}
export function decryptText(blocks,key){
  const [size,width]=sizes(key.n);
  if(!Array.isArray(blocks)||!blocks.length||blocks.length>Math.ceil(MAX/size))throw Error("Некоректні блоки.");
  const data=[];
  for(const b of blocks){
    if(typeof b!=="string"||b.length!==width||!/^[0-9a-f]+$/.test(b))throw Error("Некоректний HEX.");
    const c=BigInt("0x"+b);
    if(c>=key.n)throw Error("Шифроблок поза діапазоном.");
    let m=modPow(c,key.d,key.n), raw=[];
    while(m){raw.push(Number(m&255n));m>>=8n;}
    raw.reverse();
    if(raw.length<2||raw.length>size+1||raw[0]!==1)throw Error("Некоректна структура блока.");
    data.push(...raw.slice(1));
  }
  if(data.length>MAX)throw Error("Повідомлення завелике.");
  return new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Uint8Array.from(data));
}
