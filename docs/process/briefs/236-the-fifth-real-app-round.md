# 236: the fifth real-app round: a new data folder, from the first run

- **Tier:** 3. The real app and a running engine; no Company with real keys (the data folder is new and empty)
- **Way of working:** turn-based. Done by the orchestrator: it needs this computer, and deciding what each fault means
- **Base:** `main` after wave 24 (`VERSION` 150)

## Goal

The Owner's direction of 27 November 2026, item 3: real-app round 5 before any new build brief, on a new data folder, starting from the first run. Item 8: every screen of Settings walked, and each line that names the engine, its maker or its cloud listed. Items 9 and 10: what the first run and the failure screens say today.

## Done when

- A second app runs beside the one already open, on a new data folder, with its own ports; the first app and its engine are not touched.
- The first run is walked to where it asks for a key, with a picture of each step.
- Every entry of Settings is opened, its text and a picture kept, and the lines that name the engine, its maker or its cloud are listed here.
- Each fault met is in [known issues](../known-issues.md) with what was seen and its cause where found.
- What is not done is said plainly.

## Out of scope

Fixing anything. A working session with a model (it needs a key from the Owner). The pictures stay outside the repository.

## Report

27 November 2026, by the orchestrator. The second app ran from the verification checkout (wave 24's code) on a new data folder on a short path, with its own ports. The first app (open since 25 November) and its engine were not touched. Pictures: 10 of the first run and the failures, 77 of Settings, kept outside the repository.

**Does it solve today's problem?** Partly: the first run and all of Settings are seen; a working session is not, for want of a key. **Does it make the next change easier or harder?** Easier: four faults that no test showed are now written down with their causes, and the way to start a second app beside the first is known (below).

### What was seen, in the order a person would meet it

1. **"Joyfillia couldn't start" on a new data folder (three times, three causes).** The screen says: "Joyfillia's background service didn't come up", with the buttons Retry, Repair install, **Gateway settings** and **Open logs**. Under Details and as a banner it showed, word for word: `hermes gateway ensure produced no result (exit 1): ModuleNotFoundError: No module named 'ruamel'. Update Joyfillia or check the profile, then retry.`; then `Gateway draining (ensure_failed). Use hermes gateway status for recovery.`; and `Error invoking remote method 'hermes:connection'`. So the failure screen names the engine, shows a Python error, and tells the person to type a command. **Repair install was pressed and changed nothing.** The causes were in my set-up from source, not in an installed app (known issues, "Starting from source on a new data folder").
2. **An app started at High is dead, and says nothing useful.** With the app running, Home showed "Missions cannot be read right now." and the first message to the Chief of Staff answered "That didn't send. Try again." The log had 566 refusals in three minutes: every call of the app answered 403, "Joyfillia's own settings can be changed only from the app." Cause, found and shown: this computer has Windows's account control switched off, so every program starts at High. The engine's Python lies in the data folder, which Joyfillia labels Medium, so Windows starts the engine at Medium. The add-on's check of who is calling (`plugin_api.py:184`, `low.py` `caller_level`) cannot read the token of a program above it (access denied), counts it as "below Medium" and refuses. Started at Medium, the same app on the same folder worked at once. The app open since 25 November works only because its own program file happens to carry a Medium label. **An installed Joyfillia on this computer, or anywhere a person starts it "as administrator", would be dead in the same way.** Not fixed: it is the Low wall's own check (tier 3).
3. **The first run, step 1 of 3** ("Welcome to Joyfillia": your name, your Company's name, an optional address): plain, no fault seen. It appeared only once the app could reach its engine; before that Home showed as if all were well.
4. **Step 2 of 3, "Connect a model".** It offers one thing: an OpenRouter key. It says "Your key stays on this computer, in the engine's own key file." There is no "use my plan" beside the key. **"Use another provider" opens the engine's whole Settings** at Providers, API keys: 24 entries down the left, a list of some thirty providers.
5. **Settings, every entry: 77 screens walked, 15 distinct lines that name the engine, its maker or its cloud:**
   - Providers, Accounts (and two more screens): "Nous Portal"; "One subscription, 300+ frontier models — the recommended way to run Hermes"
   - Billing, Overview: "Connect your Nous account"; "Sign in with your Nous account to see your balance, plan and usage here."
   - Gateways, Primary gateway: "Hermes Cloud"; "Sign in once to Hermes Cloud and pick from the agents on your account — no URL to paste."
   - Web access: "Open Hermes on this computer from your phone or another computer, signed in with your Nous account. Whoever signs in can run commands on this computer."; "Sign in to your Nous account under Providers first."
   - Safety, Privacy & network: **"Share usage stats with Nous"** (a second thing that sends outward, beside "send diagnostics"; what it sends and whether it is on was not read yet)
   - Appearance, Theme: the themes "Nous" and "Nous Alt"; "GitHub chrome, Nous blue accent"
   - Tools & Keys, Settings: "HERMES EPHEMERAL SYSTEM PROMPT"; "HERMES PREFILL MESSAGES FILE"; "HERMES SIMPLEX TEXT BATCH DELAY"
   Found by reading each screen's text after opening it, not by searching the code. Not covered: what a button opens after it is pressed (dialogs, sign-in windows), and the engine's words that are not names ("gateway", "profile", "session").
6. **Small:** at 04:45 Home greeted with "Good evening."; at 05:14 with "Good morning."

### How a second app is started beside the first

Its own data folder on a **short path**; `HERMES_HOME` and `HERMES_RUNTIME_DIR` set before the tools are activated (about four minutes the first time); `python joybot-engine/install.py`; `HERMES_DESKTOP_PYTHON` pointing at the Python of the environment under `<data folder>\installs\…\venv\Scripts`, not at the one the tools put on the path; `HERMES_DESKTOP_DEV_SERVER` and `HERMES_DESKTOP_CDP_PORT` on ports of its own; `HERMES_DESKTOP_USER_DATA_DIR`; `HERMES_DESKTOP_IGNORE_EXISTING=1`; and the whole of it started **at Medium** (here: through the environment's own Python, which Windows starts at Medium).

### Not done

- Step 3 of the first run and a working session with an Agent: they need a model key. So the count of cards in an ordinary session (item 15) is not measured.
- What "Share usage stats" and "send diagnostics" do when pressed on this folder.
- The app as a person installs it (a packaged build): everything here is the app from source.

## Verification

27 November 2026. The orchestrator did this job itself, so there is no worker's claim to check; what is above is what was read off the running app and its logs in this session. The levels were read with Windows's own token calls: the second app's main process at High could not be read from the engine at Medium (error 5); started at Medium, the 403s stopped and the first run appeared. The fifteen lines come from the saved text of the 77 screens.
