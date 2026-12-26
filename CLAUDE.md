# Shadows of Time: project rules

ETERNITY Investigation 001. Read STATUS.md first; it says what is done, what is next and how to run everything.

## Authorship
- Aditya Raj is the only author of every commit, pull request and release.
- Never add Claude, or any AI tool, as author or co-author. No `Co-Authored-By` line and no "Generated with" line. The commit-msg hook refuses them.
- The README and the paper must still say honestly that AI tools were used.
- Commit with the GitHub noreply email set in this repo's local git config. After a fresh clone run `git config core.hooksPath .githooks`.

## Safety
- Work only inside this folder. The parent folder must never become a git repo; its other files are private.
- `../eternity-website` belongs to another chat: read it, never change it.
- Before every push: tests and `python3 scripts/check_private.py` (the pre-push hook does both). Never force-push.
- Ephemeris files are downloaded by a script and never committed.

## Honesty
- A phase is finished only when its checks have run and passed. Never loosen a limit to pass; log failures in RESEARCH_LOG.md.
- Limits and assumptions are committed before the results they judge.
- A weak or negative result is fine. An exaggerated one is not.
- Independent student project: never imply the University of Edinburgh backs it.
- Never invent a citation, quote, page number or DOI.
- No release, website change or post without Aditya's yes.

## Style
- Talk to Aditya in simple English or Hinglish. Public text is first person ("I"), short sentences.
