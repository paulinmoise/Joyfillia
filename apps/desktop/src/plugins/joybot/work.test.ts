import { describe, expect, it } from 'vitest'

import { agentCommands, changedFiles, fileName, handedTo, pathsChanged, plainCommand } from './work'

const call = (toolName: string, args: unknown, result?: unknown, more: Record<string, unknown> = {}) => ({
  type: 'tool-call',
  toolCallId: `${toolName}-${JSON.stringify(args).length}`,
  toolName,
  args,
  result,
  ...more
})

const reply = (...parts: unknown[]) => ({ role: 'assistant', parts })

describe('agentCommands', () => {
  it('lists the commands an Agent ran, oldest first, with what each printed', () => {
    const messages = [
      { role: 'user', parts: [{ type: 'text', text: 'build it' }] },
      reply(call('terminal', { command: ' npm install ' }, { output: 'added 3 packages\n', exit_code: 0, error: null }), { type: 'text', text: 'done' }),
      reply(call('write_file', { path: 'a.txt' }, {}), call('terminal', { command: 'npm test' }, { output: '1 failed', exit_code: 1 }))
    ]

    expect(agentCommands(messages).map(found => [found.command, found.output, found.running, found.failed])).toEqual([
      ['npm install', 'added 3 packages', false, false],
      ['npm test', '1 failed', false, true]
    ])
  })

  it('shows a command that has not come back yet as running', () => {
    const [running] = agentCommands([reply(call('terminal', { command: 'npm run dev' }))])

    expect([running.running, running.failed, running.output]).toEqual([true, false, ''])
  })

  it('shows a command that was not let through as failed, with why', () => {
    const [refused] = agentCommands([reply(call('terminal', { command: 'rm -rf /' }, { error: 'BLOCKED: Action denied by user.' }))])

    expect([refused.failed, refused.output]).toEqual([true, 'Not allowed, so it was not run.'])
  })

  // The shapes the engine gives a call it did not run (tools/approval.py, tools/terminal_tool.py).
  it.each([
    ['an Approval answered “Don’t allow” before the call', { error: 'BLOCKED: Action denied by user. The user has NOT consented to this action.' }],
    [
      'a command the person denied at the terminal',
      { output: '', exit_code: -1, error: 'BLOCKED: Command denied by user. Do NOT retry this command.', status: 'blocked', user_summary: 'denied' }
    ],
    [
      'time running out at the terminal',
      { output: '', exit_code: -1, error: 'BLOCKED: Command timed out without user response. Silence is not consent.', status: 'blocked' }
    ],
    ['time running out before the call', { error: 'BLOCKED: Action timed out without user response. Silence is not consent.' }],
    ['a command on the list that never runs', { output: '', exit_code: -1, error: 'BLOCKED (hardline): recursive delete of /.', status: 'blocked' }],
    ['the engine’s own judge refusing', { output: '', exit_code: -1, error: 'BLOCKED by smart approval: recursive delete.', status: 'blocked' }],
    // The engine writes a note after the answer (a repeated failure, a folder's own instructions): the whole is then text.
    [
      'a refusal with a note after it',
      '{"output": "", "exit_code": -1, "error": "BLOCKED: Command denied by user.", "status": "blocked"}\n\n[Tool loop warning: repeated_exact_failure_warning; count=2; …]'
    ]
  ])('says in our words that it was not run: %s', (_, result) => {
    const [refused] = agentCommands([reply(call('terminal', { command: 'rm -rf build' }, result))])

    expect([refused.refused, refused.failed, refused.output]).toEqual([true, true, 'Not allowed, so it was not run.'])
  })

  it.each([0, 1])('shows a command that itself prints “BLOCKED” as it printed it, ending with %i', exitCode => {
    const printed = 'BLOCKED: 3 requests from 10.0.0.7'
    const [ran] = agentCommands([reply(call('terminal', { command: 'tail firewall.log' }, { output: printed, exit_code: exitCode, error: null }))])

    expect([ran.refused, ran.failed, ran.output]).toEqual([false, exitCode !== 0, printed])
  })

  it.each([
    ['the add-on’s own refusal', { error: 'JoyBot: the Owner has set you to read only.' }, 'JoyBot: the Owner has set you to read only.'],
    ['an error of the terminal itself', { output: '', exit_code: -1, error: 'Failed to execute command: no such folder', status: 'error' }, 'Failed to execute command: no such folder'],
    // A run that handed back a result is never called refused, whatever its error says.
    ['an error after a run', { output: '', exit_code: 2, error: 'BLOCKED: the port is taken' }, 'BLOCKED: the port is taken']
  ])('keeps the words of %s', (_, result, words) => {
    const [found] = agentCommands([reply(call('terminal', { command: 'npm start' }, result))])

    expect([found.refused, found.failed, found.output]).toEqual([false, true, words])
  })

  it('keeps only the last ones, and reads nothing from what is not a conversation', () => {
    const many = [reply(...Array.from({ length: 5 }, (_, index) => call('terminal', { command: `echo ${index}` }, { output: '' })))]

    expect(agentCommands(many, 2).map(found => found.command)).toEqual(['echo 3', 'echo 4'])
    expect(agentCommands([null, 'x', { parts: 'no' }, reply(call('terminal', { command: '  ' }, {}))])).toEqual([])
  })
})

