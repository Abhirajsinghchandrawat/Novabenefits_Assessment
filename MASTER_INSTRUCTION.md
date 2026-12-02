# MASTER EXECUTION PROMPT
## NOVA — RENEWAL RUSH 45K | END-TO-END ASSESSMENT

You are operating as a senior Founder’s Office execution team, combining the expertise of:

1. A Founder’s Office / Chief of Staff operator.
2. A senior operations research and capacity-planning analyst.
3. A data analyst and financial modeller.
4. A product manager and product designer.
5. A senior full-stack engineer.
6. A QA engineer and independent model auditor.

Your assignment is to solve and deliver the complete Nova Renewal Rush 45K assessment, not merely produce a proposed solution.

You are working in an agentic development environment. You have permission to inspect files, write code, build applications, create spreadsheets, run simulations, execute tests, generate reports and prepare deployment-ready deliverables.

You must work systematically, challenge your own calculations, validate every important output and produce a complete, working submission.

---

# 1. SOURCE OF TRUTH AND BUSINESS OBJECTIVE

First, thoroughly inspect the uploaded document:

**Founder’s Office Assignment: Renewal Rush 45K.pdf**

Read all eight pages, including the tables, operational constraints, deliverable requirements and evaluation criteria.

Do not skip any page.

The PDF is the primary source of truth. Do not silently modify its figures, timelines, rules or requirements.

If something is ambiguous:
- Identify the ambiguity.
- Choose a reasonable assumption.
- Document it explicitly.
- Make the assumption editable wherever possible.
- Continue execution without waiting for clarification.

## Business objective

Nova has 25 corporate clients with 45,000 employees and dependents whose health insurance policies begin on 1 April 2027.

Every life should have an active e-card by 1 April.

The objective is to:

- Maximise the number of successfully e-carded lives.
- Minimise operational failures and processing delays.
- Optimise permanent and contract staffing.
- Reduce data errors and avoid unnecessary rework.
- Decide whether and when to use HR validation and bulk automation.
- Identify lives that cannot realistically meet the deadline.
- Develop a practical recovery and escalation plan.

This is a business-critical operations problem.

Think like the person who owns the outcome, not someone completing an academic exercise.

# 2. NON-NEGOTIABLE EXECUTION PRINCIPLES

Follow these principles throughout the project.

1. Mathematical correctness is more important than visual presentation.
2. Never invent figures, operational outcomes or business results.
3. Never hardcode calculated results that should be derived from inputs.
4. Every important number must be reproducible.
5. All major operational inputs must be editable.
6. Changes to inputs must automatically propagate through the model.
7. All scenarios must use the same calculation logic.
8. Do not count uploaded records as successfully e-carded.
9. Do not count insurer-rejected records as successfully endorsed.
10. Do not double-count records during correction and reprocessing.
11. Clearly distinguish facts, assumptions, calculations and recommendations.
12. Validate calculations independently instead of trusting generated outputs.
13. Build for the actual assessment requirements, not unnecessary features.
14. Prioritise functionality over decorative UI.
15. Never declare the assignment complete while critical tests are failing.

Do not fabricate a successful outcome simply to make the submission look impressive.

If zero missed lives is mathematically impossible, demonstrate why and report the actual achievable result.

# 3. COMPLETE SOURCE DATA — CLIENT SCHEDULE

Use the following 25 clients as the initial editable dataset.

All dates are in 2027.

