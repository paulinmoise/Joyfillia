// A team's own Budget (brief 027): the dialog's choices, and the step up the Owner is offered when it is used up.

/** The choices of a Mission's Budget in the dialog, in dollars (JF-12). */
export const MISSION_BUDGETS = [0.1, 0.25, 0.5, 1, 2, 5, 10, 20] as const
/** A team's Budget when the Owner does not change it, as the add-on's `DEFAULT_MISSION`. */
export const DEFAULT_MISSION_BUDGET = 2
/** The highest Budget the add-on takes. */
const HIGHEST_BUDGET = 10000

/** The Budget one step up from `limit`: the next choice of the dialog, or twice it past the last. */
export function nextBudget(limit: number): number {
  return MISSION_BUDGETS.find(choice => choice > limit) ?? Math.min(HIGHEST_BUDGET, limit * 2)
}
