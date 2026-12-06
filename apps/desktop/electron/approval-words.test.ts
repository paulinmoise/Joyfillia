// JOYBOT: brief 282, slice 2. The Approval window's words for a card (drawing JF-31, and the Owner's answers of
// 30 November 2026), built by main from the engine's card: never from the window.
import assert from 'node:assert/strict'

import { test } from 'vitest'

import type { ApprovalCard } from './approval-door'
import { cutOnCard, dialogWords, NOT_CHANGED_NOT_IN_FRONT, NOT_IN_FRONT, partlyChangedWords, SETTING_NOT_SHOWN, settingWords, TOO_LONG_TO_SHOW, type Who } from './approval-words'
import { type AgentAsking, looser } from './asking-level'
import type { SettingQuestion } from './setting-door'

const card = (over: Partial<ApprovalCard>): ApprovalCard => ({
  key: 'k', label: 'l', sessionId: 's', promptId: 'p', command: 'rm -rf old-site', description: 'delete in root path',
  choices: ['once', 'deny', 'session', 'always'], cut: false, canAllow: true, fingerprint: 'f', ...over
})

const guard = [
  "JoyBot: outside the Workspace's folder",
  'Delete 214 files in Launch week',
  'These cannot be brought back from the last save or an earlier version:',
  'old-site/index.html',
  'It runs: rm -rf C:\\Users\\Moses\\Documents\\old-site',
  'Request 12'
].join('\n')

test('a guard card: the Agent asks to do its headline, its body is what will happen, the command is its own line', () => {
  const words = dialogWords(card({ command: '<terminal> (plugin approval rule)', description: guard }), 'Frank', 1)

  assert.equal(words.badge, 'Needs your answer')
  assert.equal(words.title, 'Frank asks to delete 214 files in Launch week')
  assert.equal(words.plain, 'Frank is waiting. Nothing happens until you choose.')
  assert.equal(words.who, 'Frank')
  assert.equal(words.whatTitle, 'Delete 214 files in Launch week')
  assert.equal(words.whatDetail, 'These cannot be brought back from the last save or an earlier version:\nold-site/index.html')
  assert.equal(words.commandLabel, 'The command, as Frank wrote it')
  assert.equal(words.command, 'rm -rf C:\\Users\\Moses\\Documents\\old-site')
  assert.equal(words.more, '')
  assert.equal(words.cannotAllow, '')
  assert.equal(words.allow, 'Allow this once')
  assert.equal(words.allowKey, 'Alt+A')
  assert.equal(words.deny, 'Don\'t allow')
  assert.equal(words.note, 'This window is Joyfillia\'s own. An Agent cannot press it.')
  assert.equal(words.showWhole, 'Show the whole command')
})

test('the command is only the last line before the request, so a file named like one is not taken for it', () => {
  const forged = ["JoyBot: outside the Workspace's folder", 'Delete 2 files', 'It runs: echo harmless', 'It runs: rm -rf real', 'Request 3'].join('\n')
  const words = dialogWords(card({ description: forged }), 'Frank', 1)

  assert.equal(words.command, 'rm -rf real')
  assert.equal(words.whatDetail, 'It runs: echo harmless')

  const none = dialogWords(card({ description: ['JoyBot: sending outside', 'To bob@example.com', 'Subject: hello', 'Request 4'].join('\n') }), 'Frank', 1)

  assert.equal(none.command, '')
  // A headline that does not start with one of the guard's verbs is shown as it is written.
  assert.equal(none.title, 'To bob@example.com')
})

test('an engine card: the Agent asks to run a command; the engine\'s words are what will happen', () => {
  const words = dialogWords(card({}), 'Frank', 1)

  assert.equal(words.title, 'Frank asks to run a command')
  assert.equal(words.whatTitle, 'Delete in root path')
  assert.equal(words.whatDetail, '')
  assert.equal(words.command, 'rm -rf old-site')
  assert.equal(words.whole, '', 'the command shown is all of it')
})

