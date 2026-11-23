// JOYBOT: the engine's name never reaches the screen: every message of a Session passes
// `toRuntimeMessage` (lib/chat-runtime.ts), which puts the app's own lines in Joyfillia's words.
import { describe, expect, it } from 'vitest'

import type { ChatMessage } from '@/lib/chat-messages'
import { toRuntimeMessage } from '@/lib/chat-runtime'

const text = (message: ReturnType<typeof toRuntimeMessage>) =>
  message.content.map(part => ('text' in part ? part.text : '')).join('')

describe('a Session\'s lines on their way to the screen', () => {
  it('words the self-improvement event without the engine\'s name', () => {
    const message: ChatMessage = {
      id: 's1',
      role: 'system',
      parts: [{ type: 'text', text: "review:Self-improvement review: Skill 'hermes-agent' written (references/windows-quirks.md)" }]
    }

    expect(text(toRuntimeMessage(message))).toBe(
      "review:Noted something it learned: Skill 'Joyfillia' written (references/windows-quirks.md)"
    )
  })

  it('words a skill tool call, and keeps its path as it is', () => {
    const message: ChatMessage = {
      id: 'a1',
      role: 'assistant',
      parts: [
        {
          type: 'tool-call',
          toolCallId: 'c1',
          toolName: 'skill_manage',
          args: { action: 'create', name: 'hermes-agent', path: 'skills/hermes-agent/SKILL.md' }
        }
      ]
    }

    const [call] = toRuntimeMessage(message).content as unknown as { args: { name: string; path: string } }[]

    expect(call.args).toEqual({ action: 'create', name: 'Joyfillia', path: 'skills/hermes-agent/SKILL.md' })
  })

  it('leaves the Owner\'s message and an Agent\'s reply as they are', () => {
    const user: ChatMessage = { id: 'u1', role: 'user', parts: [{ type: 'text', text: 'Open the hermes-agent folder' }] }
    const reply: ChatMessage = { id: 'a2', role: 'assistant', parts: [{ type: 'text', text: 'Hermes Agent is open.' }] }

    expect(text(toRuntimeMessage(user))).toBe('Open the hermes-agent folder')
    expect(text(toRuntimeMessage(reply))).toBe('Hermes Agent is open.')
  })
})
