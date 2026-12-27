---
disable-model-invocation: true
user-invocable: false
---
# Moving the Business Rules Out of the Constitution

Read by `/frg:constitute --move-rules`, in a project whose `constitution.md` still holds the business rules of its areas under "Domain Rules". You decide what goes where, in a list; `python3 scripts/forge/move-rules.py` (below: the script) takes the bytes. Never copy, cut or delete a sentence of `constitution.md` by hand, also not to satisfy a check. What has not moved stays in force, so a run may move a part and a later one goes on.

## 1. Start

1. `.move-rules/list.txt` exists: an earlier run was stopped. The script's `move` goes on with it: section 4. It refuses the list: say why, delete the list, and go on here.
2. `git status --short -- constitution.md docs`: uncommitted changes are the user's; ask for a commit and wait.
3. `python3 scripts/forge/project-docs.py index`: only the documents in the structure (those with `sources:`) can take rules. None: say so, name `/frg:refresh-docs --convert` (documents in free form) or `/frg:onboard`, and stop.
4. Read what the script's `sentences` prints, whole: the chapter, each sentence with its address. Read the rest of `constitution.md`, `.claude/storage-rules.md` → "Where a Rule Goes" and the Rules of those documents.

## 2. Decide

Sentence by sentence, not title by title: under one title some move and others stay. Each sentence and table row goes to one of these:

- **Moves**: a business rule of an area whose document has the structure, **and the code does all of what it says**. Open the file that decides it and compare word by word: when it applies, in which cases, on which record. A comment, the document or another rule proves nothing. Do it for every sentence of an area whose document has the structure: "not compared" is no reason to stay.
- **The code does something else**, does only a part, or not yet: stays, with both sides and file and line. Which of the two is wrong is the user's to decide.
- **Waits for its document**: in free form, or none.
- **Only for now, or not decided**: a temporary state, a question, a decision still open, a note on why. Stays; when the code or a later rule has overtaken it, say so, with what shows it.
- **Stays**: how to build, an invariant of the product, a term that several areas use.

A sentence goes with the one it needs: an exception with its rule, a sentence that points back with the one it points to, a second sentence that a title explains with the title's first. One of them stays: all stay.

Two things you decide one by one, by their own address:
- **A heading** below which nothing is left. It says something about the product, or carries a number or a tag with a reason: it is a rule, or the title of one, and stands in front of the first sentence of that rule. `drops:` is only for the name of a place in the constitution.
- **A block that is no sentence** (code, a comment, HTML) behind a sentence that goes. It cannot be moved. When the sentence needs it, both stay; otherwise it `stays:`, with why it makes sense alone.

Write `.move-rules/list.txt` as `python3 scripts/forge/move-rules.py --help` shows: a line per rule, and the reason for all that stays (what the code does instead, with file and line; the line it contradicts): a later session has only this list. Then run `show`. It refuses what cannot be carried out and names what you have not decided. Correct the list until you can answer for:
- **What stays** of a line, and **what is parted** from the line it belonged to: does each still make sense, and is it still true?
- **What stands nowhere afterwards**: the headings you drop. You name them to the user.
- **Each line it names as alike**, and each term in the glossary that a moved rule is about: does it say the same, or the opposite? A line of the constitution that contradicts a moved rule, or repeats it in other words, you name to the user with both wordings; it is no word of this move.

## 3. The Question

One message in the user's language, for somebody who knows the product and nothing of Forge: no numbers of rules, no tags, no word of this file, no names of files without saying what they are. In this order:
1. What happens: rules about how the product behaves leave the general rule book for the description of the part they belong to, word for word. Nothing about the product changes.
2. What it changes for the user: whoever works on that part gets these rules and must keep them; a change of one is asked first, with the old and the new words.
3. Which rules, by part of the product, each in one plain sentence without names from the code; the counts as `show` prints them.
4. What stays, in a few lines with the reason, and what would let it move; a heading that goes nowhere. The places where the code does something else than the rule: each with what the rule says and what the code does.
5. One question: move these, only some parts, or nothing.

No rule is reworded here. A rule that the user wants in other words, or a contradiction to clear, is a question of its own after the move (`_writing.md` → "Business Rules"). The user leaves something out: change the list, `show` again, and move without asking twice.

## 4. Move

`move` writes one document and takes its rules out of the constitution, then prints what is left to do; do it in this order:
1. **Say it once.** Go through the lines of the document without the mark, those `move` names first. One that says the same as a moved rule goes, also in other words; of one that says more, the rest stays, in the words it has.
2. The check or stamp it names. What it finds wrong is repaired in the document, never in a line marked `[confirmed]`.
3. The commit it prints, as it stands. Its body quotes the unmarked lines that went.
4. `move` again, until it says that all are done and prints what stays, for the report. Stopped in between: `move` goes on where it was.

## 5. End

1. `python3 scripts/forge/move-rules.py check --base <the commit in the list's first line>`. Do it before the list is deleted: the check takes from it which headings and blocks you decided. Something to repair: show it to the user; nothing is deleted or added to make it pass.
2. No business rule of an area is left: the chapter gets the title and the note of `.claude/templates/constitution.template.md`. Otherwise the title stays: a later run finds the rules by it.
3. `.claude/quality-profile.json` sets `enforcementMap`: `python3 scripts/forge/check-enforcement-map.py`. The rows of moved rules stay.
4. Commit that, `rm -r .move-rules`, and report in the same plain words: the counts of the check, what waits and the command that lets it move, and then, as questions, each rule that the code does not keep and each line that contradicts a moved one. What the user drops leaves in a commit of its own that quotes it.
