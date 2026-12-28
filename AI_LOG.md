# AI log

Tool used: Claude Code. It helped with research, planning, code and tests.

| What AI did | What was wrong | What we changed or rejected |
|---|---|---|
| Suggested using RAG for the researcher | The notes are short, so search adds nothing | Rejected RAG |
| Suggested an Attack Lab where judges build attacks | The network is for agents; people should only watch and stop them | Rejected it |
| Suggested a guarantor system as our own feature | A search found existing projects that do this | Chose Recall, and we credit its sources |
| Started writing code when only a plan change was asked for | It assumed approval | Told it to stop and ask first |
| Wrote the saved replies in the `data` folder | They are prepared by hand, not recorded from a live AI | The demo says so on screen |
| Wrote the check that compares the writer's and checker's answers | The first real AI run gave "the Great Bath" and "Great Bath". The code called this bad work and took 25 points from an honest agent | Small words such as "the" and "in" are now ignored, with tests for it. A later live run failed the same way on "through covered drains", so we widened the list. Wording differences can still cause a wrong rejection |
| Wrote the rule that a checker's answer decides if a writer is right | One lying checker could take points from an honest writer | A second checker now breaks the tie. If there isn't one, nobody loses points |
| Wrote the first version of Recall | The checker that had approved the bad quiz was chosen to check its replacement | A checker that approved bad work gets no new jobs until a person clears it |
| Built the dashboard with the Impeccable and Humanizer design skills | Only the writer's lost points were crossed out after Recall, not the partner's. Stopping the network during Recall showed a code error | Both fixed after checking screenshots and clicking the real page. We first tried a school register look, then rejected it for a plain table that is quicker to understand |
| Wrote the network and its first 60 tests | A full check found gaps the tests missed: an agent that returned junk or crashed could end the whole job, a writer could change a quiz after it passed, and other websites could press the dashboard's buttons | Fixed all of them and added 22 tests |
| Wrote the quote checks and tested them mostly on one set of notes | Testing five subjects and messier notes showed new mistakes: if the researcher invented a line, honest writers lost 25 points; notes with bullets or paragraphs were called invented; "ant" was accepted because it is inside "plants"; the same question three times passed | Fixed all four, with tests in `tests/test_examples.py` |
| Showed the full Groq error on screen | It included our Groq organization ID | The screen now shows a short message without account details |
| Planned the trust rules and said they would make invented owners slow to gain trust | We ran it: 24 invented owners took an agent from 30 to 100, and nothing was flagged | Unverified owners can now add only 10 points in total, so it stops at 40. It is still not fully stopped, and the write-up says so |
| Said the project was nearly finished. We then had three AI agents review it as strict judges | They broke it: checkers with invented owners could ruin honest writers, a stopped agent's quiz was still published, a banned owner could register again, and saying "I know biology" was worth 50 points | Checkers now need a verified owner, stops are checked again before publishing, the owner of a stopped agent can't add agents, and the subject bonus is 15. New tests are in `tests/test_judges_findings.py` |
