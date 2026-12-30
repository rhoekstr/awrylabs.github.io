# Documentation for AI agents

Someone asks their AI for "a library that…". It should find ours, and know how to use it. This is the standard for our libraries (Gravel, Kindling, Tekmor, Timbrel) and how we check it. Each library's own repository does the work. This file says what good looks like.

What helps an agent helps a person in a hurry, so there is one set of documentation, not two.

## What the evidence says
- **Examples teach agents more than descriptions or lists of parameters do.** With documentation of a less common library to look up, models did 83% to 220% better, and most of that came from example code ([study](https://arxiv.org/abs/2503.15231)).
- **GitHub searches only a repository's name, description and topics,** unless told otherwise ([GitHub](https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories)). The README doesn't count.
- **Extra files for agents are oversold.** Overviews of a repository didn't help agents, and context files raised the cost by over 20% ([study](https://arxiv.org/abs/2602.11988)). When Vercel shipped its documentation as a skill, agents never opened it in 56% of cases. A short index the agent always sees worked best ([Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)), but that one goes in the user's project, not ours.
- **Google says AI search needs nothing special** ([guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)). So no `llms.txt` for now.

## The standard

### Found
1. **The GitHub description uses the words people type,** starting with what it is: "Python library for…". Topics cover the rest, up to 20.
2. **It's on the registry people search:** PyPI, and crates.io for Rust. The summary there says the same as GitHub's, with keywords and a link to the documentation.
3. **GitHub recognizes the license.** Keep `LICENSE` as the full text. For Apache 2.0, your copyright line goes in the blank its appendix leaves for it, not above the text.

### Started
4. **The README's first screen has it all:** what it is in one plain sentence, one install command, and one example that runs as pasted. Build instructions for contributors come later.
5. **If the obvious package name is somebody else's, say so there,** and never use the wrong name in an error message.
6. **The first example uses the reader's own data,** a small table or list written out in the example, not a file they don't have.

### Used
7. **`examples/` has a complete program for each of the three or four most common jobs,** named after the job. Tests run them, so they can't go stale.
8. **Say what surprises people:** units and ranges, defaults that change results, what an input must not contain, and what the library doesn't do.
9. **Errors say what to do next.** An agent reads the error before it reads the manual.
10. **It works offline too.** `help()` on each main function shows its arguments, units and a short example, because the installed package is what an agent has in front of it.
11. **Give it a way to check the result in numbers.** An agent can't hear a sound or judge a map by eye. Show what to measure and what a good answer looks like: a file's length and the loudness of each side, a count of places cut off, a score against best sellers. Make it a fair comparison: if people buy things again, leave repeat purchases out, because a list of best sellers never repeats what someone already has.
12. **Say when to use something else.** An honest limit is what gets a tool recommended for the right job.

## How we check it
After each release of a library, and once a month for all of them:

1. **`python3 scripts/check-agent-docs.py`** looks at GitHub and PyPI, and shows where each library comes up in GitHub's search. It takes about a minute.
2. **Search the web** for each kind of library without naming ours. Write down what comes up instead.
3. **The agent test.** Give a new agent an ordinary job, the library's name and nothing else. It may use only the public web and the installed package, and it checks its own answer another way. It reports the path it took, every stumble with the exact error, and the three changes that would have helped most. Use a different job each time.
4. **Run anything it suggests** before passing it on, then send it to the library's session. Add a line below.

Repeat the same job only to see whether a fix worked. One run is an anecdote: it shows where an agent can stumble, not how often.

## Results
| Date | Library | The job | Finished | Found by web search | Biggest stumble |
| --- | --- | --- | --- | --- | --- |
| 2026-12-28 | Gravel 5.0.1 | Flooded roads and two hospitals, from a list of junctions and roads | Yes, matched a separate check | No | No example of building a network from your own list near the top |
| 2026-12-28 | Kindling 1.0.4 | Recommendations from an orders file, compared with best sellers | Yes | No | `kindling` on PyPI is another package |
| 2026-12-28 | Tekmor 1.0.0 | Menus, search and related products for a small shop | Yes, menus rough without a language model | No | Not on PyPI yet, and an extra field such as a price is an error |
| 2026-12-28 | Timbrel 0.0.1 | Rain, thunder and a piano in one file, then a new sound | Yes, in about a minute | No | No install command, though one line works |
| 2026-12-29 | Timbrel 0.1.0a1 | A 32-second surf and piano loop, and a one-second chime, for a game | Yes, in under three minutes | No, only GitHub's own search | Saving the first round of a loop leaves a hole, because it fades in from silence |
| 2026-12-29 | Gravel 5.1.0 | Which single road would hurt a small town's hospital access most, with residents | Yes, in under two minutes, matched a separate check | Yes for road network fragility and resilience, no when the question was about hospitals | No single call ranks roads by people who lose a service, and the README's ranking example counts junctions instead |
| 2026-12-29 | Gravel 5.2.0 | Icy roads, a bridge that might close and two fire stations: who is over 10 minutes away, and which road to plow first | Yes, in under three minutes, matched a separate check | Not in a planner's words, yes for road network fragility | Nothing covers which road to plow or repair first, because `rank_roads` only closes roads |
