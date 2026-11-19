# To Anthropic: an app that starts a person's own Claude Code

**A draft for the Owner. Not sent.** Where to send it: Anthropic's sales contact, as its legal page for Claude Code directs for questions about using it in a product (<https://code.claude.com/docs/en/legal-and-compliance>). Read that page again first.

---

Subject: A desktop app that starts the user's own Claude Code: is this within your terms?

Hello,

My name is [your full name]. I am building Joyfillia, a desktop app for Windows, and I want to be sure that the way it works with Claude Code is within your terms before I release it to the public.

**What Joyfillia is.** An app in which a person who does not write code works with AI agents: hands-on in a folder on their own computer, and through a small standing staff of agents for their own work. Everything an agent does runs on that person's computer, in front of them. Joyfillia will be sold: it is free to use with limits, with a paid licence that lifts them.

**What it does with Claude Code.** A person who has a Claude plan can have an agent's work done by the Claude Code program they installed and signed in to themselves. Joyfillia starts that program on their computer, shows what it does, and reads its answer.

- The program is the person's own, unmodified, installed the usual way.
- The person signs in to it themselves, in Claude Code. Joyfillia never signs in for them, never reads, stores or passes on Claude Code's sign-in, and does not present itself as Claude Code to your service.
- Joyfillia does not pay for, resell or meter that usage. It shows the work as "on your plan", apart from anything paid.
- Joyfillia's paid licence is for the app itself. It is never a charge for Claude usage.
- Before anything is sent outside, spent or deleted, the person is asked, also when Claude Code is doing the work.
- A person can run several agents. Joyfillia limits how many such runs happen at once and in a day. [State the numbers the app has on the day this is sent.]

**What it does not do.** It does not offer a Claude.ai sign-in inside the app. It does not take a plan's sign-in to call your models itself. People who want Claude models without a plan use their own Anthropic API key.

**Where it stands.** [Say what is true on the day: whether it is released, how many people use it, in which countries.]

My questions:

1. Your pages say plan limits "assume ordinary, individual usage". Is the use described above within that: one person, on their own computer, whose agents start their own Claude Code, within the limits above?
2. Does offering this in a product sold to the public need an agreement with you, for example your Commercial Terms, and if so, how do I enter into it?
3. Is there anything in how Joyfillia starts, shows or describes Claude Code that you would want changed?

Joyfillia has a switch for this. If your answer is no, it is turned off for everyone. Thank you for your time.

[your name]
[your email]
[country]

---

## What this draft rests on

- Anthropic's legal and compliance page for Claude Code and its Agent SDK overview (<https://code.claude.com/docs/en/legal-and-compliance>, <https://code.claude.com/docs/en/agent-sdk/overview>), read on 16 November 2026. As read then: running the unmodified program is allowed with conditions (each person signs in themselves; the product neither pays for nor resells the usage; a product that runs Claude Code agrees to the Commercial Terms); third-party developers may not offer Claude.ai login in their own applications or route requests through plan credentials on behalf of their users; plan limits "assume ordinary, individual usage".
- What Joyfillia does: [decision 0004](../decisions/0004-a-persons-plan-works-through-the-vendors-own-program.md) and the four checks in the [roadmap](../plan/roadmap.md).
- What has been run: a hand-off of a single Task to Claude Code is built and proved by tests; none has been started on the real app ([what is built](../engineering/what-is-built.md)). An Agent whose every turn is done by Claude Code is stage 2, not built.
