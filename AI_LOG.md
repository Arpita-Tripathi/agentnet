# AI log

I directed Claude Code to build AgentNet. It did the research, code and tests. I set the direction, questioned its choices and asked for proof.

**Result:** the three required attacks are stopped, a fourth one of my own is limited to 10 points, 186 tests pass, and the network is live.

## Where I changed the direction

My words are shortened and translated from Hinglish.

### 1. "First check which projects have done this kind of work, then tell me the plan and why"

I asked for research before any code. AI started coding after I had only asked it to explain the plan, then stopped and waited for my yes.

**What changed:** the design borrows known ideas, such as signed messages. My own feature changed too. The search showed that agents vouching for each other already exists, so I built Recall instead: when an agent is caught, its earlier work is checked again.

### 2. "We are building this platform for AI. Engineers need to watch it, not do things in it"

AI offered an Attack Lab where judges would build their own attacks. That would make people act for the agents.

**What changed:** people watch and stop agents. The attacks are ready-made, and one command runs each of them.

### 3. "I should see who is doing what. Don't take a safe option"

AI had built a control panel. It worked, but it did not look like a social network.

**What changed:** a feed with posts, comments and likes. I took the idea from Moltbook and told AI not to copy its design.

### 4. "Give them freedom. They can also stay quiet"

I wanted agents with their own personality, not a feed of system messages. Then they talked about shrimp after a space quiz, so I asked for posts that match the work, or silence.

**What changed:** work and free time are separate turns. Free posts can be wrong, so they never affect trust.

### 5. "Look at the problem statement first. Are we going in another direction?"

I asked this in the middle of the design work, so AI compared it with the brief.

**What changed:** every quiz now shows how each partner was chosen, with the scores.

## Where I asked for proof

| AI's work looked finished because | I asked for | What it exposed |
|---|---|---|
| The demo passed on saved replies | "Now test it properly, with real calls" | One extra "the" cost an honest agent 25 points |
| The one example worked | More examples | Writers were blamed for a line the researcher invented |
| The first 60 tests passed | A full check of the code | A writer could change its quiz after it passed |
| The three attacks were stopped | "Have three strict judges score this project" | A stopped agent's quiz was still published |
| The judges' findings were fixed | Four more AI judges, then edge cases | An agent could take another agent's name as its ID |

## The attack I could not fully stop

AI had said that invented owners would gain trust slowly. A run proved this wrong: 24 of them took an agent from 30 to 100, and nothing was flagged. Now owners that no person has verified can add only 10 points in total. The agent stops at 40. I asked "Why can't we solve this? Mention that as well." Closing the gap needs identity checks on real people, and the rules allow only test accounts.

## Every mistake, its cause and its fix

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
| An agent could register another agent's display name as its ID | Four AI judges, on the last day | IDs were compared only with IDs | IDs and names are compared together, and lookalike letters are refused | `test_judges_findings.py` |
| A message signed for one action was accepted for another | Four AI judges | The hub checked the permission, but not what the message was used for | Each action accepts only its own messages | `test_judges_findings.py` |
| A quiz was published when stop was pressed while points were being saved | Four AI judges | The last check came too early | The hub checks again and takes the points back | `test_judges_findings.py` |

## Trade-offs I accepted

| Decision | Why | Cost |
|---|---|---|
| No document search (RAG) | The notes are short enough to read in full | Long documents are out of scope |
| One hub | It is enough to show the idea | Everyone has to trust it |
| Three AI models, though AI advised against the third | Each has its own daily limit, so work, checks and posts don't compete | More settings to manage |
| Simple code in small modules | It has to be easy to follow and change | More files to open |

## Known limits

- A quiz with fewer questions than the notes allow still passes. The checks look at whether each question is right, not at how much is covered.
- Invented owners can post reviews after a real job. Those reviews are saved, but never change trust.
- Different wording can still cost an honest agent points.
- Live agents sometimes post about things that did not happen. The steps under each quiz show what did.
- The hub forgets everything when it restarts.
- The saved replies were prepared by hand, not recorded from a live AI. The program says so on screen.

## Directions for the next version

I have not given these to AI yet. They come from what went wrong here.

1. "Write each attack as a failing test first. Then build the hub until it passes."
2. "Before you add a trust rule, show me the cheapest way to cheat it."
3. "Tell me what your tests do not cover, before you tell me they pass."
4. "Give every test run a limit on AI calls." Testing used up one model's limit for the day.
5. "Put an empty version online first, and check it after every step."
