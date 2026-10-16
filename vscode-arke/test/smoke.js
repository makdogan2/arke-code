// End-to-end smoke test without VS Code: loads extension.js with a fake vscode module and talks to
// the real arke_server.py and the real Ollama. Every confirmation is answered "Allow", so point it
// at a throwaway copy of a project, never at work you care about.
//
//   set ELECTRON_RUN_AS_NODE=1
//   "%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe" test\smoke.js <vscode-arke dir> <arke_server.py> <project copy> "<question>"
//
// (Any Node 18+ works too: node test\smoke.js ...)
const Module = require("module");
const path = require("path");
const [extDir, serverPath, projDir, question] = process.argv.slice(2);

const posted = [];
const confirms = [];
let provider, contentProvider;
const commands = {};

class Uri {
  constructor(s) { this.s = s; this.fsPath = s; }
  toString() { return this.s; }
  static parse(s) { return new Uri(s); }
  static joinPath(u, ...p) { return new Uri(path.join(u.s, ...p)); }
}
class TabInputText { constructor(uri) { this.uri = uri; } }
const openTabs = [];

const vscode = {
  Uri, TabInputText, ViewColumn: { Beside: -2 },
  workspace: {
    workspaceFolders: [{ uri: { fsPath: projDir } }],
    getConfiguration: () => ({ get: (k) => ({ serverPath, pythonPath: "", maxTokens: 2048, temperature: 0.2, log: false })[k] }),
    asRelativePath: (u) => path.relative(projDir, u.fsPath),
    registerTextDocumentContentProvider: (scheme, p) => { contentProvider = p; return { dispose() {} }; },
  },
  window: {
    createOutputChannel: () => ({ appendLine: (l) => console.error("[out]", l), append: (l) => process.stderr.write("[err] " + l), dispose() {} }),
    registerWebviewViewProvider: (id, p) => { provider = p; return { dispose() {} }; },
    showTextDocument: async (uri) => { openTabs.push(new TabInputText(uri)); },
    tabGroups: {
      get all() { return [{ tabs: openTabs.map((input) => ({ input })) }]; },
      close: async (tabs) => { tabs.forEach((t) => openTabs.splice(openTabs.indexOf(t.input), 1)); },
    },
    showWarningMessage: async (summary, opts) => {
      const shown = openTabs.map((t) => contentProvider.provideTextDocumentContent(t.uri));
      confirms.push({ summary, detail: opts.detail, shown });
      return "Allow";
    },
    showInformationMessage: async (m) => console.error("[info]", m),
  },
  commands: {
    registerCommand: (id, fn) => { commands[id] = fn; return { dispose() {} }; },
    executeCommand: async (id, ...a) => commands[id]?.(...a),
  },
};

const load = Module._load;
Module._load = (req, ...rest) => (req === "vscode" ? vscode : load(req, ...rest));
const ext = require(path.join(extDir, "extension.js"));
ext.activate({ extensionUri: new Uri(extDir), subscriptions: [] });

let onMessage;
const view = {
  webview: {
    options: {}, cspSource: "csp",
    asWebviewUri: (u) => u,
    onDidReceiveMessage: (fn) => { onMessage = fn; },
    postMessage: (m) => {
      posted.push(m);
      if (m.type === "text") process.stdout.write(m.chunk);
      else console.log(`\n<${m.type}> ${JSON.stringify(m).slice(0, 160)}`);
      if (m.type === "ready") { onMessage({ type: "ask", text: question }); onMessage({ type: "ask", text: "second" }); }
      if (["done", "stopped", "error"].includes(m.type)) {
        onMessage({ type: "rate", value: "good" });
        setTimeout(() => {
          console.log("\n=== confirms:", JSON.stringify(confirms, null, 1));
          console.log("=== open preview tabs left:", openTabs.length);
          console.log("=== types:", posted.map((p) => p.type).join(","));
          ext.deactivate();
          process.exit(0);
        }, 1500);
      }
    },
  },
  onDidDispose: () => {},
};
provider.resolveWebviewView(view);
if (!view.webview.html.includes("Content-Security-Policy")) throw new Error("no CSP");
onMessage({ type: "loaded" });
