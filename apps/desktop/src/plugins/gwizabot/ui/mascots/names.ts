/** The eight drawings on the character sheet. `gwiza` is also the logo. */
export const MASCOT_NAMES = ['gwiza', 'keza', 'shema', 'teta', 'ganza', 'mutoni', 'kagabo', 'helper'] as const

export type MascotName = (typeof MASCOT_NAMES)[number]
