// What the Owner reads about Free's limits. The sentences for a limit that is met are the add-on's own
// (`licence.py`), shown as they come; these are the words around them.
export const licence = {
  /** Under Home's Workspaces, as drawn on JF-04. */
  freeLine: (used: number, limit: number) => `${used} of ${limit} Workspaces on Free`,
  /** In New Workspace, as drawn on JF-05. */
  willBe: (next: number, limit: number) => `This will be ${next} of ${limit} Workspaces on Free`,
  getPro: 'Get Pro',
  seePro: 'See Pro'
} as const