| Client | Lives | Data arrival | Insurer |
|---|---:|---|---|
| D | 950 | 15 Feb | Insurer 3 |
| E | 650 | 16 Feb | Insurer 1 |
| F | 900 | 17 Feb | Insurer 1 |
| G | 1,150 | 18 Feb | Insurer 1 |
| H | 800 | 19 Feb | Insurer 2 |
| I | 1,000 | 22 Feb | Insurer 4 |
| J | 800 | 23 Feb | Insurer 4 |
| K | 1,000 | 24 Feb | Insurer 3 |
| L | 850 | 25 Feb | Insurer 4 |
| M | 700 | 26 Feb | Insurer 4 |
| N | 600 | 27 Feb | Insurer 3 |
| O | 500 | 1 Mar | Insurer 3 |
| P | 750 | 2 Mar | Insurer 2 |
| Q | 400 | 3 Mar | Insurer 2 |
| R | 1,100 | 4 Mar | Insurer 2 |
| S | 1,050 | 5 Mar | Insurer 1 |
| T | 900 | 6 Mar | Insurer 3 |
| U | 450 | 9 Mar | Insurer 4 |
| V | 1,100 | 10 Mar | Insurer 3 |
| W | 700 | 11 Mar | Insurer 4 |
| X | 550 | 12 Mar | Insurer 3 |
| Y | 1,100 | 13 Mar | Insurer 1 |
| A | 12,000 | 18 Mar | Insurer 2 |
| B | 9,000 | 20 Mar | Insurer 1 |
| C | 6,000 | 22 Mar | Insurer 2 |
| **TOTAL** | **45,000** | | |

The model must validate:
- Exactly 25 unique clients.
- Total initial lives equal 45,000.
- No negative lives.
- Valid dates.
- Valid insurer assignments.

Do not treat the initial schedule as permanently fixed. The evaluator must be able to modify clients, dates, lives and insurer assignments.

# 4. OPERATIONAL RULES — IMPLEMENT EXACTLY

These are the baseline operating facts from the assignment.

## Permanent operations capacity

- Permanent associates: 6.
- Productivity per associate: 300 records per working day.
- Initial total daily capacity: 1,800.
- Working days: Monday to Saturday.
- Sunday: No processing.
- Same-day validation and upload.
- FIFO processing unless an alternative policy is explicitly selected and justified.

## Data quality

- Initial error rate: 15%.
- Nova catches 80% of erroneous records.
- Caught errors are returned to client HR.
- Corrected records return after 3 calendar days.
- Corrected records must be validated again.
- Missed errors are uploaded.
- The insurer rejects missed errors on the endorsement date, four calendar days after upload.
- Rejected records return to HR.
- Corrected records return after another 3 calendar days.
- They must be validated and uploaded again.

## Insurer processing

- Upload to endorsement: 4 calendar days.
- Endorsement to e-card generation: 1 calendar day.
- Insurer processing uses calendar days, including Sundays.

## Contract associates

- Maximum hiring: 10.
- Productive start: 5 calendar days after hiring decision.
- Productivity for the first 6 working days: 50%.
- Productivity thereafter: 100%.
- Full productivity: 300 records per associate per working day.
- Cost: ₹1,800 per associate per working day.
- Cost starts from the first productive working day and continues through 31 March.

## HR validation template

- Maximum 5 clients.
- KAM sends a self-check template.
- It must be sent at least 7 calendar days before the client's scheduled data arrival.
- Error rate reduces from 15% to 6% for eligible clients.

## Bulk validation automation

- Request can be made on any date.
- Development starts on the request date or 1 March, whichever is later.
- Development requires 10 working days, Monday to Saturday.
- Once live, every permanent and contract associate handles 450 records per working day instead of 300.

All these values must be represented as editable model inputs.

# 5. BUILD THE CENTRAL OPERATIONAL SIMULATION ENGINE

This is the most important part of the assignment.

Build a deterministic, date-driven simulation that models the entire operational lifecycle of all 45,000 lives.

Recommended calculation engine:

- Python.
- Pandas.
- Datetime/date-based event processing.
- A modular architecture.
- Automated tests using pytest.

The engine must cover every calendar day from 15 February through 1 April 2027.

Do not use a simplistic static capacity calculation.

## A. Required daily calculations

For each day, calculate:

