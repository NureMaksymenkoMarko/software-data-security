const $=id=>document.getElementById(id), labels={pending:"Очікує оплати",paid:"Оплачено (тест)",failed:"Відхилено"};
let catalog=[],mode="demo",selected=null,current=null,checkout=null,checkoutUrl=null,busy=false,requestId=null;
const money=n=>new Intl.NumberFormat("uk-UA",{style:"currency",currency:"UAH"}).format(n/100);
const el=(tag,text="",cls="")=>{const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n};
const button=(text,fn,cls="")=>{const n=el("button",text,cls);n.type="button";n.addEventListener("click",fn);return n};
const badge=status=>el("span",labels[status]||status,"status "+status);
async function api(path,data={}){
 const response=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
 const result=await response.json();if(!response.ok)throw Error(result.error);return result;
}
function fail(err){$("error").textContent=err.message; $("feedback").textContent="";}
async function action(fn){
 if(busy)return;busy=true;$("error").textContent="";$("feedback").textContent="";
 document.querySelectorAll("#actions button").forEach(b=>b.disabled=true);$("create").disabled=true;
 try{await fn()}catch(e){fail(e);await history().catch(()=>{})}finally{busy=false;$("create").disabled=!selected;document.querySelectorAll("#actions button").forEach(b=>b.disabled=false)}
}
function select(item){
 selected=item;requestId=null;$("selected").textContent=item.title;$("total").textContent=money(item.amount_cents);$("create").disabled=false;
 renderCatalog();
}
function renderCatalog(){
 $("catalog").replaceChildren(...catalog.map((item,index)=>{
  const row=el("article","","event"+(selected?.id===item.id?" active":""));
  row.append(el("div",["CS","AI","WE"][index],"art"));
  const info=el("div","","details");info.append(el("small",item.category+" · "+item.date),el("h3",item.title),el("p",item.description));row.append(info);
  const price=el("div",money(item.amount_cents),"price");price.append(button("Обрати",()=>select(item),"secondary"));row.append(price);return row;
 }));
}
function display(order){
 current=order;$("current").hidden=false;
 const info=$("currentInfo");info.replaceChildren(badge(order.status),el("p",order.title+" · "+money(order.amount_cents)),el("p",order.id,"id"));
 if(order.transaction_id)info.append(el("p","Транзакція: "+order.transaction_id,"id"));
 const a=$("actions");a.className="actions";a.replaceChildren();
 if(mode==="demo"){
  if(order.status==="pending"){
   a.append(button("Імітувати успішну оплату",()=>simulate("success")),button("Імітувати відмову",()=>simulate("failure"),"danger"),
            button("Перевірити підроблений підпис",()=>simulate("tamper"),"secondary"),button("Перевірити підміну суми",()=>simulate("wrong_amount"),"secondary"));
  }
  if(order.status==="paid")a.append(button("Повторити callback",()=>simulate("replay"),"secondary"));
 }else{
  if(order.status==="pending"&&checkout&&checkoutUrl)a.append(button("Перейти до LiqPay Sandbox",pay));
  if(order.status==="pending")a.append(button("Перевірити статус у LiqPay",()=>action(async()=>{const r=await api("refresh",{order_id:order.id});display(r.order);$("feedback").textContent=r.message;await history()}),"secondary"));
 }
}
function pay(){
 // Відкриваємо тільки фіксовану офіційну сторінку; дані картки не вводяться тут.
 const f=document.createElement("form");f.method="POST";f.action=checkoutUrl;f.target="_blank";
 for(const [name,value] of Object.entries(checkout)){const i=document.createElement("input");i.type="hidden";i.name=name;i.value=value;f.append(i)}
 document.body.append(f);f.submit();f.remove();
}
async function simulate(scenario){
 await action(async()=>{
  const r=await api("simulate",{order_id:current.id,scenario});display(r.order);$("feedback").textContent=r.message;$("response").hidden=false;$("responseData").textContent=JSON.stringify(r.packet,null,2);await history();
 });
}
async function history(){
 const r=await api("orders");
 $("orders").replaceChildren(...r.orders.map(order=>{
  const tr=el("tr");for(const v of [order.title,order.email,money(order.amount_cents)])tr.append(el("td",v));
  const td=el("td");td.append(badge(order.status));tr.append(td,el("td",order.id,"id"));
  const open=el("td");open.append(button("Відкрити",()=>{
   if(current?.id!==order.id){checkout=null;checkoutUrl=null;$("payload").hidden=true;$("response").hidden=true}
   display(order);$("error").textContent="";$("feedback").textContent="";$("checkout").scrollIntoView({behavior:"smooth"});
  },"secondary"));tr.append(open);return tr;
 }));
 if(!r.orders.length){const tr=el("tr"),td=el("td","Замовлень поки немає.");td.colSpan=6;tr.append(td);$("orders").append(tr)}
 $("audit").replaceChildren(...r.audit.map(item=>{const row=el("div",item.result,"auditrow");row.append(el("small",item.created_at+" · "+(item.provider_status||"Перевірка")));return row}));
 if(!r.audit.length)$("audit").append(el("p","Поки немає записів.","fine"));
}
$("orderForm").addEventListener("submit",e=>{
 e.preventDefault();if(!selected)return;
 action(async()=>{
  requestId=requestId||crypto.randomUUID();
  const r=await api("create",{event_id:selected.id,email:$("email").value,request_id:requestId});
  checkout=r.checkout;checkoutUrl=r.url;display(r.order);$("payload").hidden=false;$("requestData").textContent=JSON.stringify(checkout,null,2);$("response").hidden=true;
  $("feedback").textContent=r.reused?"Відкрито існуюче замовлення.":"Замовлення створено; очікується оплата.";requestId=null;await history();
 });
});
$("email").addEventListener("input",()=>requestId=null);
$("reload").addEventListener("click",()=>history().catch(fail));
(async()=>{try{const r=await api("catalog");catalog=r.events;mode=r.mode;
 $("mode").textContent=mode==="demo"?"Локальна симуляція":"LiqPay Sandbox";
 $("notice").textContent=mode==="demo"?"Локальний симулятор — не з’єднаний із платіжною системою.":"Тестові ключі LiqPay — реального списання немає.";
 renderCatalog();await history()}catch(e){fail(e)}})();
