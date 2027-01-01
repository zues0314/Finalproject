const $ = id => document.getElementById(id);
const toLogin = () => location.href = "login.html";
let all = [], editing = null;

async function api(path, method = "GET", data) {
  const res = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json", Authorization: "Bearer " + (localStorage.getItem("artToken") || "") },
    body: data && JSON.stringify(data)
  });
  const out = await res.json();
  if (!res.ok) {
    if (res.status === 401 && !$("login")) toLogin();
    throw new Error(typeof out.detail === "string" ? out.detail : "Check your input");
  }
  return out;
}

const attempt = async action => { try { await action(); } catch (e) { alert(e.message); } };
const account = () => ({ name: $("name").value.trim(), password: $("password").value });

for (const id of ["register", "login"]) {
  $(id)?.addEventListener("submit", e => {
    e.preventDefault();
    attempt(async () => {
      const out = await api(id, "POST", account());
      if (id === "login") { localStorage.setItem("artToken", out.token); location.href = "wall.html"; }
      else toLogin();
    });
  });
}

function button(card, label, action) {
  const b = document.createElement("button");
  b.textContent = label;
  b.onclick = () => attempt(action);
  card.appendChild(b);
}

function draw() {
  $("notes").textContent = "";
  const pick = $("filter").value;
  for (const n of all.filter(n => pick === "All" || n.mood === pick)) {
    const card = document.createElement("div");
    card.className = "card " + n.mood;
    const head = document.createElement("b");
    head.textContent = n.name + " · " + n.mood;
    const text = document.createElement("p");
    text.textContent = n.body;
    card.append(head, text);
    button(card, "♥ " + n.hearts, async () => { await api(`notes/${n.id}/heart`, "POST"); await load(); });
    if (n.mine) {
      button(card, "Edit", () => {
        editing = n.id; $("mood").value = n.mood; $("body").value = n.body;
        $("save").textContent = "Save changes"; $("body").focus();
      });
      button(card, "Delete", async () => { await api("notes/" + n.id, "DELETE"); await load(); });
    }
    $("notes").appendChild(card);
  }
}

async function load() { all = await api("notes"); draw(); }

if ($("noteForm")) {
  $("filter").onchange = draw;
  $("noteForm").onsubmit = e => {
    e.preventDefault();
    attempt(async () => {
      await api(editing ? "notes/" + editing : "notes", editing ? "PUT" : "POST", { mood: $("mood").value, body: $("body").value });
      editing = null; $("body").value = ""; $("save").textContent = "Pin it";
      await load();
    });
  };
  attempt(load);
}

if ($("info")) {
  attempt(async () => {
    const me = await api("me");
    $("info").textContent = `${me.name} has pinned ${me.total} note(s).`;
  });
  $("logout").onclick = () => { localStorage.removeItem("artToken"); toLogin(); };
}