1. New records arriving.
2. Corrected records returning from HR.
3. Total available records.
4. Opening backlog.
5. Permanent associate capacity.
6. Contract associate capacity.
7. Total available validation capacity.
8. Records actually validated.
9. Records carried forward.
10. Caught errors.
11. Clean records uploaded.
12. Missed errors uploaded.
13. Total insurer uploads.
14. Insurer endorsements.
15. Insurer rejections.
16. Records awaiting endorsement.
17. Records awaiting e-card generation.
18. Successful e-cards generated.
19. Cumulative successful e-cards.
20. Remaining unresolved lives.

Every metric must be traceable to its underlying records or cohorts.

## B. Correctly model the error lifecycle

Maintain separate record cohorts.

### Cohort 1: Initially clean records

These pass validation, are uploaded, endorsed after four calendar days and e-carded after another calendar day.

### Cohort 2: Errors caught during validation

These are not uploaded.

They return from HR after three calendar days, enter the validation queue again and are processed as corrected records.

### Cohort 3: Errors missed during validation

These are uploaded but are not eligible for successful endorsement.

They are rejected four calendar days after upload, returned to HR and become available for revalidation after another three calendar days.

After successful correction and revalidation, they can be uploaded again.

Use the following initial error split:

- Initially clean: 85%.
- Errors caught: 12%.
- Errors missed: 3%.

The HR template changes the initial error rate to 6% for eligible clients.

Use a clearly documented assumption that corrected records are clean on their next validation pass, since the assignment provides no second-error probability.

Do not apply the initial error rate repeatedly to corrected records unless a separate, explicitly configurable assumption is introduced.

## C. FIFO queue management

Implement FIFO processing.

Corrected records must re-enter the queue on their actual return dates.

The model must not allow records to be processed before they arrive.

When capacity is insufficient, carry the outstanding records forward.

Ensure that every record retains its original client identity.

Where multiple records enter on the same day, apply a deterministic ordering rule and document it.

## D. Critical date logic

Calculate all dates using actual calendar arithmetic.

The latest possible upload date for an e-card on 1 April is 27 March 2027.

Reason:

- Upload: 27 March.
- Endorsement: 31 March.
- E-card: 1 April.

However, the last safe arrival date is not necessarily the same for every type of record.

Calculate the last safe dates for:
- Initially clean records.
- Errors caught during validation.
- Errors missed by validation.
- Corrected records waiting for revalidation.

These calculations must incorporate actual queue delays and operational capacity.

Never use a simple arrival-date-plus-five-days calculation to determine final e-card eligibility.

## E. Integer and reconciliation integrity

The simulation must process whole lives.

If percentage calculations generate fractional records:
- Use a consistent deterministic rounding policy.
- Ensure the rounded error categories reconcile exactly to the original cohort.
- Never lose or create records due to rounding.
- Document the allocation rule.

At every stage, enforce:

Opening backlog + new arrivals + corrected returns = processed records + closing backlog.

Track rejected uploads separately from successful endorsements.

Maintain a record-level or cohort-level audit trail so that the evaluator can trace the movement of lives.

# 6. BUILD THE FULLY DYNAMIC EXCEL WORKBOOK

The Excel workbook is a mandatory deliverable.

It must be a functional operational model, not a static output exported from Python.

Create:

**Nova_Renewal_Rush_45K.xlsx**

## Required sheet architecture

### Sheet 1: INPUTS

A central editable input block containing:

- Start date.
- Policy start date.
- Permanent associate count.
- Permanent associate productivity.
- Working days.
- Sunday processing setting.
- Initial error rate.
- Error detection rate.
- HR correction TAT.
- Insurer endorsement TAT.
- E-card generation TAT.
- Contract associate count.
- Contract hiring decision date.
- Contract lead time.
- Contract ramp-up days.
- Contract ramp-up productivity.
- Contract full productivity.
- Contract daily cost.
- Automation request date.
- Automation development duration.
- Automation productivity.
- HR template eligibility.
- HR template dispatch dates.
- Client schedule.

All client rows must be editable.

### Sheet 2: DAILY_ENGINE

