import test from 'node:test'
import assert from 'node:assert/strict'
import {
  DUMMY_EMPLOYEES,
  generateCleanHrCsv,
  normalizeName,
  validateDob,
  validateEmployeeRecord,
} from './lib.js'

test('normalizes names cleanly', () => {
  assert.equal(normalizeName('  ira   mehta '), 'Ira Mehta')
})

test('catches invalid DOBs and underage employees', () => {
  assert.ok(validateDob('1994-02-30'))
  assert.ok(validateDob('2015-05-01', { requireAdult: true }))
  assert.equal(validateDob('1994-08-14', { requireAdult: true }), null)
})

test('validates dependents and blocks duplicate spouses', () => {
  const bad = {
    ...DUMMY_EMPLOYEES[0],
    dependents: [
      { id: '1', fullName: 'A One', relation: 'Spouse', dob: '1994-01-01', gender: 'Female' },
      { id: '2', fullName: 'B Two', relation: 'Spouse', dob: '1995-01-01', gender: 'Female' },
    ],
  }
  const res = validateEmployeeRecord(bad)
  assert.equal(res.valid, false)
  assert.ok(res.errors.dependents)
})

test('exports clean HR CSV without duplicates or medical fields', () => {
  const csv = generateCleanHrCsv(DUMMY_EMPLOYEES)
  const lines = csv.trim().split('\n')
  assert.equal(lines[0], 'record_id,employee_id,member_type,relation,full_name,date_of_birth,gender,department,verification_status')
  assert.equal(lines.length, 1 + 3 + 3) // header + 3 employees + 3 dependents
  assert.ok(csv.includes('Ira Mehta')) // normalized from lowercase 'ira mehta'
  assert.ok(!csv.toLowerCase().includes('diagnosis'))
  assert.ok(!csv.toLowerCase().includes('medical'))

  assert.throws(() => generateCleanHrCsv([DUMMY_EMPLOYEES[0], DUMMY_EMPLOYEES[0]]), /Duplicate employee_id/)
})
