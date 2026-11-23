# Stage 8, after the first public release: the plan

Status: **written for the Owner on 23 November 2026, not yet approved.** It follows [the design](stage-8-design.md) and stands on [the ground](../engineering/stage-7-ground.md). Every phase is worked as stage 7's are ([stage 7's plan](stage-7-plan.md#how-every-phase-is-worked)): briefs, board rows, the fast loop, a security review by a different model for tier 3. Corrected after the second reading (brief 051). As in stage 7, until the Owner's yes to the two new folders, `joyfillia-online/x` is built as `joybot-engine/online/x` and `joyfillia-release/x` as `joybot-engine/release/x`.

**Where the rules live:**

| Rule | The one module that owns it |
|---|---|
| Approval cards and Needs you sent to the paired chat, and answers taken back | `joybot-engine/addon/joybot/phone.py` |
| Voice switched on, on screen | the plugin's `voice/` |
| Where speech is turned into text: local, pinned when voice is switched on | `joybot-engine/addon/joybot/voice.py` (new), on the engine's own voice tools |
| Each Windows-only part behind one seam | `joybot-engine/addon/joybot/system.py` (new), which the parts call |
| What is sent to a cloud computer | `joybot-engine/addon/joybot/cloud_pack.py` |
| Sales and makers' earnings | `joyfillia-online/contract/` (version 2) and the service |

## Phase 1. Voice on this computer

Speak instead of typing and Read aloud, with the engine's local voice tools, off until switched on in Settings. Switching it on pins the local provider as an explicit choice the engine honours (`tools/transcription_tools.py:259-267`), so its fallback to Groq, OpenAI and the rest never runs; a missing local model gives a plain sentence and sends nothing.

- **Owner module:** `voice.py` (the pin); the plugin's `voice/` (the switch and the screens).
- **Files:** `joybot-engine/addon/joybot/voice.py`, `joybot-engine/tests/test_voice.py`, `dashboard/plugin_api.py` (the switch's door), `VERSION`, plugin `voice/model.ts` and its test, the message box's microphone button, `settings/` (the switch), `i18n/en/settings.ts`.
- **Check:** `pytest test_voice.py`: with a Groq and an OpenAI key present, the local model absent and the network refused, a press gives the plain sentence and no request is attempted; vitest passes; on the real app the Owner's words, spoken, appear in the box and a reply is read aloud, with the network shown idle during both; a picture.
- **Tier** 2. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, medium. **Waits on:** stage 7's release; the Owner's yes to the models' download after their licences are read (Needs the Owner 2). **Real app:** yes.

## Phase 2. Answer from the phone, through a messaging app

`phone.py` sends each new Approval card and Needs you line to the one paired chat, through the engine's adapter, and takes "Approve" and "Decline" back: only from the paired person's user id in a private chat, only within 10 minutes. The adapter is set to take messages from that one id only. Pairing by a six-digit code that lasts 10 minutes and allows 5 tries. A card's words pass the engine's redaction and stage 7's key check (`secretscan.py`) before they leave; a long one is cut with "See it in the app". Spends, deletes and installs carry no buttons until the Owner decides (stage 8's design, Needs the Owner 8). The robot's token in the Vault.

- **Owner module:** `phone.py`; the Approvals in the add-on's store stay the one truth.
- **Files:** `joybot-engine/addon/joybot/phone.py`, `joybot-engine/tests/test_phone.py`, `dashboard/plugin_api.py` (pairing doors), plugin `settings/Phone.tsx` and its test, `VERSION`.
- **Check:** `pytest test_phone.py` with a stand-in adapter: an answer from another chat, from a group, or from another user id in the paired chat is refused; a pairing code is refused after 10 minutes and after 5 wrong tries; an answer after 10 minutes is refused and the card stays; a made-up key in a card's command line is not in the message; a long card is cut; a spend card has no buttons; the adapter's allow-list holds only the paired id; the token is in no file or log. On the real app, after the Owner's token is in the Vault, a test card is approved from his phone.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** stage 5's Vault and Approval cards; stage 7's phase 4 (the key check); the Owner's messaging token for the real check (Needs the Owner 3). **Real app:** yes, for the real check only.

## Phase 3. Ready for a second system

An inventory of Joyfillia's Windows-only parts; each called through `system.py`, except the Vault, whose seam is made by stage 5's own brief in `vault.py` (that file is stage 5's); Joyfillia's path rules tested for Mac paths; the Mac half of the build config given Joyfillia's names under `JOYBOT:` markers, with stage 7's feed rule (a release build ignores the feed setting) holding for the Mac updater too.

- **Owner module:** `system.py`.
- **Files:** `joybot-engine/addon/joybot/system.py`, `joybot-engine/tests/test_system.py`, the callers it replaces (named by the inventory, five at most per brief), `apps/desktop/electron-builder.config.cjs`.
- **Check:** `pytest test_system.py` and the add-on's whole suite pass on Windows; `node joyfillia-release/check-identity.mjs` (stage 7) passes for the Mac half too; stage 7's updater test shows a release-stamped Mac strategy ignoring the feed setting.
- **Tier** 2. **Model:** Sonnet 5.5, high. **Review:** Opus 5.5, medium. **Waits on:** stage 7's phase 7a (the identity check). Can start before the release. **Real app:** not needed.

## Phase 4. The Mac build, and its proof

The Mac counterparts behind `system.py` (the keychain for the Vault, a starter script, commands with less permission); the Mac build, signed and notarised; installed and used.

- **Owner module:** `system.py` for the counterparts; `joyfillia-release/` for the build.
- **Files:** `system.py`, its tests, `joyfillia-release/` (the Mac steps).
- **Check:** on a Mac: the add-on's suite passes; the signed build installs and starts; a first piece of work is finished; an update from a feed is installed.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 3; a Mac and the Mac developer account (Needs the Owner 4). **Real app:** yes, on the Mac.

## Phase 5. What is sent to a cloud computer

`cloud_pack.py` makes what goes to an Agent's cloud machine: the Agent's settings, its Workspace's files and the Memories it may read, a key or credits token made for it; never a Vault value or a plan's sign-in.

- **Owner module:** `cloud_pack.py`.
- **Files:** `joybot-engine/addon/joybot/cloud_pack.py`, `joybot-engine/tests/test_cloud_pack.py`, `VERSION`.
- **Check:** `pytest test_cloud_pack.py`: every Vault value and every plan sign-in file is searched for in the package and is not there; a Memory of another Workspace is not there.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** stage 5's Vault. **Real app:** not needed.

## Phase 6. An Agent's own computer in the cloud, shown live

The rented machine runs the engine with a desktop for the Agent; the app connects through the engine's remote mode; the screen shows in the tool panel; Pause and Turn it off. Designed in full, with its drawing, when the Owner says yes.

- **Owner module:** `cloud_pack.py` for what reaches the machine; the plugin's `shell/ToolPanel.tsx` for showing its screen; the rest named in that design.
- **Files:** `cloud_pack.py`, `shell/ToolPanel.tsx`, and those the full design names.
- **Check:** an Agent finishes a task on its cloud desktop, watched live; the machine holds no secret of the Owner's (phase 5's test, run on what arrived).
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review by a different model, and the final review by Opus 5.5, high, in another thread. **Waits on:** phase 5; a rented machine, a viewer under MIT or Apache-2.0, and the Owner's yes (Needs the Owner 5). **Real app:** yes.

## Phase 7. Sales, and makers' earnings

Version 2 of the contract: a sale, a refund, what each maker is owed, a payout. The stand-in records them and pays in tests only.

- **Owner module:** `joyfillia-online/contract/`, `joyfillia-online/standin/`.
- **Files:** `joyfillia-online/contract/v2.md`, `joyfillia-online/contract/tests/test_contract_v2.py`, `joyfillia-online/standin/books.py`.
- **Check:** `pytest joyfillia-online/contract/tests -q`: a sale refunded inside 30 days is never paid out; a payout is made only after the refund period; a change of payout details asks for a code.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** stage 7's phase 1 (the contract and the stand-in); it builds on the stand-in, not on the live store. **Real app:** not needed.

## Phase 8. Payouts switched on, and the phone app

Each is designed again in full when its time comes: payouts when the store has buyers and the Owner has the payment company that pays others; the phone app when phase 2 has been used and the Owner says what it lacks.

- **Owner module:** for payouts, `joyfillia-online/service/` (the payment company is called only by the service, never by the app); for the phone app, its own new folder, named in its design.
- **Files:** named in those designs.
- **Check:** payouts: a real sale, held through the refund period, paid by the payment company to a test maker; the phone app: a card approved from it, on a real phone.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review by a different model. **Waits on:** the Owner (Needs the Owner 6 and 7), and buyers. **Real app:** yes.

## The order: what starts first, what waits

```
Can start before the release (no Owner needed):
  3 ready for a second system (after stage 7's 7a; the Vault's seam is stage 5's)
  5 what is sent to a cloud computer (after stage 5's Vault)
  7 sales and earnings      (after stage 7's phase 1)

After the release:
  1 voice                   (the Owner's yes to the models' download)
  2 answer from the phone   (stage 5; stage 7's phase 4; the Owner's token for the real check)

Waits on the Owner:
  4 the Mac build           (a Mac, the developer account)
  6 the cloud computer      (a rented machine, a viewer, his yes)
  8 payouts, the phone app  (buyers, a payment company that pays others, store accounts)
```