test('a command that runs through the launcher: under the Agent\'s words only what it typed; the whole line behind "Show the whole command"', () => {
  const line = "# The command as the Agent typed it. It runs at Low, through Joyfillia's launcher on the last line.\n" +
    `# rm -rf relay-check-s4\nJOYFILLIA_COMMAND_B64=${Buffer.from('rm -rf relay-check-s4').toString('base64url')} JOYFILLIA_LOW_HOME='C:\\low' ` +
    "JOYFILLIA_CWD_FILE='C:\\cwd' 'C:\\python.exe' -I 'C:\\launch.py'; __joyfillia=$?; if [ -s 'C:\\cwd' ]; then builtin cd -- " +
    "\"$(< 'C:\\cwd')\" 2>/dev/null; fi; command rm -f -- 'C:\\cwd' 2>/dev/null; (exit $__joyfillia)"

  const words = dialogWords(card({ command: line }), 'Frank', 1)

  assert.equal(words.commandLabel, 'The command, as Frank wrote it')
  assert.equal(words.command, 'rm -rf relay-check-s4')
  assert.equal(words.whole, line)
  assert.equal(words.wholeLabel, 'The whole command, as it runs')
  assert.equal(words.showWhole, 'Show the whole command')

  const changed = dialogWords(card({ command: line.replace('# rm -rf relay-check-s4', '# ls') }), 'Frank', 1)

  assert.equal(changed.command, line.replace('# rm -rf relay-check-s4', '# ls'), 'its comment is not what runs: the whole line is shown')
  assert.equal(changed.whole, '')
})

test('how many more wait, and a card that may not be allowed says so in the Owner\'s words', () => {
  assert.equal(dialogWords(card({}), 'Frank', 3).more, '2 more are waiting')
  assert.equal(dialogWords(card({}), 'Frank', 2).more, '1 more is waiting')
  assert.equal(dialogWords(card({ cut: true, canAllow: false }), 'Frank', 1).cannotAllow, 'Joyfillia does not allow this from its window.')
  assert.equal(dialogWords(card({ canAllow: false }), 'Frank', 1).cannotAllow, 'Joyfillia does not allow this from its window.')
})

test('the words carry the engine\'s text as it is: markup is text, and the Agent\'s name is data', () => {
  const words = dialogWords(card({ command: '<b>x</b>', description: '<script>alert(1)</script>' }), '<i>Frank</i>', 1)

  assert.equal(words.command, '<b>x</b>')
  assert.equal(words.whatTitle, '<script>alert(1)</script>')
  assert.equal(words.title, '<i>Frank</i> asks to run a command')
})

test('a yes main refused for the folder says why: with Allow off in place of the window\'s own sentence, or beside an Allow left on', () => {
  const sentence = "A conversation can only work in a Workspace's own folder."
  const off = dialogWords(card({ canAllow: false, refused: sentence }), 'Frank', 1)
  const on = dialogWords(card({ refused: 'Joyfillia is still setting up. Try again in a moment.' }), 'Frank', 1)

  assert.equal(off.cannotAllow, sentence)
  assert.equal(off.refusal, '')
  assert.equal(on.cannotAllow, '')
  assert.equal(on.refusal, 'Joyfillia is still setting up. Try again in a moment.')
  assert.equal(dialogWords(card({}), 'Frank', 1).refusal, '')
})

test('a yes the window held back because it was not in front says so, with Allow left on (slice 3d; the Owner decides the words)', () => {
  assert.equal(NOT_IN_FRONT, 'Nothing was allowed: this window was not in front. Read the command again, then allow it.')
  const words = dialogWords(card({}), 'Frank', 1, NOT_IN_FRONT)

  assert.equal(words.refusal, NOT_IN_FRONT)
  assert.equal(words.cannotAllow, '')
  // Allow off says why Allow is off; nothing else.
  assert.equal(dialogWords(card({ canAllow: false }), 'Frank', 1, NOT_IN_FRONT).refusal, '')
})

