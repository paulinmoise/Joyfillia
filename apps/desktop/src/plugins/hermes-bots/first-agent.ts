// GWIZABOT: what the first Agent (the profile Hermes calls 'default') is called on Hermes's
// kept screens when nobody gave it a name: the conversation's tab, the @ list, group chats.
// It read "Hermes" upstream. "Gwiza" is the Chief of Staff's own name, the one GwizaBot's sidebar
// shows; until the Owner can rename an Agent (stage 4) it is written here. Its tag stays @gbot (`DEFAULT_HANDLE` in ./data).
// This file imports nothing, so every file of the plugin can read it.
export const FIRST_AGENT_NAME = 'Gwiza'

/** GWIZABOT: the name the Owner gave an Agent in GwizaBot (`ui_meta.gwizabot.name` in the
 *  Agent's own record). '' when none was given. It comes before every name Hermes keeps. */
export function ownerGivenName(bot: { ui_meta?: Record<string, unknown> } | null | undefined): string {
  const own = bot?.ui_meta?.gwizabot
  const name = own && typeof own === 'object' ? (own as { name?: unknown }).name : undefined

  return typeof name === 'string' ? name.trim() : ''
}
