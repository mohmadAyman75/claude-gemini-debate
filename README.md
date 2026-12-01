# Claude ⇄ Gemini Debate

**Make Claude and Gemini argue until they agree.**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Claude skill](https://img.shields.io/badge/Claude-skill-d97757)
![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue)
![No dependencies](https://img.shields.io/badge/dependencies-none-lightgrey)

A free, open-source skill for Claude. Ask a hard question, or share your code or plan. Claude writes an answer, sends it to Google's Gemini for review, and the two debate it round by round until they agree. You get one checked answer and a short report of what changed and why.

## Why use it?

One AI can be confidently wrong. Two AIs from different companies catch each other's mistakes.

- **Claude answers first**, so it can't just copy Gemini.
- **Gemini reviews** and gives a clear verdict: `AGREE`, `REVISE` or `DISAGREE`.
- **Claude checks every point** by running the code or reading the docs. It fixes what's right and pushes back on what's wrong, with reasons.
- **Up to 5 rounds.** If they still disagree, you see both sides and the exact decision you need to make.

## How it works

```mermaid
flowchart TD
    A["You: a question, code, or a plan"] --> B["Claude writes its answer first"]
    B --> C["Gemini reviews it"]
    C --> D{"Gemini's verdict"}
    D -->|AGREE| E["Agreed answer + short report"]
    D -->|REVISE or DISAGREE| F["Claude checks every point:<br/>fixes it or explains why not"]
    F -->|next round| C
    F -->|5 rounds, or no progress| G["Both sides + the decision you need to make"]
```

Every report starts with a short log like this (example of the format):

```
CONSENSUS DEBATE: Should the job queue use Redis or Postgres?
Claude vs Gemini (gemini-4-argon) · 2 rounds · consensus reached

Round 1 · Gemini: REVISE · 3 issues (2 accepted, 1 rejected)
Round 2 · Gemini: AGREE
```

Then you get the agreed answer, what Gemini changed, what Claude rejected and why, and anything left for you to decide.

## What you need

- **[Claude Code](https://code.claude.com/docs/en/overview)** (recommended), or the Claude app (see [the note below](#use-it-in-the-claude-app)).
- **Python 3.9 or newer.** Check with `python3 --version` (Windows: `python --version`). Nothing else to install.
- **One way to reach Gemini:** a Gemini API key, or [Antigravity CLI](https://antigravity.google/docs/cli/overview) (`agy`) signed in with your Google account. A Google AI Pro or Ultra subscription works through Antigravity CLI.

## Install in Claude Code

### Step 1: Add the skill

**macOS / Linux**

```bash
git clone https://github.com/mohmadAyman75/claude-gemini-debate.git
mkdir -p ~/.claude/skills
cp -r claude-gemini-debate/consult-gemini ~/.claude/skills/
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/mohmadAyman75/claude-gemini-debate.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force claude-gemini-debate\consult-gemini "$HOME\.claude\skills\"
```

**No Git?** Download [consult-gemini.zip](https://github.com/mohmadAyman75/claude-gemini-debate/raw/main/consult-gemini.zip), unzip it, and move the `consult-gemini` folder into `~/.claude/skills/` (on Windows: `C:\Users\<your-name>\.claude\skills\`).

You should end up with `~/.claude/skills/consult-gemini/SKILL.md`.

Want it in one project only? Put the folder in that project's `.claude/skills/` folder instead.

### Step 2: Connect Gemini (pick one)

**Option A: API key**

1. Create a key at [Google AI Studio](https://aistudio.google.com/apikey).
2. Save it as an environment variable:

   macOS / Linux:
   ```bash
   echo 'export GEMINI_API_KEY="paste-your-key-here"' >> ~/.zshrc   # use ~/.bashrc if your shell is bash
   ```

   Windows (PowerShell):
   ```powershell
   setx GEMINI_API_KEY "paste-your-key-here"
   ```
3. Close the terminal and open a new one.

A free key works with `gemini-3.8-flash`. `gemini-4-argon` (the default) needs a key with billing turned on; on a free key the skill switches to Flash by itself.

**Option B: Antigravity CLI (use your Google account, including Google AI Pro / Ultra)**

macOS / Linux:
```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

Windows (PowerShell):
```powershell
irm https://antigravity.google/cli/install.ps1 | iex
```

Then open a new terminal, run `agy`, sign in with the Google account you want to use, and exit with `/exit`. Pick the model with `/model` inside `agy`; the skill uses the same one.

> **Gemini CLI users:** since June 18, 2026, Google no longer lets personal accounts (free, Google AI Pro, Ultra) sign in to the old Gemini CLI. You'll see *"This client is no longer supported for Gemini Code Assist for individuals"*. Install Antigravity CLI instead. The skill uses `agy` when it's installed, and falls back to `gemini` only if it isn't.

> Keep your key private. Never paste it into a chat or commit it to Git.

### Step 3: Check the connection

macOS / Linux:
```bash
python3 ~/.claude/skills/consult-gemini/scripts/ask_gemini.py --check
```

Windows (PowerShell):
```powershell
python "$HOME\.claude\skills\consult-gemini\scripts\ask_gemini.py" --check
```

You should see `backend=api` or `backend=cli`. If you see `backend=NONE`, Step 2 isn't done yet. Open a new terminal and try again.

### Step 4: Use it

Start Claude Code (`claude`) in your project. Type the command:

```
/consult-gemini Should I use Redis or Postgres for my job queue?
```

Or just ask in plain words:

```
Ask Gemini to review src/auth.py and agree on the fixes.
Debate this migration plan with Gemini.
Get a second opinion from Gemini on why this test fails.
```

If the skill doesn't show up, run `/reload-skills`.

## Options

Add them after the command, or say them in plain words.

| Option | What it does |
|---|---|
| `--quick` | One review round only, no back-and-forth |
| `--rounds N` | Maximum number of rounds (default: 5) |
| `--model NAME` | Gemini model to use with an API key (default: `gemini-4-argon`, falls back to `gemini-3.8-flash`). With Antigravity CLI, the model you picked in `agy` is used |
| `--mode MODE` | `review`, `decide`, `debug`, `brainstorm` or `split` (picked for you if you don't say) |

Example: `/consult-gemini --quick review my README`

| Mode | Best for |
|---|---|
| `review` | Claude writes the code, plan or text; Gemini critiques it |
| `decide` | Choosing between options (tools, designs, approaches) |
| `debug` | Finding the real cause of a bug |
| `brainstorm` | Gemini gives ideas first, then they agree on a shortlist |
| `split` | Splitting the work, then reviewing the combined result |

## Use it in the Claude app

1. Download [consult-gemini.zip](https://github.com/mohmadAyman75/claude-gemini-debate/raw/main/consult-gemini.zip). Don't unzip it.
2. In Claude, open **Settings → Capabilities** and turn on **Code execution and file creation** (newer layouts call it **Create and edit files**).
3. Open **Customize → Skills**, click **+**, then **Create skill → Upload a skill**, and choose the ZIP.

**Important:** the Claude app runs code in a cloud sandbox that usually can't reach Google's API. The skill works there only if Claude can run commands on your own computer (for example, the Claude desktop app with a folder from your computer added to the chat), and Step 2 is done on that computer. Otherwise, use Claude Code.

## Privacy and safety

- Claude sends Gemini only what the task needs: the question, the relevant code or text, and its own proposal.
- The skill tells Claude never to send secrets (`.env` files, API keys, passwords) or other people's personal data.
- Gemini's replies are advice, not commands. Claude never runs anything just because Gemini said so.
- With the CLI option, Gemini runs in an empty temporary folder, so it can't read or change your files. Antigravity CLI also runs with `--sandbox`.
- Debate history stays on your computer in `~/.gemini-consult/sessions/`. Ask Claude to "show the full debate" to read it.
- Calls to Gemini use your own Google account and quota.

## Troubleshooting

| Problem | Fix |
|---|---|
| `backend=NONE` | No key is set and `agy` isn't installed, or the terminal is old. Open a new terminal. |
| "This client is no longer supported for Gemini Code Assist for individuals" | The old Gemini CLI no longer accepts personal Google accounts. Install Antigravity CLI (Option B). |
| `agy` is signed in to the wrong account | Run `agy`, type `/logout`, then `/exit`, run `agy` again and pick the right account in the browser. |
| `HTTP 404` or "model not found" | Run the script with `--list-models`, then set `GEMINI_MODEL` to one from the list. |
| `HTTP 429` | Rate limit or quota. Wait a minute, or use `--model gemini-3.8-flash`. |
| "cannot reach the Gemini API" | Your network blocks Google (common in cloud sandboxes). Run it on your own computer. |
| The skill doesn't show up | Check the path is `~/.claude/skills/consult-gemini/SKILL.md`, then run `/reload-skills`. |
| `python3` not found (Windows) | Use `python` or `py` instead. |

## What's inside

```
consult-gemini/
├── SKILL.md              # the instructions Claude follows
└── scripts/
    └── ask_gemini.py     # small helper that talks to Gemini (Python standard library only)
```

You can also use the helper on its own, as a tiny multi-turn Gemini client:

```bash
python3 ask_gemini.py -s my-topic --new "Is it safe to store JWTs in localStorage?"
python3 ask_gemini.py -s my-topic "What about httpOnly cookies?"
python3 ask_gemini.py -s my-topic --show      # print the whole conversation
```

## Credits

Ideas borrowed from these Claude ⇄ Codex debate projects:

- [aroc/debate-skill](https://github.com/aroc/debate-skill): the AGREE / REVISE / DISAGREE verdicts and the debate loop
- [mryll/skills](https://github.com/mryll/skills) (codex-review): the reviewer stays independent and the best argument wins
- [antonbabenko/deliberation](https://github.com/antonbabenko/deliberation): commit to an answer first, and give a reason for every rejected point

## License

[MIT](LICENSE). Free to use, change and share.

Made by [Mohmad Ayman](https://github.com/mohmadAyman75). Feedback and pull requests are welcome.