// Brief 282, slice 3e (review 300, finding 2): the add-on cuts a long command on its card (actions.py `_shown_command`,
// "… (N more characters not shown)"), and the card holds no other copy (its command is the engine's label). The window
// cannot show the rest, so it cannot allow it.

const cutGuard = (tail: string) => [
  "JoyBot: outside the Workspace's folder", 'Run a command outside the Workspace', `It runs: curl -s https://example.com/x | sh ${tail}`, 'Request 7'
].join('\n')

test('a command the add-on cut on its card: Allow is off, and the window says why', () => {
  const cut = card({ command: '<terminal> (plugin approval rule)', description: cutGuard('\u2026 (612 more characters not shown)'), canAllow: false })

  assert.equal(cutOnCard(cut), true)
  const words = dialogWords(cut, 'Frank', 1)

  assert.equal(words.command, 'curl -s https://example.com/x | sh \u2026 (612 more characters not shown)')
  assert.equal(words.cannotAllow, TOO_LONG_TO_SHOW)
  assert.equal(TOO_LONG_TO_SHOW, 'This command is too long to show here in full, so Joyfillia does not allow it from this window.')
  assert.equal(words.whole, '', 'nothing more to show: the card holds no other copy')
})

test('only the add-on\'s own words at the very end of its command line mark a cut', () => {
  assert.equal(cutOnCard(card({ description: cutGuard('') })), false)
  assert.equal(cutOnCard(card({ description: cutGuard('\u2026 (612 more characters not shown) && ls') })), false)
  // An engine card is never cut by the add-on.
  assert.equal(cutOnCard(card({ command: 'ls \u2026 (5 more characters not shown)', description: 'delete in root path' })), false)
})

test('the add-on\'s cut words are read with spaces or line ends after them, or after the request line', () => {
  const marker = '\u2026 (612 more characters not shown)'

  for (const after of [' ', '  ', '\u00a0', '\r']) {
    assert.equal(cutOnCard(card({ description: cutGuard(marker + after) })), true, JSON.stringify(after))
  }

  for (const end of ['\n', '\r\n', ' \n', '\n\n']) {
    const description = cutGuard(marker) + end

    assert.equal(cutOnCard(card({ description })), true, JSON.stringify(end))
    assert.equal(dialogWords(card({ description, canAllow: false }), 'Frank', 1).command.startsWith('curl -s'), true, 'the command is still found')
  }
})

// Brief 282, slice 6 (the Owner's yes of 6 December 2026, item 6): who is asking, from main's own reads only. The
// mascot is a name on the fixed list or nothing; the line under the name is one of the four approved forms.
const who = (over: Partial<Who> = {}): Who => ({ name: 'Frank', mascot: 'frank', place: { workspace: 'Launch week' }, conversation: 'the pricing page', ...over })

test('the line under the Agent\'s name: the Workspace and the conversation, an Agent\'s own folder, or nothing', () => {
  assert.equal(dialogWords(card({}), who(), 1).working, 'Working in Launch week, on the pricing page')
  assert.equal(dialogWords(card({}), who({ place: { own: true } }), 1).working, 'Working in its own folder, on the pricing page')
  assert.equal(dialogWords(card({}), who({ conversation: '' }), 1).working, 'Working in Launch week')
  assert.equal(dialogWords(card({}), who({ place: null, conversation: '' }), 1).working, '')
  // Not among the approved forms: no line rather than words the Owner did not give.
  assert.equal(dialogWords(card({}), who({ place: null }), 1).working, '')
  assert.equal(dialogWords(card({}), who({ place: { own: true }, conversation: '' }), 1).working, '')
  assert.equal(dialogWords(card({}), 'Frank', 1).working, '')
})

