// Arke Code for VS Code: a chat view that talks to arke_server.py (JSON lines on stdin/stdout).
// Plain JavaScript with no dependencies, so it needs no build step and no npm install.

const vscode = require("vscode");
const cp = require("child_process");
const fs = require("fs");
const path = require("path");
const readline = require("readline");

let output;   // "Arke Code" output channel: server stderr and startup details
let chat;     // ChatView, the webview in the side bar
let server;   // Server, the running arke_server.py
let busy = false;  // a question is being answered; the server reads nothing else until it is done
const previews = new Map();  // arke-preview: URI -> text of a pending change
let previewCount = 0;

// ------------------------------------------------------------------ server

function findServer() {
  const cfg = vscode.workspace.getConfiguration("arke");
  const folder = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
  let script = cfg.get("serverPath");
  if (!script && folder && fs.existsSync(path.join(folder, "arke_server.py"))) {
    script = path.join(folder, "arke_server.py");
  }
  if (!script || !fs.existsSync(script)) return null;
  let python = cfg.get("pythonPath");
  if (!python) {
    const venv = process.platform === "win32"
      ? path.join(path.dirname(script), ".venv", "Scripts", "python.exe")
      : path.join(path.dirname(script), ".venv", "bin", "python");
    python = fs.existsSync(venv) ? venv : "python";
  }
  return { script, python, folder: folder || path.dirname(script) };
}

class Server {
  constructor(onMessage, onExit) {
    const found = findServer();
    if (!found) throw new Error("arke_server.py not found. Set 'arke.serverPath' in the settings.");
    const args = [found.script, "--root", found.folder];
    if (!vscode.workspace.getConfiguration("arke").get("log")) args.push("--no-log");
    output.appendLine(`Starting: ${found.python} ${args.join(" ")}`);
    this.proc = cp.spawn(found.python, args, {
      cwd: path.dirname(found.script),
      env: { ...process.env, PYTHONUNBUFFERED: "1", PYTHONIOENCODING: "utf-8" },
    });
    readline.createInterface({ input: this.proc.stdout }).on("line", (line) => {
      try {
        onMessage(JSON.parse(line));
      } catch {
        output.appendLine(`[not JSON] ${line}`);
      }
    });
    this.proc.stderr.on("data", (d) => output.append(d.toString()));
    this.proc.on("error", (e) => onExit(`Could not start Python: ${e.message}`));
    this.proc.on("exit", (code) => onExit(`Server stopped (exit code ${code}).`));
  }

  send(message) {
    this.proc.stdin.write(JSON.stringify(message) + "\n");
  }

  stop() {
    this.proc.removeAllListeners("exit");
    this.proc.kill();
  }
}

function ensureServer() {
  if (server) return server;
  server = new Server(onServerMessage, (reason) => {
    server = null;
    busy = false;
    chat.post({ type: "error", message: reason + " Use 'Arke: Restart Server' to start it again." });
  });
  return server;
}

async function onServerMessage(msg) {
  if (["done", "stopped", "error"].includes(msg.type)) busy = false;
  if (msg.type === "confirm") {
    const ok = await askToConfirm(msg.summary, msg.preview);
    server?.send({ type: "confirm_reply", id: msg.id, ok });
    chat.post({ type: "confirmed", summary: msg.summary, ok });
    return;
  }
  chat.post(msg);
}

// Edits show their diff in a read-only editor beside the chat; runs show the command.
// Only "Allow" says yes. The preview is a virtual document, so closing it never touches a file.
async function askToConfirm(summary, preview) {
  let uri;
  if (/^(edit|overwrite|create) /.test(summary)) {
    const name = path.basename(summary.split(" ")[1] || "change");
    const ext = summary.startsWith("create ") ? "" : ".diff";
    uri = vscode.Uri.parse(`arke-preview:/${++previewCount}/${name}${ext}`);
    previews.set(uri.toString(), preview);
    await vscode.window.showTextDocument(uri, { viewColumn: vscode.ViewColumn.Beside, preview: true, preserveFocus: true });
  }
  const detail = uri ? "The change is shown in the editor beside the chat." : preview;
  const choice = await vscode.window.showWarningMessage(`Arke Code wants to ${summary}`,
    { modal: true, detail }, "Allow");
  if (uri) {
    const tabs = vscode.window.tabGroups.all.flatMap((g) => g.tabs)
      .filter((t) => t.input instanceof vscode.TabInputText && t.input.uri.toString() === uri.toString());
    await vscode.window.tabGroups.close(tabs);
    previews.delete(uri.toString());
  }
  return choice === "Allow";
}

// -------------------------------------------------------------------- chat

