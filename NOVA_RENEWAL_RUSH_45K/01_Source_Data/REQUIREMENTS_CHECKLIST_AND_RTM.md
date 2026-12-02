# REQUIREMENT CHECKLIST & REQUIREMENT TRACEABILITY MATRIX (RTM)
**Project:** Nova — Renewal Rush 45K | End-to-End Assessment  
**Phase:** Phase 1 (Requirement Extraction & Verification)  
**Primary Sources:** `Founder_s_Office_Assignment.pdf` (8 pages) & `MASTER_Instruction.md` (18 sections)

---

## 1. Complete Extracted Numerical Inputs & Operating Rules Checklist

### 1.1 Portfolio & Calendar Facts
- [x] **Start date ("Today"):** Monday, 15 February 2027 (`2027-02-15`).
- [x] **Policy start / target e-card deadline:** Thursday, 1 April 2027 (`2027-04-01`, inclusive).
- [x] **Simulation horizon:** 46 calendar days (`15 Feb 2027` through `1 Apr 2027` inclusive; extendable post-1-Apr in Python for Plan B closure tracking).
- [x] **Client count:** Exactly 25 corporate clients (`Client A` through `Client Y`).
- [x] **Total lives:** Exactly `45,000` employees and dependents (`18,000` across Clients D–Y arriving `15 Feb – 13 Mar`; `27,000` across Clients A [`12,000`, `18 Mar`], B [`9,000`, `20 Mar`], C [`6,000`, `22 Mar`]).
- [x] **Insurers:** 4 insurers (`Insurer 1`: 6 clients / 13,850 lives; `Insurer 2`: 6 clients / 21,050 lives; `Insurer 3`: 7 clients / 5,600 lives; `Insurer 4`: 6 clients / 4,500 lives).
- [x] **Commercial stake:** Clients A, B, and C represent ~`₹1.2 crore` (`₹12,000,000`) in annual brokerage.

### 1.2 Baseline Operations, Data Quality & Insurer TAT Rules
- [x] **Permanent associates:** `6` associates.
- [x] **Base productivity:** `300` records validated and uploaded per associate per working day (`1,800` records/day baseline capacity).
- [x] **Ops working days:** Monday to Saturday (`Sunday` = `0` capacity by default; editable toggle).
- [x] **Same-day upload rule:** Clean/unflagged records validated on day $t$ are uploaded to the insurer on day $t$; unvalidated records carry over to the next working day.
- [x] **Queue discipline:** First-In, First-Out (`FIFO`) unless explicitly changed and justified.
- [x] **Initial error rate:** `15%` of arriving client records contain errors.
- [x] **Ops validation catch rate:** `80%` of erroneous records (`12%` of total = caught; `3%` of total = missed).
- [x] **Caught error path (Cohort 2):** Not uploaded; returned to client HR; returns corrected `+3` calendar days later; re-enters validation queue and must be validated again before upload.
- [x] **Missed error path (Cohort 3):** Uploaded on validation day; rejected by insurer on endorsement date (`+4` calendar days after upload); sent to client HR; returns corrected `+3` calendar days after rejection (`+7` calendar days after initial upload); re-enters validation queue and must be validated and uploaded again.
- [x] **Insurer endorsement TAT:** `4` calendar days after upload (includes Sundays).
- [x] **E-card generation TAT:** `1` calendar day after endorsement (includes Sundays; total `5` calendar days after clean upload).

### 1.3 Operational Levers & Constraints
- [x] **Lever 1 — Contract Associates:**
  - Max hiring limit: `10` associates (training capacity cap).
  - Lead time to productive start: `5` calendar days after hiring decision date (if Sunday, first productive working day is Monday).
  - Ramp-up: `50%` productivity for their first `6` working days, then `100%` thereafter.
  - Billing rate: `₹1,800` per associate per working day from first productive working day through `31 March 2027`.
- [x] **Lever 2 — HR Validation Template:**
  - Max client limit: `5` clients total (KAM bandwidth cap).
  - Dispatch deadline: Sent at least `7` calendar days before the client's scheduled data arrival date (`dispatch_date >= 15 Feb 2027` and `arrival_date - dispatch_date >= 7`).
  - Effect: Reduces eligible client's initial error rate from `15%` to `6%` (at `80%` detection: `94.0%` clean, `4.8%` caught, `1.2%` missed).
