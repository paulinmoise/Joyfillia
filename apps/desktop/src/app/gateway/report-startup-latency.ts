type GatewayRequest = (
  method: 'shared_metrics.startup_latency',
  params: { elapsed_ms: number; launch_id: string; surface: 'desktop_attach' }
) => Promise<unknown>

/** In the engine's app: main hands the launch latency to one renderer boot per launch, and it is sent to the engine
 *  for the engine maker's shared metrics. In Joyfillia it is not sent (below). */
export async function reportStartupLatency(
  _desktop: Pick<Window['hermesDesktop'], 'claimStartupLatency'> | undefined,
  _request: GatewayRequest
): Promise<void> {
  // JOYBOT: brief 275, slice 2, the Owner's yes of 30 November 2026. The start-up time was a number for the engine
  // maker's shared metrics, not for the person, and main's relay refuses `shared_metrics.startup_latency`: the window
  // no longer sends it. The engine's code claimed the time from main and sent it here.
}
