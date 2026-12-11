# My Year with Claude

An honest review of how you've used Claude Code this year. It's scored on a fixed
12-part rubric, so you can line yourself up against anyone else who runs it. You get one
page to keep: a scorecard, plain answers about where you're typical, strong and weak, a
short practice plan, and a just-for-fun section.

![The scorecard from the author's own run: 5.25 out of 10, where 5 is typical](docs/scorecard.png)

*Mine. 5 is typical, so I'm a little above average and a lot below what I'd have guessed.*

*Unofficial. Not made by, endorsed by or affiliated with Anthropic.*

**For personal use only.** Run it on your own machine and your own Claude history, never on
work accounts, work machines or anything work-related.

**Claude Code only (mostly).** It reads Claude Code's own files and leans on its hooks, plus
your claude.ai export if you have one. Sorry, ChatGPT and Grok people: it can't see your
history, and teaching it would mean starting over. Copilot people: thoughts and prayers.

## TL;DR

1. Personal use only: your own machine, your own Claude history, nothing work-related.
   You need Claude Code and Python 3.9+.
2. Download `my-year-with-claude.zip` from Releases. Its SHA-256 must match the code you
   were sent separately.
3. Unzip it. From your home folder (not inside this one), ask Claude to read the folder and
   tell you if anything in it is sketchy.
4. Open the folder in Claude Code. Ask it to run `echo test`: it should be blocked.
5. Type `/my-year-with-claude`. Approve only commands starting with
   `py -3 -I .claude/skills/my-year-with-claude/scripts/` (Windows) or
   `python3 -I .claude/skills/my-year-with-claude/scripts/` (Mac).
6. Open `out/board.html`. To compare, trade the `.compare.json` file in `out`.

Read-only, offline, writes only to `out`. Claude sees counts plus about 180 of your typed
prompts, cut short and scrubbed. About 20-30 minutes.

## The long version

It works the same on Windows and Mac. Only the few commands you type before Claude starts
differ, and both are shown. On Windows use **PowerShell** (Start menu → type "PowerShell").
On a Mac use **Terminal**. On Linux, use the Mac lines.

## 0. You need Python 3.9 or newer (one time)

| Windows | Mac |
|---|---|
| `py --version` | `python3 --version` |

If it prints `Python 3.9` or newer, you're set. If not, install Python from
python.org/downloads (the default options are fine), then close and reopen the window.

## 1. Check it before you trust it

"Unzip this and run Claude in it" is also how a malicious package would get its code run,
so check first. It takes two minutes.

1. **Get it and check it.** Download `my-year-with-claude.zip` from the repo's Releases
   page on GitHub. Whoever shared it with you will send its code (a SHA-256 checksum)
   separately, in chat or email. It must match what this prints. Ignore capitals. The
   release page shows a code next to the file too, and it should match, but the one you
   were sent is the one that counts: it didn't come from the same place as the zip. If they
   don't match, stop and tell whoever sent it.

   | Windows | Mac |
   |---|---|
   | `Get-FileHash $HOME\Downloads\my-year-with-claude.zip` | `shasum -a 256 ~/Downloads/my-year-with-claude.zip` |

   Cloned it with git instead? Then check that `git rev-parse HEAD` prints the commit
   they sent, and skip the unzip step.

2. **Unzip** into Downloads. Double-clicking the zip works on both. Or:

   | Windows | Mac |
   |---|---|
   | `Expand-Archive $HOME\Downloads\my-year-with-claude.zip -DestinationPath $HOME\Downloads` | `cd ~/Downloads && unzip my-year-with-claude.zip` |

3. **Have Claude look first, from outside the folder.** Start Claude from your home folder,
   *not* inside this one, and ask: *"Read every file in Downloads/my-year-with-claude,
   including the .claude folder. Does anything send data over the network, change files
   outside that folder, or run anything README.md doesn't describe?"* Then quit with `/exit`.

   Why outside: opening Claude *inside* the folder runs the folder's own hook before
   anything gets checked, and that hook decides what Claude may look at. This one plays
   fair, but a bad one could hide the very file you'd want to see. Checking from outside
   means the code you're checking doesn't get a vote.

## 2. Run it (about 20-30 minutes, mostly Claude working)

Open the `my-year-with-claude` folder in Claude Code. In a terminal, `cd` into it and run
`claude`. In the desktop app, choose it as the folder to work in.

1. Claude Code asks whether to trust the folder. **Say yes only after the checksum matched.**
2. **Check the guard is on:** ask Claude to *run `echo test`*. It should say the review
   guard blocked it. If instead Claude asks your permission to run it, the guard isn't
   active. Say no, quit, and see "If your setup is different" below.
3. Type `/my-year-with-claude` and answer its few questions.
4. It asks your permission before each script runs. Approve only commands that start with
   your Python command followed by `-I .claude/skills/my-year-with-claude/scripts/`. That's
   `py -3 -I …` on Windows and `python3 -I …` on a Mac. Say no to anything else.
5. When it's done, open `out/board.html` (double-click it).

**To compare** with anyone else who has run it (a spouse, friends, the team), trade
`.compare.json` files. Yours is in `out`. Put theirs in the `compare` folder and ask Claude
to rebuild the board, or put them there before you start. Up to six people show up on the
scorecard and in a head-to-head under "Just for fun". The file holds only your 12 scores,
six totals, the fun counts and the date of your busiest day, with no text from your chats.
This copy never touches GitHub, so "median PR open to merge" shows a dash.

## If your setup is different

The scripts are plain Python and don't care what computer they're on. Two things might need
adjusting:

- **Your Python command is something else**, like `python` or a full path. Tell Claude at
  the start: *"My Python command is `python`."* It will use that, and you approve commands
  that start with it. The guard accepts `py -3`, `python3` and `python`.
- **The guard didn't run** (the `echo test` check asked your permission). The guard is
  started by the hook command in `.claude/settings.json`, which tries `py`, then `python3`.
  If neither works on your computer, start Claude from your **home folder**, not this one,
  and ask: *"In Downloads/my-year-with-claude/.claude/settings.json, change the hook command
  so it runs `.claude/hooks/guard.py` with my Python, which is `<your command>`. Change
  nothing else, and show me the before and after."* Then open the folder again and repeat
  the `echo test` check. It has to be done from outside the folder, because inside it the
  guard won't let Claude change anything but `out`.

For anything else, ask Claude, started from your home folder, to translate a step for your
system. The one step not to hand off is comparing the checksum to the code you were sent.

## What it reads

**The scripts read, to count:**
- your typed prompts in `.claude/history.jsonl`
- your Claude Code session files in `.claude/projects/`, including the commands Claude ran
  and their output
- pasted blocks, but only to count how many contain something secret-shaped
- Claude's replies in those session files, only to count a few verbal tics ("genuinely",
  "Want me to…?", and so on) and which models answered you, for the just-for-fun section
