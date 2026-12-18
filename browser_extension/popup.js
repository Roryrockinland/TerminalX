chrome.runtime.sendMessage({ type: "CHECK_BRIDGE_HEALTH" }, (res) => {
  const el = document.getElementById("bridge-status");
  if (res && res.ok && res.data) {
    el.textContent = "Aktif (" + (res.data.version || "OK") + ")";
    el.className = "ok";
  } else {
    el.textContent = "Offline";
    el.className = "warn";
  }
});

chrome.runtime.sendMessage({ type: "GET_GOOGLE_PROFILE" }, (res) => {
  const el = document.getElementById("google-email");
  el.textContent = (res && res.email) ? res.email : "Belum terdeteksi";
});

document.getElementById("open-btn").addEventListener("click", () => {
  chrome.tabs.create({ url: "http://127.0.0.1:7788/" });
});
