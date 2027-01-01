import hashlib, os, secrets, sqlite3, time
import jwt
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

KEY = secrets.token_hex(32)  # restarting logs everyone out

def db(sql, args=()):
    con = sqlite3.connect("arthaven.db")
    con.row_factory = sqlite3.Row
    with con:
        cur = con.execute(sql, args)
        rows = cur.fetchall()
    con.close()
    return rows

db("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE, password TEXT)")
db("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, user_id INTEGER, mood TEXT, body TEXT)")
db("CREATE TABLE IF NOT EXISTS hearts(user_id INTEGER, note_id INTEGER, UNIQUE(user_id, note_id))")

app = FastAPI(title="ArtHaven API")

class Account(BaseModel):
    name: str = Field(min_length=3, max_length=20)
    password: str = Field(min_length=6, max_length=100)

class Note(BaseModel):
    mood: str = Field(pattern="^(Happy|Calm|Inspired|Tired)$")
    body: str = Field(min_length=1, max_length=200)

def scramble(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()

def who(authorization):
    try:
        return int(jwt.decode(authorization.removeprefix("Bearer "), KEY, algorithms=["HS256"])["sub"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Please log in")

def must_own(note_id, uid):
    rows = db("SELECT user_id FROM notes WHERE id=?", (note_id,))
    if not rows:
        raise HTTPException(404, "Note not found")
    if rows[0]["user_id"] != uid:
        raise HTTPException(403, "That is not your note")

@app.post("/api/register")
def register(a: Account):
    salt = os.urandom(16).hex()
    try:
        db("INSERT INTO users(name, password) VALUES(?,?)", (a.name, salt + ":" + scramble(a.password, salt)))
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Name already taken")
    return {"ok": True}

@app.post("/api/login")
def login(a: Account):
    rows = db("SELECT * FROM users WHERE name=?", (a.name,))
    if rows:
        salt, saved = rows[0]["password"].split(":")
        if secrets.compare_digest(saved, scramble(a.password, salt)):
            token = jwt.encode({"sub": str(rows[0]["id"]), "exp": int(time.time()) + 7200}, KEY, algorithm="HS256")
            return {"token": token}
    raise HTTPException(401, "Wrong name or password")

@app.get("/api/me")
def me(authorization: str = Header("")):
    uid = who(authorization)
    row = db("SELECT name, (SELECT COUNT(*) FROM notes WHERE user_id=users.id) AS total FROM users WHERE id=?", (uid,))
    if not row:
        raise HTTPException(401, "Please log in")
    return dict(row[0])

@app.get("/api/notes")
def notes(authorization: str = Header("")):
    uid = who(authorization)
    rows = db("""SELECT n.id, n.mood, n.body, u.name, n.user_id=? AS mine,
        (SELECT COUNT(*) FROM hearts h WHERE h.note_id=n.id) AS hearts
        FROM notes n JOIN users u ON u.id=n.user_id ORDER BY n.id DESC""", (uid,))
    return [dict(r) for r in rows]

@app.post("/api/notes")
def add(n: Note, authorization: str = Header("")):
    db("INSERT INTO notes(user_id, mood, body) VALUES(?,?,?)", (who(authorization), n.mood, n.body))
    return {"ok": True}

@app.put("/api/notes/{note_id}")
def edit(note_id: int, n: Note, authorization: str = Header("")):
    must_own(note_id, who(authorization))
    db("UPDATE notes SET mood=?, body=? WHERE id=?", (n.mood, n.body, note_id))
    return {"ok": True}

@app.delete("/api/notes/{note_id}")
def remove(note_id: int, authorization: str = Header("")):
    must_own(note_id, who(authorization))
    db("DELETE FROM hearts WHERE note_id=?", (note_id,))
    db("DELETE FROM notes WHERE id=?", (note_id,))
    return {"ok": True}

@app.post("/api/notes/{note_id}/heart")
def heart(note_id: int, authorization: str = Header("")):
    uid = who(authorization)
    if not db("SELECT 1 FROM notes WHERE id=?", (note_id,)):
        raise HTTPException(404, "Note not found")
    if db("SELECT 1 FROM hearts WHERE user_id=? AND note_id=?", (uid, note_id)):
        db("DELETE FROM hearts WHERE user_id=? AND note_id=?", (uid, note_id))
    else:
        db("INSERT INTO hearts VALUES(?,?)", (uid, note_id))
    return {"ok": True}

@app.get("/")
def home():
    return RedirectResponse("/site/index.html")

app.mount("/site", StaticFiles(directory="static"))
