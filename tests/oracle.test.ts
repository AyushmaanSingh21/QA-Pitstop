import { test } from 'node:test'
import assert from 'node:assert/strict'
import { oracleSummary, type Oracle } from '../src/inspection/local'

const cart: Oracle = {
  version: 1, id: 'cart', title: 'Cart quantity', requirement: 'Subtotal equals price times quantity',
  source: 'approved_business_rule',
  steps: [{ action: 'capture' }, { action: 'click' }, { action: 'capture' }],
  assertions: [{}],
}

test('oracle summaries disclose provenance and whether replay depends on declared state', () => {
  assert.equal(oracleSummary(cart, 'stateless_fixture'),
    'Cart quantity (approved business rule, v1): Subtotal equals price times quantity. 3 steps, 1 assertions; changes page state, replay state stateless_fixture.')
  assert.match(oracleSummary({ ...cart, steps: [{ action: 'capture' }] }, undefined), /read-only\.$/)
})