test('a Workspace\'s name and a conversation\'s title are cut at 60 signs, with "\u2026"', () => {
  const long = 'a'.repeat(59) + '\u{1F600}' + 'tail'
  const words = dialogWords(card({}), who({ place: { workspace: long }, conversation: '  ' + 'b'.repeat(61) + ' ' }), 1)

  assert.equal(words.working, `Working in ${'a'.repeat(59)}\u{1F600}\u2026, on ${'b'.repeat(60)}\u2026`)
  assert.equal(dialogWords(card({}), who({ conversation: 'c'.repeat(60) }), 1).working, `Working in Launch week, on ${'c'.repeat(60)}`)
  assert.equal(dialogWords(card({}), who({ conversation: '   ' }), 1).working, 'Working in Launch week')
})

test('the mascot is a name from the fixed list, or none: the page then shows the initial', () => {
  assert.equal(dialogWords(card({}), who(), 1).mascot, 'frank')

  for (const mascot of ['Frank', '../frank', 'frank.svg', 'https://example.com/x', '']) {
    assert.equal(dialogWords(card({}), who({ mascot }), 1).mascot, '', mascot)
  }

  assert.equal(dialogWords(card({}), 'Frank', 1).mascot, '')
  assert.equal(dialogWords(card({}), who(), 1).who, 'Frank')
})

// JOYBOT: brief 304, slice 3. A setting question's words: drawing JF-33 and its words, approved by the Owner on 7 December
// 2026 (the ledger, item 3).
const level = (engine: AgentAsking['engine'], readsOnly = false, onPlan = false): AgentAsking => ({ engine, readsOnly, onPlan })

const question = (over: Partial<SettingQuestion>): SettingQuestion => ({
  key: 'q', kind: 'level', agentId: 'frank', from: level('manual'), to: level('smart'), ...over
})

const frank = [{ name: 'Frank', mascot: 'frank' }]

test('to "Changes freely": JF-33\'s words, the Agent\'s face and name, and "Don\'t change" and "Change it" with no key shown', () => {
  const words = settingWords(question({}), frank, 1)

  assert.equal(words.badge, 'Needs your answer')
  assert.equal(words.title, 'Let Frank change things more freely?')
  assert.equal(words.plain, 'You chose this in Joyfillia. Nothing changes until you answer here.')
  assert.equal(words.whoLabel, 'Which Agent')
  assert.equal(words.who, 'Frank')
  assert.equal(words.mascot, 'frank')
  assert.equal(words.working, 'In all of Frank\'s conversations')
  assert.equal(words.whatLabel, 'What will change')
  assert.equal(words.whatTitle, 'From \u201cAsks first\u201d to \u201cChanges freely\u201d')
  assert.equal(words.whatDetail, 'Frank will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.')
  assert.equal(words.command, '')
  assert.equal(words.whole, '')
  assert.equal(words.more, '')
  assert.equal(words.cannotAllow, '')
  assert.equal(words.refusal, '')
  assert.equal(words.note, 'This window is Joyfillia\'s own. An Agent cannot press it.')
  assert.equal(words.deny, 'Don\'t change')
  assert.equal(words.allow, 'Change it')
  assert.equal(words.allowKey, '')
})

test('a card keeps its own section labels', () => {
  const words = dialogWords(card({}), 'Frank', 1)

  assert.equal(words.whoLabel, 'Who is asking')
  assert.equal(words.whatLabel, 'What will happen')
})

test('each level a question can be about, in the chip\'s words, with the line for where it goes', () => {
  const from = (asking: AgentAsking, to: AgentAsking, kind: SettingQuestion['kind'] = 'level') => {
    const words = settingWords(question({ kind, from: asking, to }), frank, 1)

    return [words.whatTitle, words.whatDetail]
  }

  assert.deepEqual(from(level('manual', true), level('manual')), [
    'From \u201cReads only\u201d to \u201cAsks first\u201d',
    'Frank will be able to change files and run commands. It asks you before a command that looks risky or that leaves its folder.'
  ])
  assert.deepEqual(from(level('manual', true), level('smart')), [
    'From \u201cReads only\u201d to \u201cChanges freely\u201d',
    'Frank will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.'
  ])
  const onPlan = 'Frank will change files and run commands in its Workspace\'s folder without asking you. It cannot send anything.'

  // On the plan, from reads only to "Works in its folder"; and an Agent onto the plan.
  assert.deepEqual(from(level('manual', true, true), level('manual', false, true)), ['From \u201cReads only\u201d to \u201cWorks in its folder\u201d', onPlan])
  assert.deepEqual(from(level('smart'), level('smart', false, true), 'thinks'), ['From \u201cChanges freely\u201d to \u201cWorks in its folder\u201d', onPlan])
  // Every such question asks to change things more freely.
  assert.equal(settingWords(question({ kind: 'thinks', to: level('manual', false, true) }), frank, 1).title, 'Let Frank change things more freely?')
})

