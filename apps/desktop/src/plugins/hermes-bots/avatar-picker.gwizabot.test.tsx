// GWIZABOT: an Agent's face is its mascot; Hermes's dialogs offer nothing to pick.
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { AvatarPicker } from './avatar-picker'

afterEach(cleanup)

describe('AvatarPicker in GwizaBot', () => {
  it('offers no shape, colour or picture to pick', () => {
    const { container } = render(
      <AvatarPicker color="#8b5cf6" image={null} onColor={vi.fn()} onImage={vi.fn()} onShape={vi.fn()} shape="cloud" />
    )

    expect(container.innerHTML).toBe('')
  })
})
