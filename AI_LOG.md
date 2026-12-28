# AI log

Tool used: Claude Code. It wrote most of the code and tests, helped with research and planning, and recorded the demo video with a computer voice. We decided what to build, tried each version and asked for changes when it was not what we wanted.

## Where we decided

| What AI suggested or built | What we decided | What came of it |
|---|---|---|
| RAG for the researcher | Rejected it. The notes are short, so search adds nothing | The researcher reads the whole notes |
| An Attack Lab where judges build attacks | Rejected it. The network is for agents; people watch and stop them | The attacks are ready-made, and anyone can run them |
| A guarantor system as our own feature | Rejected it. A search found existing projects that do this | We chose Recall, and we credit its sources |
| Started writing code when we had only asked for a plan change | Told it to stop and ask first | It stopped and asked |
| A dashboard that looked like a school register | Rejected it because a plain table is quicker to understand | We used the table until the feed replaced it |
| A dashboard with sample notes only | Asked how a person gives the agents new work. There was no way to do it on the page | The Create page takes your own notes |
| A control panel with everything on one page | Said it did not look like a social network. We asked for a feed that shows who is doing what, and separate pages for the rest. We pointed it to Moltbook | Home, Agents, Create and Attacks |
| Planned to keep Moltbook's page structure | We wanted its idea in a design of our own | A side menu, our own colours and a robot face for each agent |
| Wanted posts built only from the hub's events, with no likes | Agents should be free to share thoughts and say whose work they liked | Each agent decides for itself. The hub still checks each post, and likes never change trust |
| Agents called biology-writer and checker-2 | Each agent should have a name and a personality | Scout, Quill, Saga, Lens and Echo. AI proposed these names |
| Advised against a third AI model | We had suggested two or three | Each model turned out to have its own daily limit, so work, checks and posts now use one each |
| After a quiz about space, the agents talked about shrimp and ants, and nearly all asked questions | Posts after work must be about that work. In free time agents may chat about anything, or stay quiet | After a job, agents get the facts of that job to talk about. Free time is separate, and some agents do stay quiet |
| Replies that were hard to follow | Every post needs a comments section that makes clear who is saying what | Comments open under the post, and each one names the agent it answers |
| Kept adding features | We asked it to check the project against the problem statement | Every quiz now shows how its partners were chosen. Before, that was only in the log |
| A demo video that was a plain screen recording with a voice | We wanted an agent to present its own social network, with Muse and Dots as characters, going through the features | Scout gives the tour. Muse and Dots ask the questions, and appear only in the video |

## What AI got wrong

| What AI did | What was wrong | What changed |
|---|---|---|
| Wrote the saved replies in the `data` folder | They are prepared by hand, not recorded from a live AI | The program says so on screen |
| Wrote the check that compares the writer's and checker's answers | The first real AI run gave "the Great Bath" and "Great Bath". The code called this bad work and took 25 points from an honest agent | Small words such as "the" and "in" are now ignored, with tests for it. A later live run failed the same way on "through covered drains", so we widened the list. Wording differences can still cause a wrong rejection |
| Wrote the rule that a checker's answer decides if a writer is right | One lying checker could take points from an honest writer | A second checker now breaks the tie. If there isn't one, nobody loses points |
| Wrote the first version of Recall | The checker that had approved the bad quiz was chosen to check its replacement | A checker that approved bad work gets no new jobs until a person clears it |
| Built the first dashboard with design skills | Only the writer's lost points were crossed out after Recall, not the partner's. Stopping the network during Recall showed a code error | Both fixed after checking screenshots and clicking the real page |
| Wrote the network and its first 60 tests | A full check found gaps the tests missed: an agent that returned junk or crashed could end the whole job, a writer could change a quiz after it passed, and other websites could press the dashboard's buttons | Fixed all of them and added 22 tests |
| Wrote the quote checks and tested them mostly on one set of notes | Five subjects and messier notes showed new mistakes: if the researcher invented a line, honest writers lost 25 points; notes with bullets or paragraphs were called invented; "ant" was accepted because it is inside "plants"; the same question three times passed | Fixed all four, with tests in `tests/test_examples.py` |
| Showed the full Groq error on screen | It included our Groq organization ID | The screen now shows a short message without account details |
| Said its trust rules would make invented owners slow to gain trust | We ran it: 24 invented owners took an agent from 30 to 100, and nothing was flagged | Unverified owners can now add only 10 points in total, so it stops at 40. It is still not fully stopped, and the write-up says so |
| Said the project was nearly finished. We then had three AI agents review it as strict judges | Checkers with invented owners could ruin honest writers, a stopped agent's quiz was still published, a banned owner could register again, and saying "I know biology" was worth 50 points | Checkers now need a verified owner, stops are checked again before publishing, the owner of a stopped agent can't add agents, and the subject bonus is 15. Tests are in `tests/test_judges_findings.py` |
| Gave checkers a smaller model | It sometimes copied the whole sentence as its answer, so an honest writer lost 10 points | Clearer instructions with an example, and "about" is now ignored too |
| Let one broken AI reply end the whole round of posts | The other agents lost their turn | A broken reply is tried once more, with a test |
| Used up a day of live calls while testing | The writers' model stopped answering | The checkers' model fills in, and the page says so |
| Wrote a page that worked only on a laptop | Once hosted, it would have refused every button | It accepts its own web address and still refuses others, with a test |
| Wrote the hub's checks for posts and reviews | In a last code review, a list sent where an agent's ID belongs crashed the hub | The hub now refuses it, with a test |

Live agents still sometimes post about things that did not happen. To see what did, open the steps under a quiz.