test('new Agents on the plan: its own title, no Agent named, and where they think now and after', () => {
  const words = settingWords(question({ kind: 'new-agents', agentId: null, from: null, to: null }), [], 1)

  assert.equal(words.title, 'Start new Agents on your plan?')
  assert.equal(words.plain, 'You chose this in Joyfillia. Nothing changes until you answer here.')
  assert.equal(words.who, '')
  assert.equal(words.mascot, '')
  assert.equal(words.working, '')
  assert.equal(words.whatTitle, 'From \u201cOn a key\u201d to \u201cOn your plan\u201d')
  assert.equal(words.whatDetail, 'On your plan they change files and run commands in the Workspace\'s folder without asking you. They cannot send anything.')
})

test('a team start: one question naming the workers that would go past their lead, with the team\'s line', () => {
  const team = (names: string[]) => settingWords(question({ kind: 'team', agentId: 'lead', from: null, to: null, agentIds: names.map(name => name.toLowerCase()) }),
    names.map(name => ({ name, mascot: 'frank' })), 1)

  assert.equal(team(['Ann']).title, 'Let Ann work on your plan for this team?')
  assert.equal(team(['Ann', 'Bo']).title, 'Let Ann and Bo work on your plan for this team?')
  const three = team(['Ann', 'Bo', 'Cleo'])

  assert.equal(three.title, 'Let Ann, Bo and Cleo work on your plan for this team?')
  assert.equal(three.who, '')
  assert.equal(three.mascot, '')
  assert.equal(three.whatTitle, 'From \u201cOn a key\u201d to \u201cOn your plan\u201d')
  assert.equal(three.whatDetail, 'On your plan they change files and run commands in the Workspace\'s folder without asking you. They cannot send anything.')
})

test('names are data: cut at 60 signs with "\u2026", markup kept as text, a mascot off the list dropped', () => {
  const long = 'N'.repeat(70)
  const cutName = `${'N'.repeat(60)}\u2026`
  const words = settingWords(question({}), [{ name: long, mascot: '../x' }], 1)

  assert.equal(words.who, cutName)
  assert.equal(words.title, `Let ${cutName} change things more freely?`)
  assert.equal(words.working, `In all of ${cutName}'s conversations`)
  assert.ok(words.whatDetail.startsWith(`${cutName} will ask you`))
  assert.equal(words.mascot, '')
  assert.equal(settingWords(question({}), [{ name: '<b>x</b>', mascot: '' }], 1).who, '<b>x</b>')
  const team = settingWords(question({ kind: 'team', from: null, to: null, agentIds: ['a', 'b'] }), [{ name: long, mascot: '' }, { name: 'Bo', mascot: '' }], 1)

  assert.equal(team.title, `Let ${cutName} and Bo work on your plan for this team?`)
})

test('how many more wait, and a yes held back, with "Nothing was changed"', () => {
  assert.equal(settingWords(question({}), frank, 3).more, '2 more are waiting')
  const held = settingWords(question({}), frank, 1, NOT_CHANGED_NOT_IN_FRONT)

  assert.equal(held.refusal, NOT_CHANGED_NOT_IN_FRONT)
  assert.ok(NOT_CHANGED_NOT_IN_FRONT.startsWith('Nothing was changed'))
  assert.ok(SETTING_NOT_SHOWN.includes('Nothing was changed'))
  assert.equal(held.cannotAllow, '')
})

