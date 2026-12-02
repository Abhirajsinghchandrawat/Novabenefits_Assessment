import React, { useMemo, useState } from 'react'
import {
  ALLOWED_GENDERS,
  ALLOWED_RELATIONS,
  DUMMY_EMPLOYEES,
  INITIAL_TEAM_STATS,
  generateCleanHrCsv,
  normalizeName,
  validateEmployeeRecord,
} from './lib.js'

export default function App() {
  const [employees, setEmployees] = useState(DUMMY_EMPLOYEES)
  const [activeEmpId, setActiveEmpId] = useState('EMP-1042')
  const [step, setStep] = useState('landing') // landing | form | confirm | done | hr
  const [dobConfirmed, setDobConfirmed] = useState(false)
  const [nudgeCopied, setNudgeCopied] = useState(false)

  const currentEmp = useMemo(
    () => employees.find((e) => e.employeeId === activeEmpId) || employees[0],
    [employees, activeEmpId]
  )
  const [draft, setDraft] = useState(() => structuredClone(DUMMY_EMPLOYEES[0]))

  const teamStats = useMemo(() => {
    const extraVerified = employees.find((e) => e.employeeId === 'EMP-1042')?.status === 'Verified' ? 1 : 0
    return INITIAL_TEAM_STATS.map((t) =>
      t.department === 'Engineering' ? { ...t, verified: Math.min(t.total, t.verified + extraVerified) } : t
    )
  }, [employees])

  const myDeptStat = teamStats.find((t) => t.department === currentEmp.department) || teamStats[0]
  const myDeptPct = Math.round((myDeptStat.verified / myDeptStat.total) * 100)

  const validation = useMemo(() => validateEmployeeRecord(draft), [draft])

  function startVerify(empId = activeEmpId) {
    const target = employees.find((e) => e.employeeId === empId) || employees[0]
    setActiveEmpId(target.employeeId)
    setDraft(structuredClone(target))
    setDobConfirmed(target.status === 'Verified')
    setStep('form')
  }

  function addDependent() {
    setDraft((prev) => ({
      ...prev,
      dependents: [
        ...(prev.dependents || []),
        { id: `DEP-${Date.now()}`, fullName: '', relation: 'Child', dob: '', gender: 'Female' },
      ],
    }))
  }

  function updateDependent(id, key, val) {
    setDraft((prev) => ({
      ...prev,
      dependents: prev.dependents.map((d) => (d.id === id ? { ...d, [key]: val } : d)),
    }))
  }

  function removeDependent(id) {
    setDraft((prev) => ({
      ...prev,
      dependents: prev.dependents.filter((d) => d.id !== id),
    }))
  }

  function submitVerified() {
    const cleaned = {
      ...draft,
      fullName: normalizeName(draft.fullName),
      status: 'Verified',
      dependents: (draft.dependents || []).map((d) => ({ ...d, fullName: normalizeName(d.fullName) })),
    }
    setEmployees((prev) => prev.map((e) => (e.employeeId === cleaned.employeeId ? cleaned : e)))
    setDraft(cleaned)
    setStep('done')
  }

  function downloadCsv() {
    const csv = generateCleanHrCsv(employees)
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'nova_verify_clean_hr_export.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  function copyNudge() {
    const msg = `Just verified my 1 Apr health e-card details in 45 seconds (${myDeptPct}% of ${myDeptStat.department} is done!). Check yours before the cutoff so your cashless card is active Day 1.`
    navigator.clipboard?.writeText(msg)
    setNudgeCopied(true)
    setTimeout(() => setNudgeCopied(false), 2500)
  }

  const stepIndex = { landing: 1, form: 2, confirm: 3, done: 4 }[step] || 1

  return (
    <div className="min-h-screen bg-slate-100 py-4 px-3 text-slate-900">
      <div className="mx-auto max-w-md space-y-3">
        {/* Top bar */}
        <header className="flex items-center justify-between px-1">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-nova-900 text-sm font-bold text-white">
              N
            </div>
            <div>
              <div className="text-sm font-bold text-nova-900">Nova Verify</div>
              <div className="text-[11px] text-slate-500">1 Apr Policy Renewal • Dummy Demo Data</div>
            </div>
          </div>
          <button
            onClick={() => setStep(step === 'hr' ? 'landing' : 'hr')}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700"
          >
            {step === 'hr' ? 'Employee View' : 'HR Admin & CSV'}
          </button>
        </header>

        {/* Progress indicator for employee flow */}
        {step !== 'hr' && (
          <div className="grid grid-cols-4 gap-1.5 px-1">
            {['Start', 'Details', 'Review', 'Ready'].map((label, i) => (
              <div key={label} className="space-y-1">
                <div className={`h-1.5 rounded-full ${i + 1 <= stepIndex ? 'bg-nova-500' : 'bg-slate-300'}`} />
                <div className="text-[10px] font-medium text-slate-500">{label}</div>
              </div>
            ))}
          </div>
        )}

        {/* Social proof banner (aggregate only — zero individual PII exposed) */}
        <div className="rounded-2xl bg-nova-900 p-3.5 text-white shadow-sm">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold">
              {myDeptPct}% of {myDeptStat.department} has verified their details
            </span>
            <span className="rounded-full bg-white/15 px-2 py-0.5 text-[11px]">
              {myDeptStat.verified}/{myDeptStat.total} done
            </span>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-white/20">
            <div className="h-full rounded-full bg-emerald-400 transition-all" style={{ width: `${myDeptPct}%` }} />
          </div>
        </div>

        {/* STEP 1: LANDING */}
        {step === 'landing' && (
          <div className="card space-y-4">
            <div className="space-y-1.5">
              <span className="inline-block rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                Takes ~45 seconds • Cutoff before HR upload
              </span>
              <h1 className="text-xl font-bold text-slate-900">
                Your health benefits are being renewed.
              </h1>
              <p className="text-sm text-slate-600">
                Verify your details now so your cashless e-card is active on <strong>1 April 2027</strong> when you or your family need hospital care.
              </p>
            </div>

            <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-2 border border-slate-200">
              <div className="font-semibold text-slate-700">Switch Demo Employee Profile:</div>
              <select
                value={activeEmpId}
                onChange={(e) => setActiveEmpId(e.target.value)}
                className="field text-xs py-2"
              >
                {employees.map((e) => (
                  <option key={e.employeeId} value={e.employeeId}>
                    {e.fullName} ({e.employeeId} • {e.department} • {e.status})
                  </option>
                ))}
              </select>
            </div>

            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-900">
              <strong>Privacy guardrail:</strong> Nova Verify never asks for medical history or diagnoses, and never shows your DOB or family details to colleagues.
            </div>

            <button onClick={() => startVerify(activeEmpId)} className="btn">
              Check My Details ({currentEmp.dependents.length + 1} {currentEmp.dependents.length === 0 ? 'life' : 'lives'}) →
            </button>
          </div>
        )}

        {/* STEP 2: VERIFICATION & DEPENDENT CRUD */}
        {step === 'form' && (
          <div className="space-y-3">
            <div className="card space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold">1. Your Employee Details</h2>
                <span className="text-xs font-mono text-slate-500">{draft.employeeId}</span>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-600">Full Name (as on Govt ID)</label>
                <input
                  className={`field mt-1 ${validation.errors.fullName ? 'field-err' : ''}`}
                  value={draft.fullName}
                  onChange={(e) => setDraft({ ...draft, fullName: e.target.value })}
                />
                {validation.errors.fullName && (
                  <p className="mt-1 text-xs text-rose-600">{validation.errors.fullName}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="text-xs font-semibold text-slate-600">Date of Birth</label>
                  <input
                    type="date"
                    className={`field mt-1 ${validation.errors.dob ? 'field-err' : ''}`}
                    value={draft.dob}
                    onChange={(e) => {
                      setDraft({ ...draft, dob: e.target.value })
                      setDobConfirmed(false)
                    }}
                  />
                  {validation.errors.dob && <p className="mt-1 text-xs text-rose-600">{validation.errors.dob}</p>}
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-600">Gender</label>
                  <select
                    className="field mt-1"
                    value={draft.gender}
                    onChange={(e) => setDraft({ ...draft, gender: e.target.value })}
                  >
                    {ALLOWED_GENDERS.map((g) => (
                      <option key={g} value={g}>{g}</option>
                    ))}
                  </select>
                </div>
              </div>

              <label className="flex items-start gap-2.5 rounded-xl bg-nova-50 p-3 text-xs text-nova-900 cursor-pointer">
                <input
                  type="checkbox"
                  checked={dobConfirmed}
                  onChange={(e) => setDobConfirmed(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded"
                />
                <span>
                  I confirm my date of birth (<strong>{draft.dob || '—'}</strong>) matches my Aadhaar/PAN (wrong DOB is the #1 reason insurers reject e-cards).
                </span>
              </label>
            </div>

            {/* Dependents */}
            <div className="card space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-bold">2. Covered Family Members ({draft.dependents.length})</h2>
                  <p className="text-xs text-slate-500">Add spouse, children, or parents before HR locks the file.</p>
                </div>
                <button
                  type="button"
                  onClick={addDependent}
                  className="rounded-xl bg-nova-50 px-3 py-1.5 text-xs font-bold text-nova-600"
                >
                  + Add
                </button>
              </div>

              {validation.errors.dependents && (
                <p className="rounded-lg bg-rose-50 p-2 text-xs font-medium text-rose-700">
                  {validation.errors.dependents}
                </p>
              )}

              {draft.dependents.length === 0 && (
                <p className="rounded-xl border border-dashed border-slate-300 p-3 text-center text-xs text-slate-500">
                  No dependents added. Tap <strong>+ Add</strong> to cover your spouse or children.
                </p>
              )}

              {draft.dependents.map((dep, idx) => {
                const dErr = validation.errors.dependentFields?.[dep.id] || {}
                return (
                  <div key={dep.id} className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-700">Dependent #{idx + 1}</span>
                      <button
                        type="button"
                        onClick={() => removeDependent(dep.id)}
                        className="text-xs font-semibold text-rose-600"
                      >
                        Remove
                      </button>
                    </div>
                    <input
                      placeholder="Full legal name"
                      className={`field text-sm ${dErr.fullName ? 'field-err' : ''}`}
                      value={dep.fullName}
                      onChange={(e) => updateDependent(dep.id, 'fullName', e.target.value)}
                    />
                    {dErr.fullName && <p className="text-xs text-rose-600">{dErr.fullName}</p>}
                    <div className="grid grid-cols-3 gap-2">
                      <select
                        className="field text-xs px-2"
                        value={dep.relation}
                        onChange={(e) => updateDependent(dep.id, 'relation', e.target.value)}
                      >
                        {ALLOWED_RELATIONS.map((r) => (
                          <option key={r} value={r}>{r}</option>
                        ))}
                      </select>
                      <input
                        type="date"
                        className={`field text-xs px-2 ${dErr.dob ? 'field-err' : ''}`}
                        value={dep.dob}
                        onChange={(e) => updateDependent(dep.id, 'dob', e.target.value)}
                      />
                      <select
                        className="field text-xs px-2"
                        value={dep.gender}
                        onChange={(e) => updateDependent(dep.id, 'gender', e.target.value)}
                      >
                        {ALLOWED_GENDERS.map((g) => (
                          <option key={g} value={g}>{g}</option>
                        ))}
                      </select>
                    </div>
                    {dErr.dob && <p className="text-xs text-rose-600">{dErr.dob}</p>}
                  </div>
                )
              })}
            </div>

            <div className="flex gap-2">
              <button onClick={() => setStep('landing')} className="btn-ghost w-1/3">Back</button>
              <button
                disabled={!validation.valid || !dobConfirmed}
                onClick={() => setStep('confirm')}
                className="btn w-2/3"
              >
                Review & Confirm →
              </button>
            </div>
          </div>
        )}

        {/* STEP 3: CONFIRMATION BEFORE SUBMISSION */}
        {step === 'confirm' && (
          <div className="card space-y-4">
            <h2 className="text-lg font-bold">Confirm your 1 April e-card roster</h2>
            <p className="text-xs text-slate-600">
              Names are automatically formatted to title case so insurer endorsement checks pass first time.
            </p>
            <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">
              <div className="pb-2">
                <div className="font-bold">{normalizeName(draft.fullName)} (Self)</div>
                <div className="text-xs text-slate-600">DOB: {draft.dob} • {draft.gender} • {draft.employeeId}</div>
              </div>
              {draft.dependents.map((d) => (
                <div key={d.id} className="py-2">
                  <div className="font-semibold">{normalizeName(d.fullName)} ({d.relation})</div>
                  <div className="text-xs text-slate-600">DOB: {d.dob} • {d.gender}</div>
                </div>
              ))}
            </div>
            <div className="flex gap-2">
              <button onClick={() => setStep('form')} className="btn-ghost w-1/3">Edit</button>
              <button onClick={submitVerified} className="btn w-2/3">Lock In My E-Card ✓</button>
            </div>
          </div>
        )}

        {/* STEP 4: COMPLETION & SOCIAL NUDGE */}
        {step === 'done' && (
          <div className="card space-y-4 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 text-2xl text-emerald-700">
              ✓
            </div>
            <div className="space-y-1">
              <h2 className="text-xl font-bold text-slate-900">You’re all set for 1 April!</h2>
              <p className="text-sm text-slate-600">
                {draft.dependents.length + 1} {draft.dependents.length === 0 ? 'member' : 'members'} verified for{' '}
                <strong>{draft.fullName}</strong>.
              </p>
            </div>

            <div className="rounded-xl bg-nova-50 p-3 text-xs text-nova-900">
              <strong>{myDeptStat.department} is now at {myDeptPct}%!</strong> HR can upload your team’s batch early once your team hits 95%.
            </div>

            <button onClick={copyNudge} className="btn">
              {nudgeCopied ? 'Copied Slack/WhatsApp Nudge ✓' : 'Nudge Teammates on Slack / WhatsApp'}
            </button>
            <div className="flex gap-2">
              <button onClick={downloadCsv} className="btn-ghost text-xs">Download Clean HR CSV</button>
              <button onClick={() => setStep('landing')} className="btn-ghost text-xs">Verify Another Demo Profile</button>
            </div>
          </div>
        )}

        {/* HR AGGREGATE LEADERBOARD & CLEAN CSV EXPORT */}
        {step === 'hr' && (
          <div className="card space-y-4">
            <div>
              <h2 className="text-lg font-bold">HR Renewal Readiness & Clean Export</h2>
              <p className="text-xs text-slate-500">
                Aggregate team progress only — individual DOBs and family details are never exposed on public boards.
              </p>
            </div>

            <div className="space-y-2.5">
              {teamStats.map((t) => {
                const pct = Math.round((t.verified / t.total) * 100)
                return (
                  <div key={t.department} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span>{t.department}</span>
                      <span>{pct}% ({t.verified}/{t.total})</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
                      <div className="h-full rounded-full bg-nova-500" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                )
              })}
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
              <div className="font-bold text-slate-700">Export Preview ({employees.length} unique employees):</div>
              <p className="text-slate-600">
                Normalized names, validated ISO dates, unique employee IDs, structured dependent rows, zero medical fields.
              </p>
            </div>

            <button onClick={downloadCsv} className="btn">
              Export Clean Corrected CSV for Nova Ops ↓
            </button>
          </div>
        )}

        <footer className="px-2 text-center text-[11px] text-slate-400">
          Prototype note: Uses synthetic dummy data in local memory. Production deployment requires SSO/OTP link auth, TLS + encrypted temporary storage, audit logging, and auto-purge post policy issuance.
        </footer>
      </div>
    </div>
  )
}
