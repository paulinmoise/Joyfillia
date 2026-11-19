# GwizaApp: requirements and risks

What must be true of GwizaApp whatever is built, and what could go wrong. The features are in [the features](features.md); the reasons behind the larger rules are in [the decisions](../decisions/).

## Requirements

| Requirement | Detail |
|---|---|
| The name | The app is **GwizaApp** everywhere: the window, the installer, the website, the documents. **GwizaBot** appears only in the bot features, as the name of the standing staff of Agents. Exactly where is settled with the screens |
| Platforms | Windows 11 (22H2 or later) first. A Mac version after the first public release. Linux later |
| One installer | A person installs GwizaApp and it works. No Docker, no WSL, no database server |
| Local first | Projects, the Brain and keys never leave the computer unless the person publishes something. An account is optional |
| The online service | Holds only what must be online: the account, the licence, credits, published copies, the store, the update feed |
| Plans from AI vendors | Used only through the vendor's own unmodified program, signed in by the person inside that program. GwizaApp never collects, stores or passes on a plan's sign-in, and never pays for or resells that usage |
| The letters | Building does not wait for them. The two letters, to Anthropic and to OpenAI, are sent before the first public release. Until an answer comes, each vendor program has a switch |
| Approval | Nothing is sent outside the Company, spent, deleted or installed without the Owner's yes, unless he relaxed that rule for an Agent. Spending and public posting cannot be relaxed |
| Budgets | An Agent that reaches a Budget pauses and asks. Work on credits and on a key is counted; work on a plan is shown as "on your plan" |
| Secrets | No password, key or token in the Brain, in a project's files, or in what a model reads |
| Plugins | Each runs shut in a box: no reach into the computer, the internet or files beyond what the person was shown and allowed |
| Licences | Only code under MIT or Apache-2.0 goes inside. Nothing from another product: no code, file, wording, drawing or name |
| The engine | The engine GwizaApp is built on is never edited, so its updates can still be taken. GwizaApp's parts are added beside it |
| Memory tiers | 8 GB: light mode, the Chief of Staff plus one Agent at work, keyword search only. 16 GB: four Agents at once. 32 GB: eight at once. These are targets, not measurements |
| Power | Agents work only while the computer is on and GwizaApp is running. Loops and incoming messages wait until then; a Loop missed while the computer was off runs once at the next start |
| Usage statistics | None are collected |
| Honesty | Nothing runs on sample data. A part with no real source shows an empty state or is hidden |
| Language | English first, with all on-screen text kept in one place so other languages can be added |
| Accessibility | Everything can be reached by keyboard. Colour is never the only signal. People who ask Windows for less motion or less transparency get it |

## Risks to face early

| Risk | Why it matters | Where it is faced |
|---|---|---|
| A vendor's terms for a public product | Running a person's own Claude Code program is the route Anthropic's pages allow, with conditions: the program is not modified, each person signs in to it themselves, and GwizaApp neither pays for nor resells the usage. Whether a staff of Agents on one plan is "ordinary use" is the vendor's call | The letters, before the first release. The switch for each vendor program keeps a "no" small |
| Approval inside a vendor's program | When Claude Code or Codex does the turn it uses its own tools, so GwizaApp's checks may not see a send | The first check of stage 2. If it fails, such an Agent is limited to files |
| Selling model usage | Hosted models mean GwizaApp pays the model companies and is paid by its users. Each company's terms for that, a payment company, and a guard against misuse of the starter credit are all needed | The design of stage 7 |
| Taking payment | Which payment company can be used depends on the country the business is registered in. Not checked | Before stage 7 is designed |
| Running a service | A service has a monthly cost, holds people's email addresses and payments, and must not go down | The design of stage 7 |
| Signing | A public Windows installer needs a code-signing certificate, or Windows warns every person who installs it | Stage 7 |
| The engine moves | The engine's desktop app changes daily at its source. Every screen GwizaApp adds makes its updates harder to take, and a few engine functions GwizaApp uses are not promised to stay ([foundations](../engineering/foundations.md)) | Checked after every engine update |
| No barrier on Windows | Without containers there is no sandbox: an Agent that may run commands runs them with the person's own permissions. Folder limits and Approval are rules GwizaApp applies in its tools, not walls | Stated to the person; an Agent's own computer in the cloud comes after release |
| The size of it | GwizaApp is a large product. Without a date, stages can grow | A date for the first release is set after stage 1, when the pace is known |
| Small screens | The screens were drawn for a 1440 x 900 window. A compact layout for a small laptop has not been designed | Stage 1 |
| 100 Agents | The headline number has never been run | Before the first release |

## Still to settle

Nothing here stops stage 1.

| What | When |
|---|---|
| The Owner's approval of the features as the final list | Now |
| The numbers in [Free and Pro](free-and-pro.md) | With that approval |
| Where the online service runs and what it may cost a month | When stage 7 is designed |
| The country the business is registered in, for payment | Before stage 7 is designed |
| A date for the first public release | After stage 1 |
