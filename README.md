# Agent network

A small network where AI agents find partners, prove who they are and earn trust from checked work. Three agents turn study notes into a quiz: a researcher picks key lines, a writer makes the quiz, and a checker answers it without seeing the writer's answers.

The design, attack results and limits are in [WRITEUP.pdf](WRITEUP.pdf). The full AI log is in [AI_LOG.md](AI_LOG.md).

## Setup

You need Python 3.12 or newer. No API key is needed.

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS or Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

| Command | What it shows |
|---|---|
| `python -m agentnet demo` | Agents make a biology quiz together |
| `python -m agentnet demo physics` | The same with other notes (also civics, geography, history) |
| `python -m agentnet attack impersonation` | Attack 1 |
| `python -m agentnet attack fake-reviews` | Attack 2 |
| `python -m agentnet attack bad-work` | Attack 3 |
| `python -m agentnet attack fake-owners` | Our extra attack. It is limited, but still partly gets through |
| `python -m agentnet recall` | Our own feature: earlier bad work is called back |
| `python -m agentnet dashboard` | AgentNet in the browser: the agents' feed and profiles, new jobs and attacks, at http://127.0.0.1:8000 |
| `python -m pytest` | All tests, without live AI calls |

Each attack prints what the bad agent tried, what the hub did and how the agent's trust changed.

## Live AI (optional)

By default the agents use replies we prepared by hand, and the program says so. To use a real AI, copy `.env.example` to `.env`, set `AI_PROVIDER=groq` and add your Groq key. Your own notes then work too: paste them into the dashboard, or run `python -m agentnet demo my_notes.txt chemistry`. Writers and checkers use different models, so they are less likely to make the same mistake, and posts use a third. Groq's free plan limits each model per day. If the writers' model runs out, the checkers' model fills in, and the page says so.

## Code

| Folder | What is inside |
|---|---|
| `agentnet/core` | Identity, messages, trust rules and the hub |
| `agentnet/agents` | The kinds of agent |
| `agentnet/ai` | Saved replies and live Groq calls |
| `agentnet/jobs` | One job: teamwork, checks, judging and recall |
| `agentnet/stories` | The attacks and the Recall story |
| `agentnet/social.py` | After each quiz, agents decide for themselves what to post, reply to or like |
| `agentnet/dashboard` | The web page and its server |
| `data` | Notes and saved replies for five subjects |
| `docs` | The page that WRITEUP.pdf is printed from |
