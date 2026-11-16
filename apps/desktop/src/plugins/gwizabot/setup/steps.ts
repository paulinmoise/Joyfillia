// Where the first run is. Worked out from what the engine already holds, so a first run
// that was closed halfway opens again at the step that was reached.

export interface SetupState {
  /** The Company's name, '' when not given yet. */
  company: string
  /** The Owner's own name, '' when not given yet. */
  owner: string
  /** Whether the Chief of Staff has a model it can answer with. */
  modelReady: boolean
  /** Whether the Owner has been through the first run, or had a Company before it existed. */
  done: boolean
}

export type Step = 'done' | 'meet' | 'model' | 'you'

/** The steps the Owner is shown, in order. */
export const STEPS: Exclude<Step, 'done'>[] = ['you', 'model', 'meet']

export function nextStep(state: SetupState): Step {
  if (state.done) {
    return 'done'
  }

  if (!state.company.trim() || !state.owner.trim()) {
    return 'you'
  }

  return state.modelReady ? 'meet' : 'model'
}
