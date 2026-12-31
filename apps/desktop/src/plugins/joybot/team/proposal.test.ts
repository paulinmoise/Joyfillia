import { describe, expect, it } from 'vitest'

import { lastProposal, proposalIn } from './proposal'

const SPLIT = [
  'Three workers can do this side by side.',
  '',
  'WORKERS: Launch week',
  'WORKER: frank | The pricing page | it through',
  'WORKER: shema | The questions page | quickly',
  'WORKER: teta | The words for the page | hard'
].join('\n')

const reply = (id: string, text: string, over: Record<string, unknown> = {}) => ({ id, role: 'assistant', parts: [{ type: 'text', text }], ...over })
const asked = (id: string, text: string) => ({ id, role: 'user', parts: [{ type: 'text', text }] })

describe('proposalIn', () => {
  it('reads the job and each worker with its Agent, its job and how hard it thinks', () => {
    expect(proposalIn(SPLIT)).toEqual({
      job: 'Launch week',
      workers: [
        { agent: 'frank', job: 'The pricing page', effort: 'through' },
        { agent: 'shema', job: 'The questions page', effort: 'quickly' },
        { agent: 'teta', job: 'The words for the page', effort: 'hard' }
      ]
    })
  })

  it('reads the layout through the dressing a model puts on it', () => {
    const dressed = ['**WORKERS:** Launch week', '- **WORKER:** `Frank` | The pricing page', '> worker: shema|The questions page|Thinks quickly'].join('\n')

    expect(proposalIn(dressed)?.workers).toEqual([
      { agent: 'frank', job: 'The pricing page', effort: 'through' },
      { agent: 'shema', job: 'The questions page', effort: 'quickly' }
    ])
  })

  it('is not spoiled by the lines about what the Agent changed, before it or after it', () => {
    const changed = 'CHANGED: site/index.html | The order button is bigger and pink\nSAVE: A bigger pink order button'

    expect(proposalIn(`${changed}\n\n${SPLIT}`)).toEqual(proposalIn(SPLIT))
    expect(proposalIn(`${SPLIT}\n\n${changed}`)).toEqual(proposalIn(SPLIT))
  })

  it('finds nothing in a reply without the layout, or with no worker in it', () => {
    expect(proposalIn('Here is my plan: Frank does the prices.')).toBeNull()
    expect(proposalIn('WORKERS: Launch week')).toBeNull()
    expect(proposalIn('WORKER: frank | The pricing page')).toBeNull()
    expect(proposalIn('WORKERS: Launch week\nWORKER: | no agent')).toBeNull()
  })

  it('keeps at most six workers, and each Agent once', () => {
    const many = ['WORKERS: Big job', ...['a', 'b', 'c', 'd', 'e', 'f', 'g', 'a'].map(id => `WORKER: ${id} | Part ${id}`)].join('\n')

    expect(proposalIn(many)?.workers.map(worker => worker.agent)).toEqual(['a', 'b', 'c', 'd', 'e', 'f'])
  })
})

describe('lastProposal', () => {
  it('is the split in the last reply, with the reply it came in', () => {
    expect(lastProposal([asked('1', 'split this into three workers'), reply('2', SPLIT)])).toEqual({ id: '2', proposal: proposalIn(SPLIT) })
  })

  it('is nothing while the reply is still being written, or once the Owner has said something since', () => {
    expect(lastProposal([reply('2', SPLIT, { pending: true })])).toBeNull()
    expect(lastProposal([reply('2', SPLIT), asked('3', 'no, two workers')])).toBeNull()
    expect(lastProposal([reply('2', SPLIT), reply('4', 'Done.')])).toBeNull()
  })

  it('reads a reply written in several parts', () => {
    const parts = [{ type: 'text', text: 'WORKERS: Launch week\n' }, { type: 'tool-call', toolName: 'x' }, { type: 'text', text: 'WORKER: frank | Prices' }]

    expect(lastProposal([{ id: '9', role: 'assistant', parts }])?.proposal.workers).toEqual([{ agent: 'frank', job: 'Prices', effort: 'through' }])
  })
})

describe('the Workspace a team is proposed in (brief 040)', () => {
  it('is read from an IN line after the split, as written', () => {
    const fromHome = 'This is a job for a team.\nWORKERS: Research a bakery idea\nWORKER: frank | Find the numbers | hard\nIN: MenyaAI'

    expect(proposalIn(fromHome)).toEqual({
      job: 'Research a bakery idea',
      workers: [{ agent: 'frank', job: 'Find the numbers', effort: 'hard' }],
      workspace: 'MenyaAI'
    })
    expect(proposalIn('**IN:** Kigali Cakes\nWORKERS: Job\nWORKER: frank | Part')?.workspace).toBe('Kigali Cakes')
  })

  it('is absent when no IN line names one, so a split in a Session is as before', () => {
    expect(proposalIn(SPLIT)?.workspace).toBeUndefined()
    expect(proposalIn('WORKERS: Job\nWORKER: frank | Part\nIN:   ')?.workspace).toBeUndefined()
  })
})
