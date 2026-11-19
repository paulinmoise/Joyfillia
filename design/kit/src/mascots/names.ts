/** The eight drawings on the character sheet. `stella` is also the logo. */
export const MASCOT_NAMES = ['stella', 'frank', 'shema', 'teta', 'ganza', 'mutoni', 'kagabo', 'helper'] as const

export type MascotName = (typeof MASCOT_NAMES)[number]