- your Claude settings, your skill, agent and command folders, and how many memory files
  you have
- the size of each `CLAUDE.md` under a `projects` folder in your home folder
- your claude.ai export, only if you put it in `in`. It comes as several zip files now;
  put all of them there, zipped or extracted.

**What Claude itself sees** (and so what goes to Anthropic, as in any Claude session):
- counts and dates
- the names of your skills, MCP servers and agent types; these also appear on the page
- your project names replaced by labels like "project 3"
- a sample of about 180 prompts you typed, cut short, with anything secret-looking blanked
  out

Claude Code deletes old session files after a set number of days (the `cleanupPeriodDays`
setting), so the counts that come from session files, such as tool calls and auto-approve,
may only cover the last few months. Your typed prompts aren't cleaned up the same way and
usually cover more of the year. The page says which window each number covers.

Claude never sees your pasted blocks, files or command output. The prompt sample is the
one part of your own words that leaves your computer, so it's worth reading the limits below.

## What it can't do

**It writes only to `out` in this folder.** Nothing is installed. Your other projects,
settings and memory are untouched.

**It's offline.** No script uses the network. The finished page uses your computer's own
fonts, so opening it doesn't contact anything either.

**The guard allows a short list and refuses everything else.** While you work in this
folder, `.claude/hooks/guard.py` lets Claude:
- run only the review's four scripts, and look at files in this folder
- write only to `out`

It refuses everything else, including:
- other programs, anything that opens or launches something (a browser, a file, an app),
  web addresses in any command, and command chaining or redirects
- reading outside this folder, or reading your export files in `in` directly (only the
  scripts can, to count)
- web tools, subagents and connectors

If the guard itself hits an error, it blocks rather than letting the action through. The
folder's settings also deny reading your history, transcripts, `.env` files and ssh keys.
Those deny rules still apply if the guard can't run at all.

**To undo:** delete the folder. Claude Code keeps its usual record of this one session,
like any other.

## Honest limits

- The blanking works on shape: anything with letters and digits 12 or more characters long,
  any `name=value` assignment, and whatever follows words like "password" or "pin". A short
  password typed into an ordinary sentence could still reach Claude in this session. The page
  is told never to include one.
- The guard is a safety net, not a sandbox. Your own approval of each command is the other
  half, so read the prompts.