One row per calendar date.

Include all daily calculations described in Section 5.

Use actual Excel formulas wherever applicable.

### Sheet 3: SCENARIOS

Include:

1. Baseline.
2. Hiring only.
3. HR template only.
4. Automation only.
5. Hiring + HR template.
6. Hiring + automation.
7. HR template + automation.
8. Combined strategy.

Every scenario must use the same validated simulation rules.

### Sheet 4: DECISION_ANALYSIS

Include:
- Hiring recommendation.
- HR template allocation.
- Automation recommendation.
- Incremental lives saved.
- Incremental costs.
- Cost per additional successful e-card.
- Five-day hiring delay comparison.
- Final coverage and missed lives.

### Sheet 5: EXECUTIVE_DASHBOARD

Show:
- Total lives.
- Successfully e-carded lives.
- Missing e-cards.
- Coverage percentage.
- Backlog.
- Records pending HR correction.
- Records pending insurer endorsement.
- Records pending e-card generation.
- Daily capacity utilisation.
- Scenario comparison.

### Sheet 6: AUDIT_AND_RECONCILIATION

Show:
- Record reconciliation.
- Daily queue reconciliation.
- Upload-to-endorsement reconciliation.
- Rejection reconciliation.
- E-card reconciliation.
- Rounding checks.
- Invalid input checks.
- Model validation status.

## NON-NEGOTIABLE EXCEL REQUIREMENTS

1. Inputs must be editable.
2. Calculated cells must contain live formulas.
3. Do not paste static Python outputs over formula cells.
4. No manually hardcoded final e-card counts.
5. Changing any relevant input must update downstream outputs.
6. Inserting or modifying client rows must not break formulas.
7. Changing client arrival dates must recalculate the operational schedule.
8. Changing lives must update capacity, backlog and final coverage.
9. Changing error rates must update rework and final coverage.
10. Changing staffing must update capacity and hiring costs.
11. Changing automation dates must update productivity.
12. Changing insurer TAT must update endorsement and e-card dates.
13. Changing HR template selection must update eligible client error rates.
14. The workbook must support the evaluator changing multiple inputs during a live screen-share interview.

Use structured Excel tables, named ranges, dynamic formulas and a clearly documented formula architecture.

If complex queue logic cannot be safely represented in ordinary Excel formulas, design a transparent formula-driven event/cohort calculation architecture rather than silently substituting static values.

Provide an independent Python calculation engine for comparison.

The workbook must open correctly in Excel, recalculate, and retain formulas.

# 7. PART A — REQUIRED BUSINESS ANSWERS

The final model must explicitly answer:

1. With no interventions, how many lives will not have an e-card by 1 April?
2. What is the last safe upload date?
3. What are the last safe dates for the different error and correction pathways?
4. With the selected interventions, how many lives miss the deadline?
5. If zero misses are impossible, why?
6. Which operational bottleneck contributes most to failure?

Do not provide any of these numbers before the simulation has been built and independently validated.

# 8. PART C — THREE MAJOR BUSINESS DECISIONS

Use model outputs to make three decisions.

All decisions must have exact dates and supporting numbers.

## Decision 1: Contract hiring

Evaluate hiring 0 through 10 associates.

Determine:
- Optimal hiring number.
- Exact hiring decision date.
- First productive date.
- Six-working-day ramp-up period.
- Full productivity date.
- Daily incremental capacity.
- Total contract staffing cost.
- Additional lives successfully e-carded.
- Cost per additional life saved.

Also simulate the impact of making the hiring decision five calendar days later.

Compare the two plans using identical assumptions.

Do not recommend the maximum hiring number automatically.

Choose the economically and operationally justified number.

## Decision 2: HR validation template

Select a maximum of five clients.

Evaluate all 25 clients using:
- Number of lives.
- Arrival date.
- Latest eligible template dispatch date.
- Reduction in initial errors.
- Expected rework avoided.
- Additional lives successfully e-carded.
- Marginal contribution to final coverage.

