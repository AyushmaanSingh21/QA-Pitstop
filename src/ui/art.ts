import type { Role } from '../inspection/model'

const files: Partial<Record<string, string>> = { foreman: 'chief' }
/** Crew portrait from the supplied asset pack; the stored supervisor ID stays `foreman`. */
export function portrait(role: Role | 'turbo' | 'inspector' | 'circuit' | 'shield' | 'replay') {
  return '/art/v2/crew/' + (files[role] ?? role) + '.png'
}
