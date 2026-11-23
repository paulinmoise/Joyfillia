import { describe, expect, it } from 'vitest'

import { inJoyfilliasWords, inJoyfilliasWordsText } from './words'

const system = (text: string) => ({ id: 's', role: 'system', parts: [{ type: 'text', text }] })
const shown = (message: { parts: readonly { text?: string }[] }) => message.parts.map(part => part.text ?? '').join('')

const ENGINE = /hermes|nous/i

describe('the words of a line the app words itself', () => {
  it('puts the self-improvement event in Joyfillia\'s words, without the engine\'s name', () => {
    const line = inJoyfilliasWords(
      system("review:Self-improvement review: Skill 'hermes-agent' written (references/windows-quirks.md)")
    )

    expect(shown(line)).toBe("review:Noted something it learned: Skill 'Joyfillia' written (references/windows-quirks.md)")
  })

  it('does the same for the event as the engine first prints it', () => {
    const text = shown(inJoyfilliasWords(system("💾 Self-improvement review · Skill 'hermes-agent' written")))

    expect(text).toBe("💾 Noted something it learned · Skill 'Joyfillia' written")
  })

  it.each([
    ['hermes-agent', "Skill 'hermes-agent' written"],
    ['HERMES-AGENT', "Skill 'HERMES-AGENT' written"],
    ['hermes_agent', 'Updated hermes_agent today'],
    ['HermesAgent', 'The HermesAgent skill changed'],
    ['Hermes Agent', 'Hermes Agent saved a note'],
    ['hermes agent', 'saved by hermes agent.'],
    ['Hermes', 'Hermes saved a note'],
    ['hermes', 'a note from hermes, saved'],
    ['HERMES', 'HERMES: saved'],
    ["Hermes's", "Hermes's own note"],
    ['NousResearch', 'Saved by NousResearch'],
    ['Nous Research', 'Saved by Nous Research']
  ])('leaves no %s in a system line', (_form, text) => {
    const out = shown(inJoyfilliasWords(system(text)))

    expect(out).not.toMatch(ENGINE)
    expect(out).toContain('Joyfillia')
  })

  it('gives the engine\'s name in a skill name and a tool call\'s title', () => {
    const call = {
      id: 'a',
      role: 'assistant',
      parts: [
        { type: 'text', text: 'I wrote it.' },
        {
          type: 'tool-call',
          toolCallId: 'c1',
          toolName: 'skill_manage',
          args: { action: 'create', name: 'hermes-agent', path: 'skills/hermes-agent/SKILL.md' }
        }
      ]
    }

    const [, tool] = inJoyfilliasWords(call).parts as unknown as { args: { name: string; path: string } }[]

    expect(tool.args.name).toBe('Joyfillia')
    // A path is shown as it is on disk: the app opens it.
    expect(tool.args.path).toBe('skills/hermes-agent/SKILL.md')
  })

  it('does not change a path, a link or a longer word the Owner may have chosen', () => {
    for (const text of [
      'Changed C:\\Users\\me\\hermes-agent\\notes.md',
      'Opened ~/.hermes/config.yaml',
      'See https://example.com/hermes/page',
      'Workspace Hermesian is ready',
      'Workspace hermes-ci is ready',
      'Workspace my-hermes is ready',
      'Workspace hermes_ci is ready',
      'The agent SuperHermes works',
      'The file hermes.json changed',
      'Hermes2 finished'
    ]) {
      expect(shown(inJoyfilliasWords(system(text)))).toBe(text)
    }
  })

  it('never changes what the Owner wrote or what an Agent said', () => {
    const user = { id: 'u', role: 'user', parts: [{ type: 'text', text: 'Please read hermes-agent and Hermes notes' }] }

    const reply = {
      id: 'a',
      role: 'assistant',
      parts: [{ type: 'text', text: 'The hermes-agent folder and Hermes Agent are open.' }]
    }

    expect(inJoyfilliasWords(user)).toBe(user)
    expect(inJoyfilliasWords(reply)).toBe(reply)
  })

  it('does not change a tool call that has nothing of the name to show', () => {
    const call = {
      id: 'a',
      role: 'assistant',
      parts: [{ type: 'tool-call', toolCallId: 'c', toolName: 'skill_manage', args: { name: 'my-skill' } }]
    }

    expect(inJoyfilliasWords(call)).toBe(call)
  })

  it('words a text alone', () => {
    expect(inJoyfilliasWordsText("Skill 'hermes-agent' written")).toBe("Skill 'Joyfillia' written")
  })
})