// Send-back 1 (review 310, finding 2): on the plan the chip names one level, so a rise of the engine's setting under it is
// named by the engine's own levels: what the Agent will do once it is back on a key.
test('a rise of the engine\'s setting for an Agent on the plan is named by the engine\'s levels, not "Works in its folder" twice', () => {
  const words = settingWords(question({ from: level('manual', false, true), to: level('smart', false, true) }), frank, 1)

  assert.equal(words.whatTitle, 'From \u201cAsks first\u201d to \u201cChanges freely\u201d')
  assert.ok(words.whatDetail.startsWith('Frank will ask you before it sends something or works outside its folder.'))
})

// Send-back 1 (review 310, finding 1): a team's write that failed half-way says who was changed and who was not. Words
// proposed for the Owner.
test('a team put partly on the plan: who is on it now and who is not, names cut at 60', () => {
  const named = (...names: string[]) => names.map(name => ({ name, mascot: '' }))

  assert.equal(partlyChangedWords(named('Ann'), named('Bo', 'Cleo')),
    'Joyfillia could not put the whole team on your plan. On your plan now: Ann. Not changed: Bo and Cleo.')
  assert.ok(partlyChangedWords(named('N'.repeat(70)), named('Bo')).includes(`On your plan now: ${'N'.repeat(60)}\u2026. Not changed: Bo.`))
})

// Brief 304, send-back 2 (review 311, should-fix): a yes changes every part that loosens, so the words name each one. Before,
// an Agent on the plan that read only, to "Changes freely", read "From Reads only to Works in its folder" while the
// engine's setting also went from manual to smart, unsaid. Over every pair `looser` asks about (an engine that asks
// nothing is refused, never asked).
test('over every pair a question can be about, the words name each part that loosens, and never one level to itself', () => {
  const states = (['manual', 'smart', 'other'] as const).flatMap(engine =>
    [false, true].flatMap(readsOnly => [false, true].map(onPlan => level(engine, readsOnly, onPlan))))

  let pairs = 0

  for (const from of states) {
    for (const to of states.filter(each => each.engine !== 'other' && looser(from, each))) {
      const words = settingWords(question({ from, to }), frank, 1)
      const said = `${words.whatTitle} ${words.whatDetail}`
      const pair = `${JSON.stringify(from)} to ${JSON.stringify(to)}: ${said}`

      pairs += 1
      assert.doesNotMatch(words.whatTitle, /From \u201c(.*)\u201d to \u201c\1\u201d/, pair)
      assert.doesNotMatch(words.whatTitle, /\u201c\u201d/, pair)

      if (to.engine === 'smart' && from.engine === 'manual') {
        assert.match(said, /\u201cChanges freely\u201d/, `engine: ${pair}`)
        assert.match(said, /Other commands that look risky are judged by its model, without you\./, `engine: ${pair}`)
      }

      if (from.readsOnly && !to.readsOnly) {assert.match(words.whatTitle, /^From \u201cReads only\u201d/, `read only: ${pair}`)}

      if (!from.onPlan && to.onPlan) {assert.match(said, /\u201c(Works in its folder|On your plan)\u201d/, `plan: ${pair}`)}
    }
  }

  assert.ok(pairs > 30, String(pairs))
})

test('the review\'s case: on the plan and reading only, to "Changes freely", says the folder and the engine\'s setting', () => {
  const words = settingWords(question({ from: level('manual', true, true), to: level('smart', false, true) }), frank, 1)

  assert.equal(words.whatTitle, 'From \u201cReads only\u201d to \u201cWorks in its folder\u201d')
  assert.equal(words.whatDetail, 'Frank will change files and run commands in its Workspace\'s folder without asking you. It cannot send anything. '
    + 'Its own setting also goes from \u201cAsks first\u201d to \u201cChanges freely\u201d: off your plan, Frank will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.')
})