class ChatView {
  constructor(extensionUri) {
    this.extensionUri = extensionUri;
    this.view = null;
    this.pending = [];
  }

  resolveWebviewView(view) {
    this.view = view;
    const media = vscode.Uri.joinPath(this.extensionUri, "media");
    view.webview.options = { enableScripts: true, localResourceRoots: [media] };
    view.webview.html = this.html(view.webview, media);
    view.webview.onDidReceiveMessage((msg) => this.fromWebview(msg));
    view.onDidDispose(() => { this.view = null; });
  }

  post(message) {
    if (this.view) this.view.webview.postMessage(message);
    else this.pending.push(message);
  }

  fromWebview(msg) {
    if (msg.type === "loaded") {
      this.pending.splice(0).forEach((m) => this.post(m));
      try {
        ensureServer();
      } catch (e) {
        this.post({ type: "error", message: e.message });
      }
    } else if (msg.type === "ask") {
      ask(msg.text);
    } else if (msg.type === "rate") {
      server?.send({ type: "rate", value: msg.value, note: "" });
    } else if (msg.type === "clear") {
      vscode.commands.executeCommand("arke.clear");
    }
  }

  html(webview, media) {
    const nonce = [...Array(32)].map(() => Math.random().toString(36)[2]).join("");
    const css = webview.asWebviewUri(vscode.Uri.joinPath(media, "chat.css"));
    const js = webview.asWebviewUri(vscode.Uri.joinPath(media, "chat.js"));
    return `<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src ${webview.cspSource}; script-src 'nonce-${nonce}';">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link href="${css}" rel="stylesheet"><title>Arke Code</title></head>
<body>
<div id="status">Starting…</div>
<div id="log"></div>
<form id="form">
  <textarea id="input" rows="3" placeholder="Ask about this project (Enter to send, Shift+Enter for a new line)"></textarea>
  <div class="row"><button id="clear" type="button" class="secondary">Clear</button><button id="send" type="submit">Send</button></div>
</form>
<script nonce="${nonce}" src="${js}"></script>
</body></html>`;
  }
}

function ask(text) {
  if (busy) {
    vscode.window.showInformationMessage("Arke Code is still answering. Ask again when it is done.");
    return;
  }
  const cfg = vscode.workspace.getConfiguration("arke");
  try {
    ensureServer().send({ type: "ask", text, max_tokens: cfg.get("maxTokens"), temperature: cfg.get("temperature") });
    busy = true;
    chat.post({ type: "user", text });
  } catch (e) {
    chat.post({ type: "error", message: e.message });
  }
}

// Explain / fix the selected code: the question names the file and lines so the model can read more.
async function askAboutSelection(action) {
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.selection.isEmpty) return;
  const sel = editor.selection;
  const file = vscode.workspace.asRelativePath(editor.document.uri);
  const code = editor.document.getText(sel);
  const where = `${file} lines ${sel.start.line + 1}-${sel.end.line + 1}`;
  const question = action === "fix"
    ? `Fix the problem in this code from ${where}. Read the file if you need more context.`
    : `Explain this code from ${where}.`;
  await vscode.commands.executeCommand("arke.chat.focus");
  ask(`${question}\n\`\`\`${editor.document.languageId}\n${code}\n\`\`\``);
}

// --------------------------------------------------------------- lifecycle

function activate(context) {
  output = vscode.window.createOutputChannel("Arke Code");
  chat = new ChatView(context.extensionUri);
  context.subscriptions.push(
    output,
    vscode.workspace.registerTextDocumentContentProvider("arke-preview", {
      provideTextDocumentContent: (uri) => previews.get(uri.toString()) ?? "",
    }),
    vscode.window.registerWebviewViewProvider("arke.chat", chat, { webviewOptions: { retainContextWhenHidden: true } }),
    vscode.commands.registerCommand("arke.openChat", () => vscode.commands.executeCommand("arke.chat.focus")),
    vscode.commands.registerCommand("arke.explainSelection", () => askAboutSelection("explain")),
    vscode.commands.registerCommand("arke.fixSelection", () => askAboutSelection("fix")),
    vscode.commands.registerCommand("arke.clear", () => {
      server?.send({ type: "clear" });
      chat.post({ type: "cleared" });
    }),
    vscode.commands.registerCommand("arke.restart", () => {
      server?.stop();
      server = null;
      busy = false;
      chat.post({ type: "cleared" });
      try {
        ensureServer();
      } catch (e) {
        chat.post({ type: "error", message: e.message });
      }
    }),
    { dispose: () => server?.stop() },
  );
}

function deactivate() {
  server?.stop();
}

module.exports = { activate, deactivate };
