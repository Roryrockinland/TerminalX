(function () {
  function isTerminalXPage() {
    return Boolean(document.getElementById("gnome-top-bar") && document.getElementById("terminal-window"));
  }

  if (!isTerminalXPage()) return;

  const targetOrigin = (window.location.origin && window.location.origin !== "null") ? window.location.origin : "*";

  function broadcastProfile() {
    try {
      chrome.runtime.sendMessage({ type: "GET_GOOGLE_PROFILE" }, (res) => {
        if (chrome.runtime.lastError) return;
        window.postMessage({
          source: "TERMINALX_EXTENSION",
          type: "EXTENSION_READY",
          email: (res && res.email) || ""
        }, targetOrigin);
      });
    } catch (e) {}
  }

  broadcastProfile();

  window.addEventListener("message", (event) => {
    if (event.source !== window) return;
    if (event.data && event.data.source === "TERMINALX_APP" && event.data.type === "TERMINALX_PING") {
      broadcastProfile();
    }
  });
})();
