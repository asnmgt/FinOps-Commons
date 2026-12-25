# Finance Context Pack

An AI can explain a budget. It cannot know what your grant allows, what you have already promised, or who has to approve a payment. This pack tells it.

You fill in one file. A script checks it, does the arithmetic and writes six short files. Load those into whichever AI you choose. The files are yours.

## What goes in

| File | What it holds |
|---|---|
| `00-start-here.md` | How the AI should use the pack, plus any warnings |
| `01-project-facts.md` | Goals, funders, key dates and who decides what |
| `02-money-rules.md` | What each grant allows, sponsor rules and approval limits |
| `03-where-things-stand.md` | Money on hand, promised and expected, each with a source |
| `04-tested-questions.md` | Questions a person has asked and checked |
| `05-limits.md` | What to pass to a person, and what never goes in |

## Try it with a made-up project

```bash
pip install pyyaml
python ai/context-pack/build_pack.py --example
```

The files land in `rendered/context-pack/`.

## Use it for a real project

1. **Get permission.** The project and its fiscal sponsor agree on the AI tool, the type of account and the records to use.
2. Copy `ai/context-pack/pack.example.yaml` to `pack.yaml` at the top of the repo. Git ignores that file.
3. Replace the made-up facts. Every amount needs a source and every position needs a date.
4. Run `python ai/context-pack/build_pack.py`. It lists anything missing.
5. Read the six files yourself. Then load them into the AI, or connect the [MCP server](../mcp-server).

Approval limits come from `context.yaml`. Run `python ai/init.py` if you have not set them.

## Update it every month

Old facts make an AI confidently wrong. After each monthly review:

- Update the cash, commitments and dates.
- Ask the tested questions again and correct the answers.
- Rebuild, then replace the old files in the AI.

The script warns when the numbers are more than 35 days old, or when an answer was last checked before the numbers changed.

## Test it before you trust it

```bash
python ai/context-pack/build_pack.py --for-test
```

This leaves out the checked answers, so the AI has to work from the facts. It also writes `test-sheet.csv`, which holds the answer key. Keep that file away from the AI.

Ask each question twice, in two new chats: once without the pack and once with it. Mark what was right, what needed fixing and how long it took. Five questions will tell you whether to keep going. They will not prove a time saving.

## What the script will not do

- **It will not catch every private detail.** It looks for Social Security, card and account numbers, and for fields about donors or pay. It cannot spot a donor's name in a sentence. Read the file.
- **It will not know whether a source is right.** It only checks that you gave one.
- **It will not send, sign, pay or file anything.** Neither should the AI.

## Run the tests

```bash
python -m unittest discover ai/context-pack
```