- [x] **Lever 3 — Bulk Validation Automation:**
  - Request date: Any date $\ge$ `15 Feb 2027`.
  - Build start date: `MAX(request_date, 1 Mar 2027)`.
  - Build duration: `10` working days (`Mon–Sat`).
  - Effect once live (from 11th working day onward, i.e., `Fri 12 Mar 2027` at earliest): Full associate productivity increases from `300` to `450` records per working day for both permanent and contract associates (`50%` ramp-up contractors process `225`/day).

---

## 2. Requirement Traceability Matrix (RTM)

| Req ID | Source Reference | Requirement Summary | Target Phase | Implementation Deliverable / Module | Verification / Audit Test |
|---|---|---|---|---|---|
| **RTM-01** | PDF p. 1–3; Master §3 | Load and validate 25 clients totaling 45,000 lives across Insurers 1–4 with 2027 arrival dates; keep schedule 100% editable. | Phase 1, 2, 3 | `01_Source_Data/clients_schedule.csv`, `02_Calculation_Engine/schemas.py`, Excel `INPUTS` | `test_phase1_verification.py`; Phase 2/8 schema & dynamic client row tests |
| **RTM-02** | PDF p. 3–4; Master §4, §5A | Compute all 20 daily operational metrics from `15 Feb` to `1 Apr 2027` dynamically from editable inputs. | Phase 2, 3 | `02_Calculation_Engine/simulator.py`, Excel `DAILY_ENGINE` | `test_daily_metrics.py`; Python-vs-Excel exact integer equality check |
| **RTM-03** | PDF p. 3–4; Master §5B | Track 3 distinct cohorts (Clean 85%, Caught 12%, Missed 3%; or 94% / 4.8% / 1.2% with HR template) without counting uploads or rejections as endorsed/e-carded and without double-counting reworked lives. | Phase 2, 3 | `02_Calculation_Engine/cohorts.py`, Excel `DAILY_ENGINE` & `AUDIT_AND_RECONCILIATION` | `test_error_lifecycle.py`; cohort conservation & zero double-count assertions |
| **RTM-04** | PDF p. 3; Master §5C | Enforce strict FIFO validation queue ordering, zero look-ahead before arrival/return date, carryover of unvalidated backlog, and preservation of original client identity. | Phase 2, 3 | `02_Calculation_Engine/queue_engine.py`, Excel `DAILY_ENGINE` interval-overlap DAG | `test_fifo_and_causality.py`; client-identity audit trail check |
| **RTM-05** | PDF p. 5; Master §5D, §7 | Calculate last safe upload date (`27 Mar`) and last safe arrival/return dates for clean, caught-error, missed-error, and returning records incorporating actual queue delays. | Phase 2, 4 | `02_Calculation_Engine/critical_dates.py`, Excel `DECISION_ANALYSIS` | `test_critical_dates.py` (`27 Mar` vs `28 Mar` boundary & queue-adjusted cutoffs) |
| **RTM-06** | Master §5E, §14B | Enforce integer whole-life processing with deterministic zero-drift rounding and daily/total conservation (`Opening + New + Returns = Validated + Closing`; `E-carded + Unresolved = 45,000`). | Phase 2, 3, 8 | `02_Calculation_Engine/rounding.py`, Excel `AUDIT_AND_RECONCILIATION` | `test_reconciliation_and_rounding.py` across all scenarios & odd inputs |
| **RTM-07** | PDF p. 5, 8; Master §6, §15 | Build `Nova_Renewal_Rush_45K.xlsx` with 6 required sheets (`INPUTS`, `DAILY_ENGINE`, `SCENARIOS`, `DECISION_ANALYSIS`, `EXECUTIVE_DASHBOARD`, `AUDIT_AND_RECONCILIATION`), 100% live Excel formulas, zero static pasted outputs, surviving live interview edits. | Phase 3, 8 | `03_Excel_Capacity_Model/Nova_Renewal_Rush_45K.xlsx` | Headless Excel COM live recalculation test (`win32com`) + zero formula error check |
| **RTM-08** | Master §6 (Sheet 3), §8 | Model all 8 canonical lever scenarios (`Baseline`, `Hiring`, `Template`, `Automation`, pairwise combinations, `Combined`) under identical simulation logic. | Phase 3, 4 | `04_Scenario_Analysis/`, Excel `SCENARIOS` | Cross-scenario Python vs. Excel exact match test |
| **RTM-09** | PDF p. 6–7; Master §8, §9 | Optimise Decision 1 (0–10 contractors, exact decision date, ramp-up dates, cost `₹1,800/working day` through `31 Mar`, cost/life saved, and `+5 calendar day` decision delay comparison) + commercial context of `₹1.2 Cr` brokerage. | Phase 4 | `04_Scenario_Analysis/optimiser.py`, Excel `DECISION_ANALYSIS`, `07_Executive_Documentation/` | `test_hiring_and_budget.py` (including Sunday start & +5d delay) |
| **RTM-10** | PDF p. 6; Master §8 | Optimise Decision 2 (evaluate all 25 clients, enforce `<=5` cap and `>=7` calendar day lead time from `15 Feb`, select optimal eligible set with dispatch dates, errors avoided, and marginal lives saved). | Phase 4 | `04_Scenario_Analysis/optimiser.py`, Excel `DECISION_ANALYSIS` | `test_hr_template_optimisation.py` (7-day eligibility enforcement) |
| **RTM-11** | PDF p. 6; Master §8 | Optimise Decision 3 (automation request date, `>= 1 Mar` build start, 10 Mon–Sat build schedule, go-live date, incremental lives saved vs. hiring and vs. hiring + automation). | Phase 4 | `04_Scenario_Analysis/optimiser.py`, Excel `DECISION_ANALYSIS` | `test_automation_schedule.py` |
| **RTM-12** | PDF p. 6; Master §10 | Create operational Plan B for missed lives segmented into 5 states (awaiting HR correction, validation, endorsement, e-card, insurer-rejected) with client breakdown, named owners, escalation dates, HR comms, insurer follow-up, and no false cashless promises. | Phase 4, 7 | `04_Scenario_Analysis/plan_b.py`, `07_Executive_Documentation/` | Reconciliation of 5 Plan B segments to exact missed-lives count (`45,000 - Ecarded`) |
| **RTM-13** | PDF p. 7; Flag CF-02 | Document one concrete AI recommendation rejected and why ("Where you disagreed with AI"). | Phase 7 | `07_Executive_Documentation/` (Part C document) | Deliverable completeness review |
| **RTM-14** | PDF p. 7; Master §11 | Build working mobile-first **Nova Verify** prototype (React, Vite, Tailwind CSS) with dummy data, DOB/detail verification, dependent CRUD, field validation, aggregate social proof, privacy guardrails, clean HR CSV export, and <=1-page product impact note. | Phase 5, 7 | `05_Employee_Verification_App/`, `07_Executive_Documentation/` | Automated build/unit/CSV-export validation + UI workflow test |
| **RTM-15** | PDF p. 6; Master §12 | *(After Parts A, C, D)* Build optional **Pipeline Ageing Tracker** (+10 bonus) with 1-line selection rationale, 5–8 metrics, data sources, Green/Amber/Red thresholds, triggered actions, owners, and review cadence. | Phase 6 | `06_Command_Centre_Tracker/` | Metric link verification against validated model outputs |
| **RTM-16** | PDF p. 5, 7–8; Master §13 | Produce exact 5-sentence CEO summary (page 1, written last, zero jargon), Part C report (`<=3` pages / `<=6` slides), explicit Assumptions list, AI chat link placeholders, and single-email package for `hari_shankar@nova-benefits.com`. | Phase 7 | `07_Executive_Documentation/`, `08_Assumptions/`, `10_Submission_Package/` | Automated sentence-count, page-limit, and deliverable-presence audit |
| **RTM-17** | Master §14, §15, §17 | Execute independent cross-validation (Python vs. Excel vs. Dashboard vs. Report), 11+ input sensitivity cases, 14+ edge cases, live interview demo guide, `README.md`, and 15-category PASS/FAIL Final Audit Report. | Phase 8 | `09_Test_Results/`, `README.md` | Full `pytest` + Excel COM suite (`0` critical failures) |
