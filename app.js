const API = (location.protocol === "file:" ? "http://127.0.0.1:8000" : location.origin) + "/api";
let token = localStorage.getItem("sp_token") || "";
let user = null, medicines = [], cart = [], activeCategory = "All";
const $ = id => document.getElementById(id);
const icons = {"Pain Relief":"💊","Vitamins":"🍊","First Aid":"🩹","Personal Care":"🧴","Other":"⚕️"};
async function request(path, options={}) {
  const headers = {"Content-Type":"application/json", ...(options.headers||{})};
  if(token) headers.Authorization = "Bearer " + token;
  const res = await fetch(API+path,{...options,headers});
  const data = await res.json().catch(()=>({detail:"Server response error"}));
  if(!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}
function showModal(html){$("modalContent").innerHTML=html;$("modalBackdrop").classList.add("show")}
function closeModal(){$("modalBackdrop").classList.remove("show")}
$("closeModal").onclick=closeModal;
$("modalBackdrop").addEventListener("click",e=>{if(e.target===$("modalBackdrop"))closeModal()});
function setNotice(t){$("notice").textContent=t}
async function loadMedicines(){
  try{medicines=await request("/medicines");renderMedicines()}
  catch(e){setNotice("Could not connect to the server. Start the FastAPI server, then refresh this page.");}
}
function renderMedicines(){
  const q=$("searchInput").value.toLowerCase().trim();
  const list=medicines.filter(m=>(activeCategory==="All"||m.category===activeCategory)&&(`${m.name} ${m.category} ${m.description||""}`).toLowerCase().includes(q));
  $("productGrid").innerHTML=list.map(m=>`<article class="product"><div class="product-art">${icons[m.category]||"⚕️"}</div><div class="category">${esc(m.category)}</div><h3>${esc(m.name)}</h3><div class="muted">${esc(m.description||"")}</div><div class="price">${Number(m.price).toFixed(2)} AFN</div><button onclick="addToCart(${m.id})" ${m.stock<1?"disabled":""}>${m.stock<1?"Out of stock":"Add to cart"}</button></article>`).join("");
  setNotice(list.length?`${list.length} product(s) available`:"No products found.");
}
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function addToCart(id){const m=medicines.find(x=>x.id===id);if(!m)return;let item=cart.find(x=>x.id===id);if(item)item.qty++;else cart.push({id,name:m.name,price:m.price,qty:1});updateCart()}
function updateCart(){$("cartCount").textContent=cart.reduce((a,x)=>a+x.qty,0)}
function cartModal(){
  const total=cart.reduce((a,x)=>a+x.price*x.qty,0);
  showModal(`<h2>Your cart</h2>${cart.length?cart.map(x=>`<div class="cart-row"><span>${esc(x.name)} × ${x.qty}</span><span>${(x.price*x.qty).toFixed(2)} AFN <button onclick="removeCart(${x.id})">Remove</button></span></div>`).join(""):'<p class="muted">Your cart is empty.</p>'}<h3>Total: ${total.toFixed(2)} AFN</h3>${cart.length?`<button class="btn primary" onclick="checkout()">Place order</button>`:""}`);
}
window.removeCart=id=>{cart=cart.filter(x=>x.id!==id);updateCart();cartModal()};
window.checkout=async()=>{
  if(!token){loginModal("Please login or create an account to place your order.");return}
  try{const order=await request("/orders",{method:"POST",body:JSON.stringify({items:cart.map(x=>({medicine_id:x.id,quantity:x.qty}))})});cart=[];updateCart();showModal(`<h2>Order received ✓</h2><p>Your order #${order.id} has been submitted. The pharmacy must confirm it before dispensing.</p><button class="btn primary" onclick="closeModal()">Done</button>`)}
  catch(e){showModal(`<h2>Could not place order</h2><p class="danger">${esc(e.message)}</p>`)}
};
function loginModal(message=""){
 showModal(`<h2>Welcome back</h2><p class="muted">${esc(message)}</p><div class="field"><label>Email</label><input id="authEmail" type="email" placeholder="you@example.com"></div><div class="field"><label>Password</label><input id="authPassword" type="password" placeholder="Password"></div><button class="btn primary" onclick="login()">Login</button><p class="muted">New customer? <a href="#" onclick="registerModal();return false">Create an account</a></p>`);
}
window.login=async()=>{try{const d=await request("/login",{method:"POST",body:JSON.stringify({email:$("authEmail").value,password:$("authPassword").value})});token=d.access_token;localStorage.setItem("sp_token",token);user=d.user;closeModal();$("loginBtn").textContent="My Account";}catch(e){alert(e.message)}};
window.registerModal=()=>showModal(`<h2>Create account</h2><div class="field"><label>Full name</label><input id="regName"></div><div class="field"><label>Email</label><input id="regEmail" type="email"></div><div class="field"><label>Password (at least 8 characters)</label><input id="regPassword" type="password"></div><button class="btn primary" onclick="register()">Register</button>`);
window.register=async()=>{try{await request("/register",{method:"POST",body:JSON.stringify({name:$("regName").value,email:$("regEmail").value,password:$("regPassword").value})});alert("Account created. Please login.");loginModal();}catch(e){alert(e.message)}};
async function accountModal(){if(!token){loginModal();return}try{user=await request("/me");showModal(`<h2>Hello, ${esc(user.name)}</h2><p class="muted">${esc(user.email)} · ${esc(user.role)}</p>${user.role==="admin"?'<button class="btn primary" onclick="adminPanel()">Open admin dashboard</button>':''}<button class="btn light" onclick="myOrders()">My orders</button><button class="btn light" onclick="logout()">Logout</button>`)}catch(e){logout();loginModal()}}
window.logout=()=>{token="";user=null;localStorage.removeItem("sp_token");$("loginBtn").textContent="Login";closeModal()};
window.myOrders=async()=>{try{const orders=await request("/orders");showModal(`<h2>My orders</h2>${orders.length?orders.map(o=>`<div class="admin-item">Order #${o.id} · ${o.status}<br>${o.total.toFixed(2)} AFN · ${o.created_at}</div>`).join(""):"<p>No orders yet.</p>"}`)}catch(e){alert(e.message)}};
window.adminPanel=async()=>{try{const d=await request("/admin/summary");showModal(`<h2>Admin dashboard</h2><div class="admin-panel"><div class="admin-item">Products: <b>${d.medicine_count}</b></div><div class="admin-item">Orders: <b>${d.order_count}</b></div><div class="admin-item">Pending orders: <b>${d.pending_orders}</b></div><button class="btn primary" onclick="addMedicineForm()">Add medicine</button><button class="btn light" onclick="adminMedicines()">Manage medicines</button><button class="btn light" onclick="adminOrders()">Manage orders</button></div>`)}catch(e){alert(e.message)}};
window.addMedicineForm=()=>showModal(`<h2>Add medicine</h2><div class="field"><label>Name</label><input id="mName"></div><div class="field"><label>Category</label><select id="mCategory"><option>Pain Relief</option><option>Vitamins</option><option>First Aid</option><option>Personal Care</option><option>Other</option></select></div><div class="field"><label>Price (AFN)</label><input id="mPrice" type="number" min="0" step=".01"></div><div class="field"><label>Stock quantity</label><input id="mStock" type="number" min="0"></div><div class="field"><label>Expiry date (optional)</label><input id="mExpiry" type="date"></div><div class="field"><label>Description</label><textarea id="mDesc"></textarea></div><button class="btn primary" onclick="saveMedicine()">Save medicine</button>`);
window.saveMedicine=async()=>{try{await request("/medicines",{method:"POST",body:JSON.stringify({name:$("mName").value,category:$("mCategory").value,price:Number($("mPrice").value),stock:Number($("mStock").value),expiry_date:$("mExpiry").value||null,description:$("mDesc").value})});await loadMedicines();adminPanel()}catch(e){alert(e.message)}};
window.adminMedicines=async()=>{await loadMedicines();showModal(`<h2>Manage medicines</h2>${medicines.map(m=>`<div class="admin-item">${esc(m.name)} · ${m.stock} in stock · ${m.price} AFN <button onclick="deleteMedicine(${m.id})" class="danger">Delete</button></div>`).join("")}<button class="btn primary" onclick="addMedicineForm()">Add medicine</button>`)}
window.deleteMedicine=async id=>{if(!confirm("Delete this medicine?"))return;try{await request("/medicines/"+id,{method:"DELETE"});await adminMedicines()}catch(e){alert(e.message)}};
window.adminOrders=async()=>{try{const orders=await request("/admin/orders");showModal(`<h2>Manage orders</h2>${orders.map(o=>`<div class="admin-item">#${o.id} · ${esc(o.customer_name)} · ${o.total} AFN · ${o.status}<select onchange="updateOrder(${o.id},this.value)"><option ${o.status==="pending"?"selected":""}>pending</option><option ${o.status==="confirmed"?"selected":""}>confirmed</option><option ${o.status==="completed"?"selected":""}>completed</option><option ${o.status==="cancelled"?"selected":""}>cancelled</option></select></div>`).join("")||"No orders yet."}`)}catch(e){alert(e.message)}};
window.updateOrder=async(id,status)=>{try{await request("/admin/orders/"+id,{method:"PATCH",body:JSON.stringify({status})});alert("Order updated")}catch(e){alert(e.message)}};
$("loginBtn").onclick=accountModal;$("cartBtn").onclick=cartModal;$("searchInput").oninput=renderMedicines;$("searchBtn").onclick=renderMedicines;
$("categories").onclick=e=>{const b=e.target.closest("button[data-category]");if(!b)return;activeCategory=b.dataset.category;document.querySelectorAll(".chip").forEach(x=>x.classList.toggle("active",x===b));renderMedicines()};

async function restoreSession() {
  if (!token) return;

  try {
    user = await request("/me");
    $("loginBtn").textContent = "My Account";
  } catch (e) {
    token = "";
    user = null;
    localStorage.removeItem("sp_token");
    $("loginBtn").textContent = "Login";
  }
}

restoreSession();
loadMedicines();
