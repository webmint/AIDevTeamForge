---
disable-model-invocation: true
user-invocable: false
---
# Moving the Business Rules Out of the Constitution

Read by `/frg:constitute --move-rules`, in a project whose `constitution.md` still holds the business rules of its areas. They move word for word into the documents of their areas; nothing about them is decided anew. Nothing gets lost when you stop: a rule stands in one of the two places at every commit, and what has not moved stays in force where it is. So a run may move a part, and a later one goes on.

## 1. Start

1. Read `constitution.md` whole, `.claude/storage-rules.md` → "Where a Rule Goes" and `.claude/commands/_project-docs.md` → "The Rules Section".
2. `git status --short -- constitution.md docs`. Something is uncommitted: `python3 scripts/forge/project-docs.py moved` says whether it is a stopped run (rules that left the constitution or stand in both): finish that document by section 4 first. Otherwise it is the user's: ask them to commit it, and wait.
3. Keep the commit of now: `git rev-parse HEAD`, below `<start>`.
4. `python3 scripts/forge/project-docs.py index`, then read the documents in the structure (those with `sources:`) that rules may move to. Without one: say that the documents come first, name the command (`/frg:refresh-docs --convert` for those in free form, else `/frg:onboard`), and stop.

## 2. Sort

Take chapter 5 sentence by sentence, then the business rules in the other chapters. Each sentence, table row and note goes to one of these:

- **Moves**: a business rule of an area whose document has the structure, and the code keeps it. You have the symbol and the file that decide it: from the document's unmarked line that says the same, or looked up and read.
- **Waits for its document**: the area's document is in free form, or there is none.
- **Stays**: a rule on how to build, or an invariant of the product. A term that several areas use stays; what a term says about one area's thing is a rule of that area.
- **The code does something else**, or does not have it yet: it stays, and you name both sides with file and line. Whether the code or the rule is wrong is the user's to decide.
- **True only for now, or not decided**: a temporary state, an open or closed question, a pending decision, a note on why or when. It stays, unless the user names the document that takes it word for word (a planning source, another section of the area's document). One that the code or a later rule has overtaken: say so, with what shows it.

Sentences that need each other go together: an exception with its rule, a sentence that begins with "it" with the one before, a table with its headings (it moves whole or stays). If one of them stays, all stay.

## 3. The Yes

One message, in the user's language: per document the rules that move, each by its number or its first words, with their count, and which of them become unmarked because they were `from code, not confirmed`; then the other four groups, with the reason and what would let them move; that no word changes, and that a script compares every sentence. Then one question: move them all, only into the documents the user names, or nothing. A rule that the user wants in other words moves as it is; the new words are a question of their own afterwards (`_writing.md` → "Business Rules").

## 4. Move, One Document After the Other

1. **Into the document**: under Rules, among the business rules (not after the technical boundaries), a line for each rule: `- [confirmed] <its sentences, unchanged> — ` and the place; without the mark when it was `from code, not confirmed`. A paragraph is cut into rules only between sentences that stand alone. A number or a title that others cite (`BR-4 Cost`) stays in front of the first one. Tags in square brackets do not go along: they leave the constitution with their sentence (step 5 keeps what they say).
2. **Once only**: go through the unmarked lines there, one by one. One that says the same as a moved rule, or as one that stays in the constitution, goes, also when its words differ; of one that says more, the rest stays, in the words it has. `moved` (step 4) names those that the same code decides: each gets an answer, gone, shortened or something else. Add the deciding files to **Sources**.
3. **Out of the constitution**: the same sentences with their tags, and a heading or a numbered title that is left with nothing. No other word changes. Then read what is left of each rule: a sentence that no longer stands alone (it points back to one that went) belonged with it, so both go, or both come back.
4. `python3 scripts/forge/project-docs.py moved` until it exits 0, then `python3 scripts/forge/project-docs.py check <document>`: nothing but `stale:` is left. A document that was not stale before is stamped (`_project-docs.md` → "Finishing").
5. Commit the two together: `git commit -m "docs: move the rules of <area> from the constitution to <document>" -- constitution.md <document>`. Its body quotes the tags left behind that hold a reason or a date, and the unmarked lines that went.

## 5. End

1. `python3 scripts/forge/project-docs.py moved --base <start>` exits 0: every sentence that left the constitution stands in one document. Show its last line to the user.
2. Chapter 5 holds no business rule of an area any more: it gets the title and the note of `.claude/templates/constitution.template.md`. Otherwise it keeps its title, by which a later run and the writers of documents know that rules still wait there.
3. `.claude/quality-profile.json` sets `enforcementMap`: `python3 scripts/forge/check-enforcement-map.py`. The rows of moved rules stay: they name what enforces them. Tell the user that a rule in a document is not asked for a row.
4. Commit what these steps changed. Then report: how many rules moved and where; what waits, with the command that makes its document (then run this again); each rule that the code does not keep, as a question; what is overtaken. What the user drops then leaves in a commit of its own, whose message quotes it.
