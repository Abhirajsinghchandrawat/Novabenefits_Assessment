// Pure validation, dummy data, team aggregation & clean HR CSV export logic for Nova Verify.
// Strictly excludes medical histories, diagnoses, or public exposure of personal details.

export const ALLOWED_RELATIONS = ['Spouse', 'Child', 'Parent']
export const ALLOWED_GENDERS = ['Female', 'Male', 'Non-binary', 'Prefer not to say']

export const INITIAL_TEAM_STATS = [
  { department: 'Engineering', total: 46, verified: 36 }, // 78% verified!
  { department: 'Product & Design', total: 18, verified: 15 },
  { department: 'Customer Operations', total: 34, verified: 25 },
  { department: 'Finance & People', total: 14, verified: 12 },
]

export const DUMMY_EMPLOYEES = [
  {
    employeeId: 'EMP-1042',
    fullName: 'Aarav Mehta',
    email: 'aarav.mehta@example-corp.test',
    department: 'Engineering',
    dob: '1994-08-14',
    gender: 'Male',
    status: 'Pending',
    dependents: [
      { id: 'DEP-1', fullName: 'ira mehta', relation: 'Spouse', dob: '1995-11-02', gender: 'Female' },
    ],
  },
  {
    employeeId: 'EMP-1087',
    fullName: 'Priya Nair',
    email: 'priya.nair@example-corp.test',
    department: 'Engineering',
    dob: '1992-03-21',
    gender: 'Female',
    status: 'Verified',
    dependents: [
      { id: 'DEP-2', fullName: 'Rohan Nair', relation: 'Spouse', dob: '1991-06-10', gender: 'Male' },
      { id: 'DEP-3', fullName: ' Diya Nair', relation: 'Child', dob: '2021-09-15', gender: 'Female' },
    ],
  },
  {
    employeeId: 'EMP-1103',
    fullName: 'Kabir Sharma',
    email: 'kabir.sharma@example-corp.test',
    department: 'Product & Design',
    dob: '1996-12-05',
    gender: 'Male',
    status: 'Verified',
    dependents: [],
  },
]

export function normalizeName(name) {
  return String(name || '')
    .trim()
    .replace(/\s+/g, ' ')
    .split(' ')
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(' ')
}

export function validateDob(dob, { minYear = 1935, maxDate = '2027-03-31', requireAdult = false } = {}) {
  if (!dob || !/^\d{4}-\d{2}-\d{2}$/.test(dob)) return 'Enter a valid date (YYYY-MM-DD).'
  const [y, m, d] = dob.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d))
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() + 1 !== m || dt.getUTCDate() !== d) {
    return 'Calendar date does not exist.'
  }
  if (y < minYear) return `Year must be ${minYear} or later.`
  if (dob > maxDate) return 'Date of birth cannot be after policy start.'
  if (requireAdult && dob > '2009-04-01') return 'Employee must be at least 18 years old by 1 Apr 2027.'
  return null
}

export function validateEmployeeRecord(emp) {
  const errors = {}
  if (!emp.employeeId || !/^EMP-\d{3,6}$/.test(emp.employeeId.trim())) {
    errors.employeeId = 'Valid Employee ID required (e.g. EMP-1042).'
  }
  const cleanName = String(emp.fullName || '').trim()
  if (cleanName.length < 2 || !/^[A-Za-z][A-Za-z .'-]+$/.test(cleanName)) {
    errors.fullName = 'Enter full legal name as on government ID (letters only).'
  }
  const dobErr = validateDob(emp.dob, { requireAdult: true })
  if (dobErr) errors.dob = dobErr
  if (!ALLOWED_GENDERS.includes(emp.gender)) errors.gender = 'Select a valid option.'

  const depErrors = {}
  let spouseCount = 0
  ;(emp.dependents || []).forEach((dep, idx) => {
    const dErr = {}
    const dn = String(dep.fullName || '').trim()
    if (dn.length < 2 || !/^[A-Za-z][A-Za-z .'-]+$/.test(dn)) {
      dErr.fullName = 'Enter dependent full legal name.'
    }
    if (!ALLOWED_RELATIONS.includes(dep.relation)) {
      dErr.relation = 'Select Spouse, Child, or Parent.'
    }
    if (dep.relation === 'Spouse') spouseCount += 1
    const ddErr = validateDob(dep.dob, {
      minYear: 1925,
      requireAdult: dep.relation === 'Spouse' || dep.relation === 'Parent',
    })
    if (ddErr) dErr.dob = ddErr
    if (!ALLOWED_GENDERS.includes(dep.gender)) dErr.gender = 'Select gender.'
    if (Object.keys(dErr).length > 0) depErrors[dep.id || idx] = dErr
  })
  if (spouseCount > 1) errors.dependents = 'Only one spouse can be enrolled under group policy rules.'
  if (Object.keys(depErrors).length > 0) errors.dependentFields = depErrors

  return { valid: Object.keys(errors).length === 0, errors }
}

function csvEscape(val) {
  const s = String(val ?? '')
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

export function generateCleanHrCsv(employees) {
  const headers = [
    'record_id',
    'employee_id',
    'member_type',
    'relation',
    'full_name',
    'date_of_birth',
    'gender',
    'department',
    'verification_status',
  ]
  const seenEmpIds = new Set()
  const rows = [headers.join(',')]

  for (const emp of employees) {
    const eid = emp.employeeId.trim()
    if (seenEmpIds.has(eid)) {
      throw new Error(`Duplicate employee_id blocked in export: ${eid}`)
    }
    seenEmpIds.add(eid)
    const status = emp.status === 'Verified' ? 'VERIFIED' : 'PENDING_VERIFICATION'
    rows.push(
      [
        `${eid}-SELF`,
        eid,
        'EMPLOYEE',
        'Self',
        normalizeName(emp.fullName),
        emp.dob,
        emp.gender,
        emp.department,
        status,
      ]
        .map(csvEscape)
        .join(',')
    )
    ;(emp.dependents || []).forEach((dep, i) => {
      rows.push(
        [
          `${eid}-DEP${i + 1}`,
          eid,
          'DEPENDENT',
          dep.relation,
          normalizeName(dep.fullName),
          dep.dob,
          dep.gender,
          emp.department,
          status,
        ]
          .map(csvEscape)
          .join(',')
      )
    })
  }
  return rows.join('\n') + '\n'
}
