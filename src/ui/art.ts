import type { Role } from '../inspection/model'

const files: Partial<Record<string, string>> = { foreman: 'chief', locksmith: 'shield' }
/** Crew portrait from the supplied asset pack; the stored supervisor ID stays `foreman`, and the
 * Locksmith wears the pack's security portrait. */
export function portrait(role: Role | 'turbo' | 'inspector' | 'circuit' | 'shield' | 'replay') {
  return '/art/v2/crew/' + (files[role] ?? role) + '.png'
}
