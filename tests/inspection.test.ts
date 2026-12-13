import { test } from 'node:test'
import assert from 'node:assert/strict'
import { sample, snapshot, timeline, verdict } from '../src/inspection/model'

test('failed checks attach one finding each and mandatory failures block clearance', () => {
  const events = timeline(sample)
  const { results, findings, passed, completed } = snapshot(events, 500)
  assert.equal(completed, true)
  assert.equal(results.length, 9)
  assert.equal(passed, 6)
  assert.equal(findings.length, 3)
  assert.equal(verdict(sample, 500), 'Needs repair')
  assert.equal(verdict(sample, 12, true), 'Incomplete')
})
test('replaying duplicate sequences leaves the snapshot unchanged', () => {
  const events = timeline(sample)
  assert.deepEqual(snapshot([...events, ...events], 25), snapshot(events, 25))
  assert.deepEqual(
    events.map((e) => e.seq),
    events.map((_, i) => i + 1),
  )
})
test('a corrected scoped fixture produces a clean report for just the selected crew', () => {
  const job = { ...sample, roles: ['polish'] as typeof sample.roles, fixture: 'corrected' as const }
  const result = snapshot(timeline(job), 100)
  assert.equal(result.results.length, 3)
  assert.ok(result.results.every((e) => e.check.owner === 'polish' && e.passed))
  assert.equal(result.findings.length, 0)
  assert.equal(verdict(job, 100), 'Roadworthy')
})
