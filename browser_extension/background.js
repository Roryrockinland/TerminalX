const ALLOWED_ORIGINS = ["http://127.0.0.1:7788", "http://localhost:7788"];

function isAllowedSender(sender) {
  if (!sender || !sender.url) return true;
  if (sender.url.startsWith("file://")) return true;
  return ALLOWED_ORIGINS.some((o) => sender.url.startsWith(o));
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (!isAllowedSender(sender)) {
    sendResponse({ error: "Origin tidak diizinkan" });
    return false;
  }
  if (msg && msg.type === "GET_GOOGLE_PROFILE") {
    try {
      chrome.identity.getProfileUserInfo({ accountStatus: "ANY" }, (info) => {
        if (chrome.runtime.lastError) {
          sendResponse({ email: "", id: "", error: chrome.runtime.lastError.message });
          return;
        }
        sendResponse({ email: (info && info.email) || "", id: (info && info.id) || "" });
      });
    } catch (err) {
      sendResponse({ email: "", id: "", error: String(err) });
    }
    return true;
  }
  if (msg && msg.type === "CHECK_BRIDGE_HEALTH") {
    fetch("http://127.0.0.1:7788/health")
      .then((r) => r.json())
      .then((data) => sendResponse({ ok: true, data }))
      .catch(() => sendResponse({ ok: false }));
    return true;
  }
});
