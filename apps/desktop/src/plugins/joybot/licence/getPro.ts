// Where a screen asks for Get Pro (drawing JF-27). The dialog and the Pro code are phase 3c's: until
// it lands this does nothing, so the buttons that call it are drawn and have no action yet.
// 3c replaces the body, and no screen that calls it changes.

/** Opens Get Pro. `why` is the limit that was met, for the dialog's title; nothing is passed when
 *  the Owner opened it by hand. */
export function openGetPro(_why?: string): void {
  // Phase 3c.
}