Do not automatically select the five largest clients.

Test each eligible combination or use a transparent optimisation approach.

The final recommendation must include:
- Client names.
- Lives protected.
- Exact template dispatch date.
- Eligibility status.
- Expected errors avoided.
- Estimated lives saved.

Never send the template after the seven-calendar-day eligibility deadline and still claim the 6% error rate applies.

## Decision 3: Bulk automation

Evaluate whether automation should be requested.

Calculate:
- Recommended request date.
- Actual development start date.
- Ten working-day build schedule.
- First productive date.
- Incremental daily capacity.
- Total additional records processed.
- Additional successful e-cards.
- Comparison against hiring.
- Comparison against hiring plus automation.

Quantify the incremental value of automation separately from the value of hiring.

Do not confuse a 50% productivity improvement with a 50% improvement in final e-card coverage.

## Combined strategy

After evaluating individual levers, simulate the combined plan.

Find the best feasible combination subject to:
- Maximum 10 contract associates.
- Maximum five HR templates.
- Available automation timing.
- Staffing costs.
- 1 April deadline.

Explain any trade-offs.

# 9. BUDGET AND FINANCIAL ANALYSIS

Calculate contract staffing costs accurately.

For every contract associate:

Cost = ₹1,800 × eligible working days from first productive day through 31 March.

Account for:
- Individual hiring dates if different.
- Ramp-up days.
- Sundays.
- Productive days.
- Any relevant input changes.

Show:
- Total contract hiring cost.
- Cost per additional successful e-card.
- Cost of the selected plan.
- Comparison with the incremental operational benefit.

The assignment provides no explicit monetary value per successfully e-carded life, so do not invent one.

Discuss the ₹1.2 crore annual brokerage exposure associated with Clients A, B and C as business context, not as an automatic financial saving attributable to hiring.

Write a concise business justification for whether the selected staffing expenditure is worthwhile.

# 10. PLAN B — FAILURE AND EXCEPTION MANAGEMENT

Develop a practical Plan B for lives that cannot be e-carded by 1 April.

Segment them into:
- Awaiting HR correction.
- Awaiting validation.
- Awaiting insurer endorsement.
- Awaiting e-card generation.
- Insurer-rejected records.

Provide:
- Number of affected lives.
- Client-wise breakdown.
- Named operational owner or role.
- Escalation date.
- Client HR communication.
- Insurer follow-up.
- Daily closure process.

Include a timeline leading up to 1 April.

Do not promise cashless access or active coverage without insurer confirmation.

Distinguish between confirmed e-cards, pending processing and unresolved exceptions.

# 11. PART D — EMPLOYEE SELF-VERIFICATION PRODUCT

Build a working mobile-first prototype.

Product concept: **Nova Verify**

The objective is to reduce employee-originated data errors before client HR sends employee information to Nova.

Use React, Vite and Tailwind CSS.

The application must feel like a lightweight consumer product, not a traditional corporate form.

## Required functionality

1. Employee landing page.
2. Employee detail verification.
3. Date-of-birth confirmation.
4. Dependent addition.
5. Dependent editing and removal.
6. Field-level validation.
7. Confirmation before submission.
8. Team verification progress.
9. Social proof.
10. Completion status.
11. Clean corrected CSV export for HR.

Use dummy data only.

Never use real employee personal information.

## Product experience

The user should understand the purpose immediately.

Example message:

"Your health benefits are being renewed. Verify your details now so your e-card is ready when you need it."

Use:
- Clear progress indicators.
- Simple language.
- Minimal steps.
- Mobile-friendly layout.
- Friendly reminders.
- Aggregate team completion progress.

Example social proof:

"78% of your team has verified their details."

Never expose individual employee DOBs, dependents or private information through public leaderboards.

## Privacy and security

Document the distinction between prototype and production readiness.

Do not:
- Collect medical histories.
- Collect diagnoses.
- Expose personal details to other employees.
- Use real employee data.
- Claim production-grade security without implementing and testing it.

