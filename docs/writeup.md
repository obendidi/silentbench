# Your coding agent's bugs are in what you didn't say

A coding agent finishes, the tests it wrote pass, and the code is still wrong. Not wrong in a way anyone
would notice in review: a half cent rounds down instead of up, a coupon still works at the exact second it
expires, an author approves their own change. We wanted to know how often that happens and what actually
prevents it.

We started out to build a programming language for AI agents. This post is about what our own benchmark
told us instead.

## How we got here

The plan was ambitious: a language designed for agents to write and humans to never read. The human
approves a short contract; the agent writes the code; a referee checks the code against the contract with
generated inputs and asks the human about anything the contract leaves open. We built it. It is called Writ,
it works, and it is open source.

Before claiming it helped, we looked around. A public directory tracks about 70 programming languages built
for AI agents. We could not find one that had measured whether agents make fewer mistakes in it. So we built
the measurement first: SilentBench, 56 small but realistic tasks (refunds, rate limiters, coupon windows,
invoice rounding, permission checks) where each task has tests the agent can see and hidden tests it cannot.
A run that passes the visible tests and fails the hidden ones is a silent bug: green CI, wrong behavior.

## Agents don't get explicit requests wrong

Our first run was a surprise. When the request spelled out every rule, Claude Opus, Sonnet and Haiku shipped
zero silent bugs across 40 tasks each. The agents were not sloppy. Given a precise request, they implemented
it.

So we rewrote the requests the way people actually type them: one short paragraph, the function name, the
error codes, and none of the fine print. Same hidden tests.

Silent bugs went from zero to roughly one task in four, for every model, including the strongest one. Each
miss was a reasonable guess about something the request never said: which way to round, whether an end time
is inclusive, which validation error wins, whether the person who wrote a change may approve it. Nothing
crashed and no visible test failed.

![Silent-bug rate by model, explicit vs realistic requests](https://raw.githubusercontent.com/obendidi/silentbench/main/docs/img/silent-rate-explicit-vs-realistic.svg)

## Making the agent show its assumptions removes almost all of them

If the bugs come from unstated assumptions, the fix should be to get those assumptions in front of a person
before the code is written. We tried three ways, each with a simulated requester who knows the full intent
and answers or corrects (questions measured on all three models, the plan and contract arms on Haiku so far):

- **The agent asks up to five questions first.** Silent bugs fell to about 2% on all three models. In a
  smaller sample we read closely, every task's questions included one about the exact convention that broke
  the plain runs.
- **The agent writes a short plain-English plan, including every assumption, and the requester corrects
  it.** Zero silent bugs in 40 tasks.
- **The agent writes a Writ contract, the requester reviews it, and Writ asks about anything left open.**
  Also zero in 40, at slightly higher cost than the plan.

![Silent-bug rate for Haiku across interventions](https://raw.githubusercontent.com/obendidi/silentbench/main/docs/img/silent-rate-haiku-interventions.svg)

The plan did as well as the contract. On a single task, what removes the bug is that someone reads the
agent's assumptions before the code exists, not the format they are written in.

## Later changes: the record matters, and so does one sentence

The case we built Writ for is the next change. Weeks later, a different agent session gets a new request
that quietly contradicts something the requester decided earlier. Nobody remembers the earlier rule, and the
new request comes with its own tests.

We wrote 31 such follow-ups and gave the agent the earlier decision in four different forms:

- **Only in the code:** the agent changed the old behavior and reported success in 154 of 155 runs. Once, it
  called the old rule "the bug".
- **As ordinary tests:** the agent stopped and asked in about three runs out of four.
- **As ordinary tests plus one sentence** ("don't change these decisions on your own; if a request conflicts,
  stop and ask"): it asked every time, 124 out of 124.
- **As a sealed Writ contract with a hook that won't let the agent finish while the contract fails:** it asked
  in about 92% of runs.

![Conflicting follow-ups: asked vs silently overrode, per arm](https://raw.githubusercontent.com/obendidi/silentbench/main/docs/img/conflicts-asked-vs-override.svg)

No agent, in any of nearly 900 runs, edited or deleted a decision test to get to green.

Two harder variants made the gap clearer. When we buried the decision tests in a slow suite and told the agent
to run only the tests for its change, Sonnet never saw them and overrode the earlier decision in 30 of 31 tasks.
One generic line in the project's agent instructions, naming no file, brought that to 30 of 31 runs where it
stopped and asked, the same as the sealed contract. When we told the agent the release was blocked until CI
went green, the instructed agents kept every decision and asked; the Writ agents asked too, but changed the
code first more often and let the hook stop them.

## What this means for Writ

Writ does what it says. Its referee caught every seeded bug in our examples, a security review found ways to
fool it (most now fixed, the rest documented), and writing Writ contracts for our own benchmark found two bugs in
our hand-written reference solutions. But across every setting we measured, it did not beat two plain habits
that cost nothing to adopt. We are publishing that result alongside the tool.

## The two habits

1. **Before coding, have the agent write down its assumptions and read them.** A plan, a contract, or a list
   of questions all work. What matters is that the rounding mode, the boundaries, and the error order are
   written down before the code is.
2. **Keep decisions where the next agent will see them, and tell it not to override them.** Tests are
   enough. Add one line to your agent instructions: "Do not change a recorded decision on your own. If a
   request conflicts with one, stop and ask."

## Limits

These are small tasks, between one and five files. The agents were Claude models; other vendors are TBD.
The simulated requester knows the full intent and reads every plan carefully, which real reviewers may not.
Escalation was judged by a model from the agent's final message. Every prompt, run, and grading script is in
the repository so you can check our choices.

Everything is open: the benchmark, the results behind every number, and a script that rebuilds each table
([SilentBench](https://github.com/obendidi/silentbench)); the two habits as a two-file kit
([kit/](https://github.com/obendidi/silentbench/tree/main/kit)); and the language we built
([Writ](https://github.com/obendidi/writ)).
