import fs from 'node:fs'
import { DUMMY_EMPLOYEES, generateCleanHrCsv } from './src/lib.js'

const verifiedDemo = structuredClone(DUMMY_EMPLOYEES)
verifiedDemo[0].status = 'Verified'
verifiedDemo[0].dependents.push({
  id: 'DEP-NEW',
  fullName: 'kabir mehta',
  relation: 'Child',
  dob: '2023-04-12',
  gender: 'Male',
})
fs.writeFileSync(new URL('./sample_verified_hr_export.csv', import.meta.url), generateCleanHrCsv(verifiedDemo))
console.log('Wrote sample_verified_hr_export.csv')