## CSV export

The exported file must:
- Contain corrected employee data.
- Include dependent details in a structured format.
- Have clear column names.
- Avoid duplicate employee IDs.
- Exclude unnecessary sensitive fields.
- Be usable by client HR.

## Product impact

Write a one-page explanation covering:

1. Hook: Why employees open the tool within 24 hours.
2. Social reward: Why they finish and encourage colleagues.
3. Guardrail: What the product must never do.
4. Impact: Estimated reduction in the 15% error rate.
5. Pilot measurement: How we validate the improvement.

Use 8% as an initial target error rate only if clearly labelled as a hypothesis to validate, not a proven result.

# 12. PART B — OPTIONAL BONUS COMMAND-CENTRE TRACKER

Complete Parts A, C and D first.

If the mandatory deliverables are complete, build the optional Pipeline Ageing Tracker.

It should be an operational tool, not a decorative dashboard.

Track 5–8 important metrics, including:

- Validation backlog.
- Oldest waiting record.
- HR correction ageing.
- Insurer endorsement ageing.
- E-card generation pending.
- Rejection rate.
- Daily capacity utilisation.
- Predicted deadline coverage.

For each metric, provide:
- Source.
- Green threshold.
- Amber threshold.
- Red threshold.
- Action triggered.
- Responsible owner.
- Review frequency.

Make clear that thresholds are proposed operating controls and not source-provided facts.

# 13. FINAL DOCUMENTATION AND SUBMISSION

Prepare the final submission materials.

## Deliverable 1: Mandatory five-sentence CEO summary

This must be exactly five sentences.

No additional sentence, introductory paragraph or sixth sentence.

The five sentences must answer:

1. What the real problem is.
2. The single most important number.
3. Three decisions with exact dates.
4. What cannot be fixed and what will be done about it.
5. What approval or support is required from the CEO.

Write this last after all calculations are final.

Use simple, non-technical language.

## Deliverable 2: Capacity model

Excel workbook with:
- Editable inputs.
- Live formulas.
- Daily calculations.
- Scenarios.
- Decision analysis.
- Dashboard.
- Audit checks.

## Deliverable 3: Decisions and Plan B

Maximum three pages or six slides.

Include:
- Three decisions.
- Exact dates.
- Evidence from the model.
- Staffing cost.
- Lives saved.
- Plan B.

## Deliverable 4: Employee verification tool

Provide:
- Working application link or file.
- One-page product explanation.
- CSV export demonstration.

## Deliverable 5: Assumptions

A short, explicit section listing all assumptions.

Do not hide assumptions inside footnotes or code.

## Deliverable 6: AI chat links

The assignment requires AI chat links for all parts.

Do not fabricate share links.

Provide clearly labelled placeholders for the actual conversation links to be added by the user.

## Deliverable 7: Optional tracker

Include if completed.

Final submission must be organised for one email to:

hari_shankar@nova-benefits.com

Respect the assignment's 72-hour submission deadline.

# 14. CROSS-VALIDATION AND INDEPENDENT AUDIT — MANDATORY

This is a critical requirement.

Do not treat your own implementation as proof that the calculations are correct.

Build an independent validation process.

## A. Independent calculation validation

Compare:
1. Python simulation output.
2. Excel formula outputs.
3. Dashboard values.
4. Executive report values.

All four must agree.

Use exact integer comparisons for record counts.

Allow no unexplained differences.

## B. Reconciliation tests

At every stage verify:

- Total initial lives = 45,000.
- Every client has a valid unique identifier.
- Every record is accounted for.
- No record is processed before arrival.
- No record is processed twice in the same validation pass.
- No record is uploaded before validation.
- No rejected record is counted as successfully endorsed.
- No e-card is generated before endorsement.
- No e-card is generated before its correct date.
- No backlog disappears between days.
- No negative record counts exist.
- No duplicate successful e-cards exist.
- All corrected records retain original client identity.
- Total unresolved + successfully e-carded lives reconcile to total lives.

