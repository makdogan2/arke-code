// Chat view inside VS Code. Talks only to extension.js through postMessage.
// Model text is always inserted as text (never as HTML), so an answer cannot inject markup.
(function () {
  const vscode = acquireVsCodeApi();
  const log = document.getElementById("log");
  const status = document.getElementById("status");
  const form = document.getElementById("form");
  const input = document.getElementById("input");
  const send = document.getElementById("send");
  let answer = null;  // { el, text } of the answer being streamed
  let busy = false;

  function setBusy(value) {
    busy = value;
    send.disabled = value;
    send.textContent = value ? "…" : "Send";
  }

  function add(className, text) {
    const el = document.createElement("div");
    el.className = className;
    if (text !== undefined) el.textContent = text;
    log.appendChild(el);
    log.scrollTop = log.scrollHeight;
    return el;
  }

  // Plain text with ``` fenced blocks shown as code; everything goes in as textContent.
  function render(el, text) {
    el.textContent = "";
    text.split(/```/).forEach((part, i) => {
      if (i % 2 === 0) {
        if (part) el.appendChild(document.createTextNode(part));
      } else {
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        code.textContent = part.replace(/^[\w+-]*\n/, "");
        pre.appendChild(code);
        el.appendChild(pre);
      }
    });
  }

  function currentAnswer() {
    if (!answer) answer = { el: add("msg arke"), text: "" };
    return answer;
  }

  function finish(note) {
    if (answer) {
      render(answer.el, answer.text);
      if (note) add("note", note);
      const row = add("rate");
      ["good", "bad"].forEach((value) => {
        const b = document.createElement("button");
        b.className = "secondary";
        b.textContent = value === "good" ? "👍" : "👎";
        b.title = value === "good" ? "Good answer: keep it as training data" : "Bad answer";
        b.onclick = () => {
          vscode.postMessage({ type: "rate", value });
          row.textContent = value === "good" ? "Rated 👍" : "Rated 👎";
        };
        row.appendChild(b);
      });
    }
    answer = null;
    setBusy(false);
  }

  window.addEventListener("message", (event) => {
    const msg = event.data;
    switch (msg.type) {
      case "ready":
        status.textContent = `${msg.model} · ${msg.root}${msg.logging ? "" : " · not logging"}`;
        break;
      case "user":
        add("msg user", msg.text);
        setBusy(true);
        break;
      case "text": {
        const a = currentAnswer();
        a.text += msg.chunk;
        a.el.textContent = a.text;
        log.scrollTop = log.scrollHeight;
        break;
      }
      case "tool": {
        if (answer) render(answer.el, answer.text);
        answer = null;
        const args = Object.entries(msg.args).map(([k, v]) => {
          const s = JSON.stringify(v);
          return `${k}=${s.length > 40 ? s.slice(0, 37) + "…" : s}`;
        });
        add("tool", `🔧 ${msg.name}(${args.join(", ")})`);
        break;
      }
      case "confirmed":
        add("tool", `${msg.ok ? "✔ allowed" : "✖ declined"}: ${msg.summary}`);
        break;
      case "done":
        finish();
        break;
      case "stopped":
        finish("Stopped: too many tool calls in a row.");
        break;
      case "error":
        if (answer) render(answer.el, answer.text);
        answer = null;
        add("error", msg.message);
        setBusy(false);
        break;
      case "info":
        add("note", msg.message);
        break;
      case "cleared":
        log.textContent = "";
        answer = null;
        setBusy(false);
        break;
    }
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || busy) return;
    input.value = "";
    vscode.postMessage({ type: "ask", text });
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });
  document.getElementById("clear").onclick = () => vscode.postMessage({ type: "clear" });

  vscode.postMessage({ type: "loaded" });
})();
