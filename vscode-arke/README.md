# Arke Code for VS Code

A chat view for Arke Code in the VS Code side bar. It starts `arke_server.py` (JSON lines on
stdin/stdout) and shows the answer as it streams, with every tool call listed.

- **Confirmed changes:** before an edit, the diff opens read-only beside the chat and a dialog
  asks to allow it. Running code or tests asks the same way. Only "Allow" says yes; closing the
  dialog declines.
- **Selection commands:** right-click selected code → *Arke: Explain Selection* or *Arke: Fix This*.
- **Ratings:** 👍 / 👎 under every answer are the terminal's `/good` and `/bad`; rated answers
  become training data for Phase 5.

Plain JavaScript with no dependencies: no build step and no `npm install`.

## Install

1. Ollama is running and the `arke-code` model exists (see the main README).
2. In VS Code: `Ctrl+Shift+P` → **Developer: Install Extension from Location...** → choose this
   `vscode-arke` folder. (To work on the extension instead, open this folder and press `F5`.)
3. Settings → search "arke" → set **Arke: Server Path** to the full path of `arke_server.py`,
   e.g. `C:\Users\you\Documents\icarus\arke_server.py`. It runs with the `.venv` next to it.
   If the open folder is the Arke Code repo itself, this can stay empty.
4. Click the Arke Code icon (a triangle) in the activity bar.

The assistant works in the first folder open in VS Code. Server output and errors are in the
**Arke Code** output channel.

## Settings

| Setting | Default | |
|---|---|---|
| `arke.serverPath` | empty | Full path to `arke_server.py` |
| `arke.pythonPath` | empty | Python for the server; empty uses `.venv` next to the server, else `python` |
| `arke.maxTokens` | 2048 | Longest answer |
| `arke.temperature` | 0.5 | |
| `arke.log` | true | Save conversations to `logs/` so they can be rated |

## Test

`test/smoke.js` runs the extension outside VS Code with a fake `vscode` module against the real
server and Ollama, answering every confirmation with "Allow". Use it on a throwaway copy of a
project; usage is at the top of the file.
