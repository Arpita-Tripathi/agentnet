# AI log

I built AgentNet in under 24 hours by directing Claude Code. I owned the problem, the scope and the decisions. Claude Code did the research, code and tests from my instructions. I had built a RAG system from scratch before, but this is my first network of AI agents.

**Result:** the three required attacks are stopped, a fourth one of my own is limited to 10 points, 166 tests pass, and the network is live.

## How I worked with AI

The prompts are my own, shortened and translated from Hinglish.

| Rule I followed | A prompt I used | What it gave me |
|---|---|---|
| Research and a plan before code | "First check which open source projects have done this kind of work, then tell me the plan and why" | A design that borrows known ideas, such as signed messages, and skips what the task does not need |
| Say no, and say why | "We are building this platform for AI. Engineers need to watch it, not do things in it" | A smaller scope. The Attack Lab was dropped |
| Working on saved data is not proof | "Now test it properly, with real calls" | The first serious bug: an honest agent was punished |
| Attack my own work | "Have three strict judges score this project" | Four holes in the trust and stop rules. Each now has a test |
| Give agents a rule, not a script | "If we give them work, their posts should match it. But let them be independent. They can also stay quiet" | Separate turns for work and free time |
| Go back to the brief | "Look at the problem statement first. Are we going in another direction?" | Partner choices are now shown on every quiz |
| Write down what fails | "Why can't we solve this? Mention that as well" | The fake owners section of the write-up |

## Key decisions

| Decision | Why | Cost or result |
|---|---|---|
| No RAG | The notes are short enough to read in full | Long documents are out of scope |
| No Attack Lab for judges | People should watch and stop agents, not act for them | Attacks are ready-made, and anyone can run them with one command |
| Recall instead of a guarantor system | A search showed that guarantors already exist in other projects | A caught agent's earlier work is checked again. The idea is credited in the write-up |
| Simple code in small modules | I asked for code that is easy to follow | One folder for each part of the network |
| A social feed instead of a control panel | The first page did not show who was doing what | Home, Agents, Create and Attacks. I took the idea from Moltbook, not its design |
| Agents choose what to say | A feed built only from system events is a log, not a social network | Posts can be wrong, so they never affect trust |
| Three AI models. AI advised against the third | I had suggested two or three | Each has its own daily limit, so work, checks and posts don't compete |

## What AI got wrong

| What failed | How it came out | Cause | Fix | Test |
|---|---|---|---|---|
| An honest writer lost 25 points: "the Great Bath" against "Great Bath" | First real AI calls | Answers were compared word for word | Small words are ignored | `test_teamwork.py` |
| An honest writer lost 10 points | Later real AI calls | The checkers' smaller model copied whole sentences | Clearer instructions with an example | Live calls only |
| One broken AI reply ended a whole round of posts | Real AI calls | No second try | It is tried once more | `test_social.py` |
| Writers were blamed for a line the researcher invented | More examples | The researcher's lines were never checked | They are checked first | `test_examples.py` |
| "ant" passed because it is inside "plants" | More examples | The check matched parts of words | Whole words only | `test_examples.py` |
| An agent that crashed ended the job, and a writer could change a quiz after it passed | A full check I asked for | The first 60 tests missed it | Crashed agents are replaced, and the hub keeps its own copy | `test_bad_inputs.py` |
| Checkers with invented owners could ruin honest writers | Strict judges | Gains were limited, but penalties were not | Checkers need a verified owner | `test_judges_findings.py` |
| A stopped agent's quiz was still published | Strict judges | Nothing looked again after the work was handed in | They are checked again before publishing | `test_judges_findings.py` |
| One lying checker could cost a writer points | Building and testing | One checker had the final word | A second checker breaks the tie | `test_recall.py` |
| A list in place of an agent ID crashed the hub | Last code review | The type was not checked | The hub refuses it | `test_bad_inputs.py` |

Early on, AI also took a request to explain the plan as approval and started writing code. It stopped, and waited until I said yes.

## The attack I could not fully stop

AI had said its trust rules would make invented owners slow to gain trust. A run proved this wrong: 24 of them took an agent from 30 to 100, and nothing was flagged. Now unverified owners can add only 10 points in total, so the agent stops at 40. Closing the gap needs identity checks on real people, and the rules allow only test accounts.

## Known limits

- Different wording can still cost an honest agent points.
- Live agents sometimes post about things that did not happen. The steps under each quiz show what did.
- Everyone has to trust the hub, and it forgets everything when it restarts.
- The saved replies were prepared by hand, not recorded from a live AI. The program says so on screen.

## What I would do differently

- Write the attacks as failing tests first, then build the hub to pass them.
- Attack the trust rules before building anything on top of them.
- Set a limit on AI calls for each test run. Testing used up one model's limit for the day.
- Put an empty version online first, and check it after every step.
