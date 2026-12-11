import type { Role } from '../inspection/model'

/** Crew portrait from the supplied asset pack; the stored supervisor ID stays `foreman`. */
export function portrait(role: Role | 'turbo' | 'inspector' | 'circuit' | 'shield' | 'replay') {
  return '/art/v2/crew/' + (role === 'foreman' ? 'chief' : role) + '.png'
}
