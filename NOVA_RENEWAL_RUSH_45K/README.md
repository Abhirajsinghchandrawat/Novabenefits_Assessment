# NOVA — RENEWAL RUSH 45K | COMPLETE END-TO-END SUBMISSION

All 8 phases are complete, cross-validated across Python and live Microsoft Excel 16.0 (`0` integer discrepancies), and passing all automated test suites.

---

## Quick Headline Summary

- **Baseline (No Levers):** `31,710` active e-cards (`70.47%`) | **`13,290` missed lives**
- **Recommended Combined Plan:** **`44,814` active e-cards (`99.59%`)** | **`186` structural missed lives** (`+13,104` lives saved)
  1. **Bulk Automation:** Request **`15 Feb 2027`** $\rightarrow$ build `1–11 Mar` (10 Mon–Sat days) $\rightarrow$ **live `12 Mar 2027`** (`450`/day).
  2. **HR Self-Check Templates:** Send **`15 Feb 2027`** to **`Clients A, B, C, I, W`** (`28,700` lives protected; `2,583` errors avoided).
  3. **Contract Staffing:** Decide **`6 Mar 2027`** to hire **`4` associates** $\rightarrow$ start `11 Mar` (`50%` ramp `11–17 Mar`), **`100%` full speed `18 Mar`** (`₹129,600` total cost = `₹32.31` per incremental life saved; deciding 5 days later on `11 Mar` loses `200` lives).
  4. **Plan B (`186` lives — `91` Client B, `95` Client C):** `100%` already uploaded to insurers by `31 Mar`; proactive named roster shared with HR on `29 Mar` (no unconfirmed cashless promises); closed with insurers by `5 Apr`.

---

## 1. How to Open the Spreadsheet & Where to Change Inputs

1. Open `03_Excel_Capacity_Model/Nova_Renewal_Rush_45K.xlsx` in Microsoft Excel (or upload to Google Sheets).
2. Go to Sheet 1 **`INPUTS`**:
   - **Global parameters** (dates, permanent staff, productivity, Sunday toggle, error/detection rates, TATs): cells **`B5:B19`** (shaded blue).
   - **Intervention levers** (contract count, decision date, ramp/cost, automation toggle & request date): cells **`F5:F17`**.
   - **Dynamic 40-slot Client Schedule** (modify any of the 25 clients, toggle HR templates in col `J`, or add new clients in blank rows `51–65`): **`A26:K65`**.
3. Downstream sheets (**`DAILY_ENGINE`**, **`SCENARIOS`**, **`DECISION_ANALYSIS`**, **`EXECUTIVE_DASHBOARD`**, **`AUDIT_AND_RECONCILIATION`**) recalculate automatically via live formulas. Check **`INPUTS!B2`** or **`AUDIT_AND_RECONCILIATION!B3`** to confirm `ALL 26 CHECKS PASS`.

## 2. How to Run the Python Calculation Engine & Optimiser

```powershell
$env:PYTHONPATH = "NOVA_RENEWAL_RUSH_45K/02_Calculation_Engine"
python NOVA_RENEWAL_RUSH_45K/02_Calculation_Engine/run_engine.py
python NOVA_RENEWAL_RUSH_45K/04_Scenario_Analysis/final_decisions.py
```

## 3. How to Run All Automated Tests (`pytest`, Excel COM & Node)

```powershell
# Python & Cross-System Audit Suite (44 tests)
python -m pytest NOVA_RENEWAL_RUSH_45K/09_Test_Results -v

# Live Microsoft Excel COM Sensitivity & Parity Suite
python NOVA_RENEWAL_RUSH_45K/03_Excel_Capacity_Model/verify_excel_live.py

# Nova Verify Unit Tests
node --test NOVA_RENEWAL_RUSH_45K/05_Employee_Verification_App/src/lib.test.js
```

## 4. How to Launch the Employee Verification App (**Nova Verify**)

- **Zero-install instant launch:** Double-click `05_Employee_Verification_App/dist/index.html` in any mobile or desktop browser (single-file bundled React + Vite + Tailwind app).
- **Dev server (optional):** Inside `05_Employee_Verification_App/`, run `npm install && npm run dev`.

## 5. Final Deliverables Map

- **Submission Master Document (start here — Page 1 has the 5-sentence CEO summary):** `10_Submission_Package/SUBMISSION_PACKAGE_FOR_HARI_SHANKAR.md`
- **Deliverable 1 (5-Sentence CEO Summary):** `07_Executive_Documentation/01_CEO_5_SENTENCE_SUMMARY.md`
- **Deliverable 2 (Live Excel Capacity Model):** `03_Excel_Capacity_Model/Nova_Renewal_Rush_45K.xlsx`
- **Deliverable 3 (3 Decisions, Budget, AI Disagreement & Plan B):** `07_Executive_Documentation/02_PART_C_DECISIONS_BUDGET_AND_PLAN_B.md`
- **Deliverable 4 (Nova Verify Prototype, CSV Export & 1-Pager):** `05_Employee_Verification_App/dist/index.html`, `05_Employee_Verification_App/sample_verified_hr_export.csv`, `07_Executive_Documentation/03_PART_D_NOVA_VERIFY_ONE_PAGER.md`
- **Deliverable 5 (Assumptions Register):** `08_Assumptions/ASSUMPTIONS_REGISTER.md`
- **Deliverable 7 (Optional Pipeline Ageing Command-Centre Tracker):** `06_Command_Centre_Tracker/pipeline_ageing_tracker.html`
- **Live 45-Min Interview Guide & Final Audit Report:** `07_Executive_Documentation/04_LIVE_INTERVIEW_DEMO_GUIDE.md`, `09_Test_Results/FINAL_AUDIT_REPORT.md`

## 6. What Remains to Be Done Manually Before Sending Email

1. Paste your shared AI conversation link(s) into the `[INSERT_SHARED_AI_CHAT_LINK_...]` placeholders in `10_Submission_Package/SUBMISSION_PACKAGE_FOR_HARI_SHANKAR.md`.
2. Attach `Nova_Renewal_Rush_45K.xlsx`, `SUBMISSION_PACKAGE_FOR_HARI_SHANKAR.md` (or exported PDF), `05_Employee_Verification_App/dist/index.html`, `sample_verified_hr_export.csv`, and `pipeline_ageing_tracker.html` in one reply to `hari_shankar@nova-benefits.com`.