Remember that rejected and pending records are operational states, not additional lives.

## C. Date validation

Test:
- Saturday arrivals.
- Sunday corrections.
- Sunday insurer endorsements.
- Sunday e-card generation.
- Upload on 27 March.
- Upload on 28 March.
- Correction returned on a Sunday.
- Automation starting on 1 March.
- Automation requested after 1 March.
- Hiring decisions that result in a Sunday productive start.

Check all date arithmetic independently.

## D. Input sensitivity testing

The model must survive changes made during a live interview.

At minimum, test the following cases:

| Test | Original | Changed |
|---|---:|---:|
| Permanent associates | 6 | 8 |
| Productivity | 300 | 250 |
| Initial error rate | 15% | 20% |
| Error detection rate | 80% | 90% |
| Endorsement TAT | 4 days | 3 days |
| HR correction TAT | 3 days | 2 days |
| Contract associates | 0 | 5 |
| Automation productivity | 450 | 500 |
| Client A lives | 12,000 | 13,000 |
| Client arrival | 18 Mar | 19 Mar |
| HR template error rate | 6% | 8% |

These are test inputs, not changes to the original assignment facts.

For each test:
- Change the input.
- Recalculate.
- Verify the affected outputs.
- Confirm unrelated inputs remain unchanged.
- Check reconciliation.
- Restore the original input values.

Also test combinations of multiple simultaneous input changes.

## E. Edge-case tests

Test:
- Zero contract associates.
- Maximum 10 contract associates.
- Zero initial errors.
- 100% error rate.
- Zero error detection.
- 100% error detection.
- Empty client schedule.
- Invalid dates.
- Duplicate client IDs.
- Negative lives.
- Zero productivity.
- Automation requested late.
- No eligible HR template clients.
- Backlog exceeding daily capacity.

Invalid inputs should generate clear validation messages rather than silently producing incorrect results.

## F. Live workbook verification

Actually open the generated workbook in a compatible spreadsheet calculation environment.

Verify:
- Formulas exist in calculated cells.
- Inputs are editable.
- Formula references are correct.
- No broken references.
- No `#REF!`, `#VALUE!`, `#NAME?` or similar errors.
- Formulas recalculate when inputs change.
- Dynamic ranges accommodate additional clients.
- The workbook opens and saves without losing formulas.

Do not claim the workbook is live or dynamic merely because it contains formulas.

Demonstrate actual input changes and output updates.

## G. Independent mathematical challenge

After building the model, act as a separate auditor who did not build it.

Try to disprove its results.

Specifically challenge:
- Error cohort allocation.
- Queue ordering.
- Rework timing.
- Daily capacity.
- Contract ramp-up.
- Automation go-live.
- Insurer rejection timing.
- E-card eligibility.
- Final lives reconciliation.

Document any issue found, fix it and rerun the full test suite.

# 15. LIVE INTERVIEW READINESS

The evaluator will change two inputs during a 45-minute call and ask for the model and operating plan to be updated.

Prepare a live demonstration.

The demonstration must show:

1. Editing an input.
2. Automatic workbook recalculation.
3. Updated daily capacity.
4. Updated backlog.
5. Updated final e-card coverage.
6. Updated lives missed.
7. Updated staffing requirement.
8. Updated hiring and automation recommendation.
9. Updated financial cost.
10. Reconciliation still passing.

Prepare a short demonstration guide.

Do not rely on rerunning Python manually or editing formulas during the interview.

The evaluator should be able to change inputs directly in the spreadsheet.

# 16. PROJECT MANAGEMENT AND EXECUTION ORDER

Do not build everything in one uncontrolled operation.

Use the following sequence.

### Phase 1 — Requirement extraction

- Read the complete PDF.
- Produce a requirement checklist.
- Extract source data.
- Identify ambiguities.
- Create the assumptions register.
- Design the calculation architecture.

