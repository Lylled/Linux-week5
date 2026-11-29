const form = document.getElementById("chat-form");
const input = document.getElementById("message");
const box = document.getElementById("messages");

function add(role, text) {
  const d = document.createElement("div");
  d.className = "msg " + role;
  d.textContent = text;
  box.appendChild(d);
  box.scrollTop = box.scrollHeight;
  return d;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  add("user", text);
  input.value = "";
  const wait = add("assistant", "…");
  try {
    const r = await fetch(form.dataset.url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await r.json();
    wait.textContent = r.ok ? data.reply : "Error: " + (data.error || r.status);
  } catch {
    wait.textContent = "Connection error";
  }
});