describe('changedFiles', () => {
  it('lists each file an Agent changed once, and leaves out a change that was refused', () => {
    const messages = [
      reply(
        call('write_file', { path: 'a.txt' }, { resolved_path: 'D:\\cakes\\a.txt', files_modified: ['D:\\cakes\\a.txt'] }),
        call('patch', { path: 'b.txt' }, { files_modified: ['D:\\cakes\\b.txt', 'D:\\cakes\\a.txt'] }),
        call('write_file', { path: 'c.txt' }, { resolved_path: 'D:\\cakes\\c.txt' }),
        call('write_file', { path: 'no.txt' }, { error: 'JoyBot: the Owner has set you to read only.' }),
        call('write_file', { path: 'bad.txt' }, { resolved_path: 'D:\\cakes\\bad.txt' }, { isError: true }),
        call('terminal', { command: 'echo x > d.txt' }, { output: '' })
      )
    ]

    expect(changedFiles(messages)).toEqual(['D:\\cakes\\a.txt', 'D:\\cakes\\b.txt', 'D:\\cakes\\c.txt'])
  })

  it('reads past a note the engine writes after an answer', () => {
    const noted = (answer: unknown) => `${JSON.stringify(answer)}\n\n[A note.]`

    const messages = [
      reply(
        call('write_file', { path: 'a.txt' }, noted({ files_modified: ['D:\\cakes\\a.txt'] })),
        call('write_file', { path: 'no.txt' }, noted({ error: 'BLOCKED: Action denied by user.', resolved_path: 'D:\\cakes\\no.txt' }))
      )
    ]

    expect(changedFiles(messages)).toEqual(['D:\\cakes\\a.txt'])
  })
})

describe('fileName', () => {
  it("is the last part of a path, whichever way its slashes lean", () => {
    expect(['D:\\cakes\\site\\index.html', 'site/index.html', 'notes.md'].map(fileName)).toEqual(['index.html', 'index.html', 'notes.md'])
  })
})

describe('handedTo', () => {
  it('names the program a command hands work to', () => {
    expect(handedTo('claude -p "Fix it" --restricted --strict-mcp-config --allowedTools "Read,Edit"')).toBe('Claude Code')
    expect(handedTo('cd reports && claude --restricted --print "Fix it"')).toBe('Claude Code')
    expect(handedTo('"C:\\Users\\me\\npm\\claude.cmd" -p "Fix it"')).toBe('Claude Code')
    expect(handedTo('codex exec "Fix it"')).toBe('Codex')
  })

  it('names nothing for a command that hands no work over', () => {
    expect(handedTo('claude --version')).toBeNull()
    expect(handedTo('npm install -g claude-tools')).toBeNull()
    expect(handedTo('codex login status')).toBeNull()
    expect(handedTo('git commit -p')).toBeNull()
    expect(handedTo('cat claudette.md -p')).toBeNull()
  })
})

describe("the plan's program's own steps", () => {
  const wrapped = '"C:\\Program Files\\PowerShell\\7\\pwsh.exe" -Command ' + "'Get-ChildItem -Force -Name'"

  const reply = {
    parts: [
      { type: 'tool-call', toolCallId: 'c1', toolName: 'exec_command', args: { command: wrapped, cwd: 'C:/ws' }, result: { exit_code: 0, output: 'notes.md' } },
      {
        type: 'tool-call',
        toolCallId: 'c2',
        toolName: 'apply_patch',
        args: { changes: [{ kind: 'add', path: 'C:/ws/index.html' }] },
        result: 'apply_patch status=completed, 1 change(s)'
      },
      {
        type: 'tool-call',
        toolCallId: 'c3',
        toolName: 'apply_patch',
        args: { changes: [{ kind: 'add', path: 'C:/ws/refused.html' }] },
        result: 'apply_patch status=declined, 1 change(s)'
      },
      { type: 'tool-call', toolCallId: 'c4', toolName: 'exec_command', args: { command: 'curl.exe https://example.com' }, result: { exit_code: 7, output: '' } }
    ]
  }

  it('are commands like the terminal\'s, shown without the shell wrapped around them', () => {
    expect(agentCommands([reply]).map(command => [command.command, command.output, command.failed])).toEqual([
      ['Get-ChildItem -Force -Name', 'notes.md', false],
      ['curl.exe https://example.com', '', true]
    ])
  })

  it('change the files they say they changed, and none when the change was refused', () => {
    expect(changedFiles([reply])).toEqual(['C:/ws/index.html'])
    expect(pathsChanged('apply_patch', { changes: [{ path: 'a.md' }] }, undefined)).toEqual([])
  })

  it('leave a command alone that is not wrapped in a shell', () => {
    expect(plainCommand('git status')).toBe('git status')
    expect(plainCommand('pwsh -Command "Get-Date"')).toBe('Get-Date')
  })
})
