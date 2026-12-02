# SUBMISSION PACKAGE — FOUNDER'S OFFICE ASSIGNMENT: RENEWAL RUSH 45K
**To:** `hari_shankar@nova-benefits.com`  
**Subject:** Renewal Rush 45K — Submission | Capacity Model, Dated Plan, Plan B & Nova Verify Prototype

---

## PAGE 1 — MANDATORY 5-SENTENCE SUMMARY FOR THE CEO

Twenty-seven thousand of our 45,000 renewal lives from Clients A, B and C arrive between 18 March and 22 March, leaving only nine working days before the 27 March insurer upload cutoff while our current team can check only 16,200 records in that window. Without action, 13,290 employees and family members will have no active health card on 1 April, putting ₹1.2 crore of annual brokerage from Clients A, B and C at risk, whereas our plan covers 44,814 lives (99.59%). On 15 February we request the bulk validation script (live 12 March) and send self-check templates to Clients A, B, C, I and W, and on 6 March we decide to hire 4 contract associates who start on 11 March and hit full speed on 18 March. Even with all three levers, 186 corrected records from Clients B (91) and C (95) return after the 27 March cutoff and will miss 1 April, so we upload all 186 by 31 March, share a named exception list with both HR teams on 29 March without promising unconfirmed cashless access, and fast-track insurer endorsement by 5 April. I need your approval today for ₹129,600 in contract staffing and your sign-off to lock ten working days of product engineering starting 1 March.

---

## DELIVERABLE INDEX & ATTACHMENTS

1. **5-Sentence CEO Summary (Standalone):** [01_CEO_5_SENTENCE_SUMMARY.md](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/07_Executive_Documentation/01_CEO_5_SENTENCE_SUMMARY.md)
2. **Capacity Model (Part A — Live Excel Formulas, 6 Sheets, 40 Dynamic Client Slots):** [Nova_Renewal_Rush_45K.xlsx](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/03_Excel_Capacity_Model/Nova_Renewal_Rush_45K.xlsx)
3. **Decisions, Budget, AI Disagreement & Plan B (Part C — <=3 Pages):** [02_PART_C_DECISIONS_BUDGET_AND_PLAN_B.md](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/07_Executive_Documentation/02_PART_C_DECISIONS_BUDGET_AND_PLAN_B.md)
4. **Employee Self-Verification Prototype — Nova Verify (Part D):**
   - Standalone working web app (opens directly in mobile/desktop browser): [dist/index.html](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/05_Employee_Verification_App/dist/index.html)
   - Clean HR CSV export demonstration: [sample_verified_hr_export.csv](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/05_Employee_Verification_App/sample_verified_hr_export.csv)
   - One-page product explanation: [03_PART_D_NOVA_VERIFY_ONE_PAGER.md](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/07_Executive_Documentation/03_PART_D_NOVA_VERIFY_ONE_PAGER.md)
5. **Assumptions Register (Explicit Short List Below + Full Register):** [ASSUMPTIONS_REGISTER.md](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/08_Assumptions/ASSUMPTIONS_REGISTER.md)
6. **Optional Bonus Tracker (Part B — Pipeline Ageing Tracker):** [pipeline_ageing_tracker.html](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/06_Command_Centre_Tracker/pipeline_ageing_tracker.html) & [pipeline_ageing_snapshots.csv](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/06_Command_Centre_Tracker/pipeline_ageing_snapshots.csv)

---

## EXPLICIT ASSUMPTIONS LIST (DELIVERABLE 5)

1. **1 April deadline is inclusive (`e_card_date <= 2027-04-01`):** Clean uploads on `Sat 27 Mar` endorse after `+4` calendar days (`Wed 31 Mar`) and generate an active e-card after `+1` calendar day (`Thu 1 Apr`), counting as active on Day 1.
2. **Earliest decision/dispatch date is `Mon 15 Feb 2027` ("today"):** Under the 7-calendar-day HR template rule, Clients D–H (`15–19 Feb`) are ineligible; Client I (`22 Feb`) is the earliest eligible client.
3. **Second-pass rework is clean (`0%` error on re-validation):** Corrected records returning from HR (`+3d` after catch, or `+4d` insurer rejection `+ 3d` HR = `+7d` after missed upload) still consume full validation queue capacity on return, pass cleanly on their second pass, and upload the same day.
4. **Detection rate (`80%`) applies uniformly to `6%` HR-template clients:** Eligible HR-template clients split into `94.0%` clean, `4.8%` caught errors, and `1.2%` missed errors.
5. **Deterministic FIFO same-day ordering:** Carryover backlog (oldest entry date first, including Sunday HR returns) $\rightarrow$ same-day returning HR corrections $\rightarrow$ same-day new client arrivals (in Client Schedule row order).
6. **Whole-life zero-drift integer rounding:** Client errors = `ROUND(Lives × Error_Rate, 0)`, caught = `ROUND(Errors × Detection_Rate, 0)`, missed = `Errors - Caught`; multi-day partial batch validations allocate via integer `QUOTIENT` so `Clean + Caught + Missed = Validated` every day with zero lost or created lives.
7. **Contract staffing schedule & billing:** If `Decision_Date + 5` calendar days falls on a Sunday, Productive Working Day 1 is Monday; `50%` productivity applies for the first `6` working days (`150/day` pre-automation; `225/day` post-automation), then `100%` (`300` or `450/day`), billed at `₹1,800`/working day from first productive working day through `31 March 2027`.
8. **Bulk automation 10-working-day build:** Build starts `MAX(Request_Date, 1 Mar 2027)`, runs `10` full Mon–Sat working days (`1–11 Mar`), and goes live on the `11th` working day (**`Fri 12 Mar 2027`** at earliest).
9. **Hiring headcount stopping rule:** Add contract associates while each extra associate saves `>= 100` lives (stopping at `4` associates on `6 Mar`; the `5th` adds only `40` lives at `₹810/life`).

---

## AI CHAT LINKS (DELIVERABLE 6 — MANDATORY BEFORE EMAILING)

> **Action required by candidate before sending email:** Replace the placeholders below with your actual shared AI conversation URLs (do not delete this section; submissions without AI chat links are not evaluated).

- **Part A & Part C (Capacity Model, Scenario Optimisation, Decisions & Plan B):** `[INSERT_SHARED_AI_CHAT_LINK_FOR_PARTS_A_AND_C_HERE]`
- **Part D (Nova Verify Employee Self-Verification Prototype):** `[INSERT_SHARED_AI_CHAT_LINK_FOR_PART_D_HERE]`
- **Part B (Optional Pipeline Ageing Command-Centre Tracker):** `[INSERT_SHARED_AI_CHAT_LINK_FOR_PART_B_HERE]` *(if separate thread used; otherwise note single end-to-end thread link above)*
