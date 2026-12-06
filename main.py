from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from pathlib import Path
import hashlib, secrets, hmac

from .database import get_db, init_db

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="Smart Pharmacy API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
init_db()

def hash_password(password: str, salt: Optional[str] = None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex()
    return f"{salt}${digest}"

def verify_password(password, stored):
    try:
        salt, digest = stored.split("$",1)
        return hmac.compare_digest(hash_password(password,salt).split("$",1)[1],digest)
    except Exception:
        return False

def token_digest(token): return hashlib.sha256(token.encode()).hexdigest()

def current_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"Please login first")
    token=authorization.split(" ",1)[1]
    with get_db() as db:
        row=db.execute("SELECT users.* FROM tokens JOIN users ON users.id=tokens.user_id WHERE token_hash=?",(token_digest(token),)).fetchone()
    if not row: raise HTTPException(401,"Session expired. Please login again.")
    return dict(row)

def admin_user(user=Depends(current_user)):
    if user["role"]!="admin": raise HTTPException(403,"Admin access required")
    return user

class RegisterIn(BaseModel):
    name: str = Field(min_length=2,max_length=100)
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
class LoginIn(BaseModel):
    email: EmailStr
    password: str
class MedicineIn(BaseModel):
    name: str = Field(min_length=2,max_length=150)
    category: str = "Other"
    description: str = ""
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    expiry_date: Optional[str] = None
class ItemIn(BaseModel):
    medicine_id: int
    quantity: int = Field(ge=1,le=100)
class OrderIn(BaseModel):
    items: List[ItemIn]
class StatusIn(BaseModel):
    status: str

@app.get("/api/health")
def health(): return {"status":"ok","service":"Smart Pharmacy"}

@app.post("/api/register")
def register(data:RegisterIn):
    with get_db() as db:
        if db.execute("SELECT id FROM users WHERE email=?",(data.email.lower(),)).fetchone():
            raise HTTPException(400,"This email is already registered")
        cur=db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",(data.name.strip(),data.email.lower(),hash_password(data.password)))
        return {"message":"Account created","user_id":cur.lastrowid}

@app.post("/api/login")
def login(data:LoginIn):
    with get_db() as db:
        user=db.execute("SELECT * FROM users WHERE email=?",(data.email.lower(),)).fetchone()
        if not user or not verify_password(data.password,user["password_hash"]):
            raise HTTPException(401,"Incorrect email or password")
        token=secrets.token_urlsafe(32)
        db.execute("INSERT INTO tokens(token_hash,user_id) VALUES(?,?)",(token_digest(token),user["id"]))
        return {"access_token":token,"token_type":"bearer","user":{"id":user["id"],"name":user["name"],"email":user["email"],"role":user["role"]}}

@app.get("/api/me")
def me(user=Depends(current_user)):
    return {k:user[k] for k in ("id","name","email","role")}

@app.get("/api/medicines")
def list_medicines(q:Optional[str]=None, category:Optional[str]=None):
    sql="SELECT * FROM medicines WHERE 1=1"; args=[]
    if q: sql+=" AND (name LIKE ? OR description LIKE ?)"; args += [f"%{q}%",f"%{q}%"]
    if category and category!="All": sql+=" AND category=?"; args.append(category)
    sql+=" ORDER BY name"
    with get_db() as db: return [dict(r) for r in db.execute(sql,args).fetchall()]

@app.post("/api/medicines")
def add_medicine(data:MedicineIn,user=Depends(admin_user)):
    with get_db() as db:
        cur=db.execute("INSERT INTO medicines(name,category,description,price,stock,expiry_date) VALUES(?,?,?,?,?,?)",(data.name,data.category,data.description,data.price,data.stock,data.expiry_date))
        return {"id":cur.lastrowid,"message":"Medicine added"}

@app.delete("/api/medicines/{medicine_id}")
def delete_medicine(medicine_id:int,user=Depends(admin_user)):
    with get_db() as db:
        row=db.execute("SELECT id FROM medicines WHERE id=?",(medicine_id,)).fetchone()
        if not row: raise HTTPException(404,"Medicine not found")
        try: db.execute("DELETE FROM medicines WHERE id=?",(medicine_id,))
        except Exception: raise HTTPException(400,"This medicine is linked to an order and cannot be deleted")
        return {"message":"Medicine deleted"}

@app.post("/api/orders")
def create_order(data:OrderIn,user=Depends(current_user)):
    if not data.items: raise HTTPException(400,"Cart is empty")
    with get_db() as db:
        try:
            db.execute("BEGIN IMMEDIATE")
            total=0; details=[]
            for item in data.items:
                m=db.execute("SELECT * FROM medicines WHERE id=?",(item.medicine_id,)).fetchone()
                if not m: raise HTTPException(404,f"Medicine {item.medicine_id} not found")
                if m["stock"] < item.quantity: raise HTTPException(400,f"Not enough stock for {m['name']}")
                total += m["price"]*item.quantity
                details.append((m,item.quantity))
            cur=db.execute("INSERT INTO orders(user_id,total) VALUES(?,?)",(user["id"],total))
            oid=cur.lastrowid
            for m,qty in details:
                db.execute("INSERT INTO order_items(order_id,medicine_id,medicine_name,quantity,unit_price) VALUES(?,?,?,?,?)",(oid,m["id"],m["name"],qty,m["price"]))
                db.execute("UPDATE medicines SET stock=stock-? WHERE id=?",(qty,m["id"]))
            db.commit()
            return {"id":oid,"total":round(total,2),"status":"pending"}
        except:
            db.rollback()
            raise

@app.get("/api/orders")
def my_orders(user=Depends(current_user)):
    with get_db() as db:
        rows=db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",(user["id"],)).fetchall()
        return [dict(r) for r in rows]

@app.get("/api/admin/summary")
def admin_summary(user=Depends(admin_user)):
    with get_db() as db:
        return {"medicine_count":db.execute("SELECT COUNT(*) FROM medicines").fetchone()[0],
                "order_count":db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                "pending_orders":db.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]}

@app.get("/api/admin/orders")
def admin_orders(user=Depends(admin_user)):
    with get_db() as db:
        return [dict(r) for r in db.execute("SELECT orders.*,users.name AS customer_name FROM orders JOIN users ON users.id=orders.user_id ORDER BY orders.id DESC").fetchall()]

@app.patch("/api/admin/orders/{order_id}")
def update_order(order_id:int,data:StatusIn,user=Depends(admin_user)):
    if data.status not in ("pending","confirmed","completed","cancelled"): raise HTTPException(400,"Invalid status")
    with get_db() as db:
        cur=db.execute("UPDATE orders SET status=? WHERE id=?",(data.status,order_id))
        if not cur.rowcount: raise HTTPException(404,"Order not found")
        return {"message":"Order updated","status":data.status}

@app.post("/api/logout")
def logout(authorization:Optional[str]=Header(default=None)):
    if authorization and authorization.startswith("Bearer "):
        with get_db() as db: db.execute("DELETE FROM tokens WHERE token_hash=?",(token_digest(authorization.split(" ",1)[1]),))
    return {"message":"Logged out"}

# Serve the frontend from the same FastAPI address.
app.mount("/", StaticFiles(directory=str(ROOT), html=True), name="frontend")
