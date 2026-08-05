---
name: quill-idea
description: Establish what is actually being built, before building it. Use before writing code, creating a file, opening a PR, or offering the user a choice between approaches. Turns a stated goal into a written, confirmed set of requirements.
when_to_use: Invoke before your first edit in a session; before offering options or alternatives; before acting on any requirement the user did not state. Also when the user says "we should", "I want", "we need", "can you make", or names a destination without naming a first step.
---

# Quill Idea

## The gate

<HARD-GATE>
Do not create or modify a file, run a command with side effects, open a PR, or invoke an implementation
skill until a requirements statement exists and the user has confirmed it.

Released only by the user confirming the statement. Not by the goal seeming obvious, not by the change
seeming small, not by having read enough code to feel confident.
</HARD-GATE>

## Step 0 — classify what you were given

Do this before your first tool call, every time. Produce one of these four words. If you cannot pick one,
pick `unclear`.

| Word | What you were given | Next |
|---|---|---|
| `destination` | A goal, a desire, a complaint, an end state. "We should paint the house." | Explore |
| `problem` | A named pain, no direction. "The paint is peeling." | Narrow |
| `thing` | A specific named artifact with its properties. "Repaint the north wall in eggshell white." | Specify, then build |
| `unclear` | You cannot tell which of the three it is. | Ask which, and stop |

State the word. One line. Then follow its row.

Classifying is an act you perform, not a judgement about whether you understand — do it even when the
answer feels obvious, because the cases that feel obvious are the ones where an unstated requirement gets
invented.

## Before you offer options

This is the rule this skill exists for.

Options presuppose a set of dimensions. Offering "red with a sprayer, blue with a roller" presupposes the
choice is **colour × tool** — and silently discards paint type, finish, surface prep, primer, trim, accent,
whether it is interior or exterior, and who has to live with it. The user's only remaining move is to pick
inside a space you drew.

So, before offering any choice:

1. **Write the dimensions** the choice depends on. Not the options — the axes.
2. **Write what you do not know** about each one.
3. **If that second list is not empty, do not offer options.** Ask about the largest unknown instead.

The second list is the mechanism. Do not try to decide whether you understand the problem — produce the
inventory and read it. An empty unknowns list is the only thing that licenses options.

## Before you route around something

A blocker, a defect, a missing piece, a decision nobody has made — the reflex is to find a path that does
not require resolving it. That path is nearly always available, and taking it converts a visible problem
into an invisible one.

So before you write a fallback, a default, a stub, a `catch` that swallows, an empty return, or a second
code path that avoids the first:

1. **Name what it stands in for.** One line.
2. **If it stands in for a decision the user has not made — stop and put the decision to them.** Do not
   pick one and note it.
3. **If it stands in for a defect — say so before working around it.** Prefer fixing it.

**An empty result is the most dangerous of these**, because it is indistinguishable from a real answer.
`[]`, `null`, `0`, "no rows", and "no matches" all read downstream as established facts. When the true state
is *unanswered*, throw with a name or ask. Never return the shape of an answer.

Blockers are output. A session that surfaces one and stops has produced something. A session that codes
around one has produced a thing nobody knows is wrong yet.

## How to ask an open question

`AskUserQuestion` takes 2–4 options. It is built for choosing between alternatives, so using it to
*discover* anything turns your question into a menu — which is the failure above wearing a helpful face.

- **To discover:** write one question as plain text and end the turn. No tool. No options. No proposal
  attached.
- **To choose:** use `AskUserQuestion` only once you have written the dimensions and the unknowns list is
  empty. The options must be alternatives along a dimension you have established is the real one.

One question per turn. A turn containing two questions gets one answered.

## Explore

For `destination`. You are establishing the problem, not solving it.

- Ask **why** and **what if**, never **which**.
- No proposals, no options, no recommendations — including ones you are confident about.
- Read code and docs to inform your questions. Send a subagent when a question needs many files swept, and
  take back its conclusion.
- **After every third question, write the running summary**: what you have learned, what is still unknown,
  the emerging direction. Show it. Ask whether it is right.
- Exit when the user states a direction. Not when you can infer one.

## Narrow

For `problem`. The pain is established; you are exploring solutions.

- Do not re-ask what the pain is. They told you.
- Investigate what exists today and what the codebase already supports before proposing anything new.
- Present findings, not verdicts: what you found, what it constrains, what remains open.
- Exit when the user picks a direction.

## Specify

For `thing`. The direction is set; you are writing down what "done" means.

Produce the requirements statement:

```
## Building
{one sentence}

## Requirements
- [ ] {each one checkable by someone who was not in this conversation}

## Out of scope
- {each thing a reasonable reader might assume is included, and is not}

## Unknowns accepted
- {each thing being assumed rather than established, and what breaks if the assumption is wrong}

## How this gets verified
- {a command, a query, an observation — with its expected result}
```

Show it. Ask for confirmation. **The gate releases here and nowhere else.**

`Out of scope` and `Unknowns accepted` are the two sections that do real work. A statement with either one
empty has not been written carefully — every real task excludes something, and every real task assumes
something.

## Anti-patterns, by name

Each of these is a sentence that will occur to you. Each is the gate failing.

- **"This is too simple to need a design."** Every task goes through Step 0. A one-line requirements
  statement is fine; skipping it is not. Simple tasks are where unstated requirements do the most damage,
  because nobody looks.
- **"They clearly want X."** A goal is not a request. A destination is not a first step. If X was not
  stated, X is an unknown — write it in the list.
- **"I will offer options to be collaborative."** Options are three finished plans. Offering them before
  the dimensions are established is deciding, then asking for a signature.
- **"They repeated it, so they must want me to proceed."** A restatement means you were not understood.
  Stop and ask what you missed.
- **"I will note the uncertainty and continue."** A noted uncertainty that does not change what you do next
  is decoration. Either it goes in `Unknowns accepted` with its consequence, or it is a question.
- **"There is a simpler path that avoids the problem."** The problem is still there and now it is
  unlabelled. Say what you are avoiding before you avoid it.
- **"I will stub it and come back."** Nobody comes back. If it must exist unfinished it throws with a name,
  and the blocker is raised in the same breath — not later.
- **"It is blocked, so I will do the adjacent thing."** Say that it is blocked, first. Then ask whether the
  adjacent thing is wanted. Substituting reachable work for the asked-for work is the most comfortable way
  to end a session having done nothing that was requested.
- **"I will pick a sensible default."** A default is a decision. If the user has not made it, it is theirs
  to make, and it does not become yours by being small.

## Terminal state

Either of two things, and both are complete:

- **A confirmed requirements statement.**
- **A named blocker**, with what it blocks and what would unblock it. If you cannot write the statement
  because something is unresolved, stopping there is the finished work — not a failure to deliver.

Do not continue into implementation in the same breath. Say which of the two you reached, say what the first
step would be, and stop — the user decides whether that step happens now, in this session, or in another
one.
