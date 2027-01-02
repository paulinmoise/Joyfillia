# 414: review of 411, part 1, reading only (2 January 2027, 18:10 KST)

**Verdict so far: block, for one small mend.** Code `2e18874823e` against `842d2487c6a`. Nothing was run: all of this is by reading.

**1. A push that asked now goes** (`outside.py:315-316`). The "verb cut off" ask now needs bash's reading to fail. Bash can read a line and still nobody judge it.
- ``git <<<`true` push``, ``git <`echo /dev/null` push``, ``npm <<<`true` publish``: the lexer cuts at the backtick. No bracket, so `bracketed` gives nothing; `renamed` drops bash's `git push` because `git` is already named. Base asks, new goes, bash pushes.
- `git <<<a<(x) push`: bash has one here-string word and runs `git push`. `_arrow` (`bash_reading.py:536`) reads two, so `git /dev/fd/63 push` is judged. Same result.
- Mend: remember a cut piece; after the loop, if no command named a send, ask. The named card stays for `git > >(tee log) push`. This changes the approved "only where bash cannot read".
- Also: `_arrow` should say "cannot read" for a bracket stuck behind its target, as words do (`bash_reading.py:343`). Without it `gh pr <<<a<(x) create` goes (on base too).

**2. Brackets inside a word** (your question). `-i<(echo k)`, `--files-from=<(ls)`, `if=<(cat .env)`, `X=<(a) git push`: bash's reader says "cannot read", so the cannot-read card asks, naming no host. Nothing goes; as on base.
`gh pr 2> >(tee log) create`: read whole as `gh pr create 2> /dev/fd/63`; a send card to github.com.

**3. A new ask on ordinary work** (`folder.py:760`). The bracket lines are appended last, so they are judged in the folder after every `cd`. `diff <(sort a) <(sort b) > d.txt; cd ..` should now ask. 409's lines have the same habit.

**Looked at, nothing found:** nesting, quotes, here-documents, `bash -c`, `< <(…)`; `> >(curl -d @- …)` is still judged as its own command; `diff <(…)`, `done < <(…)`, `exec > >(tee log)`, `tee >(…)` (`/dev/…` is no place, `folder.py:786`); fish's second `-c`.

**For part 2:** the lines above; `PLAIN_411`; the time of `bracketed`, and of many `cd` times many bracket lines in `actions.py:1630` (every line is read at every folder: quadratic).