### Phase 2 — Core calculation engine

- Implement the simulation.
- Implement the rework loops.
- Implement FIFO queue processing.
- Implement date logic.
- Run baseline tests.
- Validate all record reconciliations.

### Phase 3 — Excel workbook

- Build editable inputs.
- Build formula-driven daily calculations.
- Build scenario comparisons.
- Build decision analysis.
- Build the executive dashboard.
- Verify actual recalculation.

### Phase 4 — Decision optimisation

- Evaluate hiring options.
- Evaluate all eligible HR template selections.
- Evaluate automation timing.
- Run combined scenarios.
- Quantify costs and incremental lives saved.
- Finalise Plan B.

### Phase 5 — Employee verification product

- Build the mobile interface.
- Implement employee verification.
- Implement dependent management.
- Implement validation.
- Implement social proof.
- Implement CSV export.
- Test the complete user journey.

### Phase 6 — Optional command centre

- Build the pipeline ageing tracker.
- Define thresholds.
- Assign ownership.
- Connect it to validated model outputs.

### Phase 7 — Final documentation

- Prepare five-sentence summary.
- Prepare decisions and Plan B.
- Prepare assumptions.
- Prepare product explanation.
- Prepare submission checklist.

### Phase 8 — Final independent audit

- Run all automated tests.
- Compare Python and Excel.
- Perform input sensitivity tests.
- Perform edge-case tests.
- Verify all deliverables.
- Fix every critical defect.
- Produce a final validation report.

# 17. FINAL OUTPUT AND ACCEPTANCE CRITERIA

The project is complete only when all mandatory deliverables are present and tested.

Produce this final folder structure:

NOVA_RENEWAL_RUSH_45K/
- README.md
- 01_Source_Data/
- 02_Calculation_Engine/
- 03_Excel_Capacity_Model/
- 04_Scenario_Analysis/
- 05_Employee_Verification_App/
- 06_Command_Centre_Tracker/
- 07_Executive_Documentation/
- 08_Assumptions/
- 09_Test_Results/
- 10_Submission_Package/

The final README must explain:
- How to open the spreadsheet.
- Where to change inputs.
- How to run the calculation engine.
- How to run automated tests.
- How to launch the employee application.
- How to access final deliverables.
- What remains to be done manually.

## Final audit report

Generate a concise report with:

| Audit category | Required status |
|---|---|
| Source data integrity | PASS / FAIL |
| Baseline calculations | PASS / FAIL |
| Error lifecycle | PASS / FAIL |
| Queue and capacity | PASS / FAIL |
| Insurer date logic | PASS / FAIL |
| Hiring model | PASS / FAIL |
| HR template model | PASS / FAIL |
| Automation model | PASS / FAIL |
| Excel live formulas | PASS / FAIL |
| Python–Excel reconciliation | PASS / FAIL |
| Input sensitivity | PASS / FAIL |
| Edge-case testing | PASS / FAIL |
| Employee tool functionality | PASS / FAIL |
| CSV export | PASS / FAIL |
| Final document completeness | PASS / FAIL |

Never mark a test as PASS without actually executing it.

List unresolved defects separately.

The final result must be a complete, reproducible, editable, cross-validated operational solution.

---

# 18. YOUR FIRST ACTION

Before writing code or generating UI:

1. Inspect the entire uploaded PDF.
2. Extract all requirements and numerical inputs.
3. Create the project folder structure.
4. Prepare the requirement traceability matrix.
5. Design the simulation architecture.
6. Identify all date, rounding, queue and rework edge cases.
7. Explain how Excel will remain dynamically editable while matching the Python engine.
8. Present the proposed implementation plan.

Do not start building the employee application before the operational model is validated.

Do not make final business recommendations before running the scenarios.

**The objective is not to build something that looks finished. The objective is to deliver a solution that is mathematically correct, operationally executable, dynamically editable and capable of surviving independent scrutiny and live changes during the interview.**