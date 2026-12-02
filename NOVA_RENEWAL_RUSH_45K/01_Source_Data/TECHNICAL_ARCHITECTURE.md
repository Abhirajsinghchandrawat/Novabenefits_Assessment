# TECHNICAL ARCHITECTURE & IMPLEMENTATION PLAN
**Project:** Nova — Renewal Rush 45K | End-to-End Assessment  
**Phase:** Phase 1 (Technical Architecture Design)

---

## 1. Architectural Overview

The Nova Renewal Rush 45K solution comprises four tightly integrated, cross-validated subsystems:

```
┌────────────────────────────────────────────────────────────────────────────┐
│                         01_Source_Data (Single Source)                     │
│        clients_schedule.csv (25 clients, 45,000 lives) + parameters        │
└──────────────────┬──────────────────────────────────────┬──────────────────┘
                   │                                      │
                   ▼                                      ▼
┌─────────────────────────────────────┐  ┌───────────────────────────────────┐
│  02_Calculation_Engine (Python 3.12)│  │ 03_Excel_Capacity_Model (.xlsx)   │
│  • Deterministic Cohort-FIFO Engine │◄─┤ • Pure Live Excel Formulas (No VBA│
│  • Client-level audit ledger        │──►   or static Python value pastes)  │
│  • Critical-date & Plan B analyser  │  │ • Strict Acyclic Forward DAG      │
│  • Scenario & Lever Optimiser       │  │ • 6 Required Dynamic Sheets       │
└──────────────────┬──────────────────┘  └────────────────┬──────────────────┘
                   │       Exact Integer Equality         │
                   └──────────────────┬───────────────────┘
                                      ▼
┌────────────────────────────────────────────────────────────────────────────┐
│            09_Test_Results (Independent Cross-Validation & Audit)          │
│  • pytest unit, reconciliation, date, sensitivity & edge-case tests        │
│  • Headless Microsoft Excel COM (win32com) live input-mutation verifier    │
└─────────────────────────────────────┬──────────────────────────────────────┘
                                      ▼
┌────────────────────────────────────────────────────────────────────────────┐
│  Downstream Deliverables:                                                  │
│  • 04_Scenario_Analysis & 07_Executive_Documentation (5-sentence CEO       │
│    summary, 3 Decisions + Budget + Plan B + AI Disagreement)               │
│  • 05_Employee_Verification_App ("Nova Verify" — React + Vite + Tailwind)  │
│  • 06_Command_Centre_Tracker (Optional Pipeline Ageing Tracker)            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Core Mathematical Model (Identical Across Python & Excel)

### 2.1 Calendar & Capacity Rules
Let calendar dates be indexed $t \in \{0, 1, \dots, T-1\}$ from `Start_Date` ($t = 0$, default `2027-02-15`) through `Policy_Start_Date` ($t = 45$, default `2027-04-01`).

1. **Working-Day Indicator $W(t) \in \{0, 1\}$:**
   - $W(t) = 1$ if $\text{Weekday}(t) \in \{\text{Mon}, \dots, \text{Sat}\}$, or if $\text{Weekday}(t) = \text{Sun}$ and `Sunday_Processing = TRUE`; otherwise $W(t) = 0$.
2. **Bulk Automation Go-Live Indicator $A_{\text{live}}(t) \in \{0, 1\}$:**
   - If automation is enabled with `Request_Date`: let $B_0 = \max(\text{Request\_Date}, \text{2027-03-01})$.
   - Let $w_{\text{build}}(t) = \sum_{\tau : D(\tau) \ge B_0,\, \tau \le t} W_{\text{Mon-Sat}}(\tau)$ count Mon–Sat working days elapsed since $B_0$ inclusive.
   - Automation build consumes `Build_Days = 10` working days ($w_{\text{build}} \in \{1,\dots,10\}$), so automation is **live** ($A_{\text{live}}(t) = 1$) iff $w_{\text{build}}(t) \ge \text{Build\_Days} + 1 = 11$ (earliest go-live: **Friday, 12 March 2027**).
3. **Full Associate Daily Productivity $P(t)$:**
   $$P(t) = \begin{cases} P_{\text{auto}} \text{ (default 450)} & \text{if } A_{\text{live}}(t) = 1 \\ P_{\text{base}} \text{ (default 300)} & \text{otherwise} \end{cases}$$
4. **Permanent & Contract Daily Validation Capacity:**
   - $\text{Cap}_{\text{perm}}(t) = W(t) \times N_{\text{perm}} \times P(t)$.
   - For contract associates ($N_{\text{cont}} \in [0, 10]$ hired on `Decision_Date` with calendar lead time $L_{\text{hire}} = 5$):
     - Earliest eligible calendar date is $C_0 = \text{Decision\_Date} + L_{\text{hire}}$.
     - For any date $D(t)$ with $C_0 \le D(t) \le \text{2027-03-31}$ and $W(t) = 1$, let $k_{\text{work}}(t) \ge 1$ be the count of working days elapsed from $C_0$ up to $t$ inclusive.
     - Productivity multiplier $m(t) = 0.50$ if $1 \le k_{\text{work}}(t) \le 6$, else $1.00$ for $k_{\text{work}}(t) \ge 7$.
     - $\text{Cap}_{\text{cont}}(t) = \lfloor N_{\text{cont}} \times P(t) \times m(t) \rfloor$ (exact integer under standard parameters: `150`, `225`, `300`, or `450` per associate).
     - Contract daily cost $\text{Cost}(t) = ₹1,800 \times N_{\text{cont}}$ on every day $t$ where $C_0 \le D(t) \le \text{2027-03-31}$ and $W(t) = 1$.
   - Total validation capacity: $\text{Cap}(t) = \text{Cap}_{\text{perm}}(t) + \text{Cap}_{\text{cont}}(t)$.

---

### 2.2 Client Cohort Allocation & Two-Stage Zero-Drift Integer Rounding
For each client $c \in \{1, \dots, M\}$ with lives $N_c \ge 0$, arrival date $A_c$, HR template selection flag, and template dispatch date $S_c$:
1. **HR Template Eligibility:**
   $$\text{Eligible}_c = (\text{Selected}_c = \text{Yes}) \land (S_c \ge \text{Start\_Date}) \land (A_c - S_c \ge 7)$$
   (In addition, global audit validation checks $\sum_c \mathbb{I}(\text{Selected}_c = \text{Yes}) \le 5$.)
2. **Effective Client Error Rate $e_c$:**
   $$e_c = \begin{cases} e_{\text{template}} \text{ (default 6\%)} & \text{if } \text{Eligible}_c \\ e_{\text{initial}} \text{ (default 15\%)} & \text{otherwise} \end{cases}$$
3. **Exact Batch Integer Split (at Client Cohort Level):**
   - $E_c = \text{ROUND}(N_c \cdot e_c,\; 0)$ (total erroneous records in Client $c$)
   - $K_c = \text{ROUND}(E_c \cdot d,\; 0)$ (caught errors, Cohort 2, where $d$ is `Error_Detection_Rate`, default `80%`)
   - $M_c = E_c - K_c$ (missed errors, Cohort 3)
   - $G_c = N_c - E_c$ (initially clean records, Cohort 1)
   - **Exact Conservation:** $G_c + K_c + M_c = N_c$ for every client $c$.

4. **Multi-Day Partial Validation Slice Allocation (Two-Stage `QUOTIENT` Rule):**
   When a client cohort of size $N_c$ is validated across multiple days and cumulative validated records from Client $c$ advance from $u_{t-1}$ to $u_t$ ($0 \le u_{t-1} \le u_t \le N_c$):
   - Cumulative total errors validated up to day $t$ (for $N_c > 0$):
     $$E_{\text{cum}}(u_t) = \left\lfloor \frac{2 E_c u_t + N_c}{2 N_c} \right\rfloor = \text{QUOTIENT}(2 E_c u_t + N_c,\; 2 N_c)$$
   - Cumulative caught errors validated up to day $t$ (for $E_c > 0$, else $0$):
     $$K_{\text{cum}}(u_t) = \left\lfloor \frac{2 K_c E_{\text{cum}}(u_t) + E_c}{2 E_c} \right\rfloor = \text{QUOTIENT}(2 K_c E_{\text{cum}}(u_t) + E_c,\; 2 E_c)$$
   - Daily increments on day $t$:
     - $\Delta u_t = u_t - u_{t-1}$
     - $\Delta E_t = E_{\text{cum}}(u_t) - E_{\text{cum}}(u_{t-1}) \in [0, \Delta u_t]$
     - $\Delta \text{Caught}_t = K_{\text{cum}}(u_t) - K_{\text{cum}}(u_{t-1}) \in [0, \Delta E_t]$
     - $\Delta \text{Missed}_t = \Delta E_t - \Delta \text{Caught}_t \ge 0$
     - $\Delta \text{Clean}_t = \Delta u_t - \Delta E_t \ge 0$
   - **Why this rule is mathematically airtight:**
     1. Uses pure integer division (`//` in Python, `QUOTIENT` in Excel).
     2. At $u_t = N_c$, the quotient numerator/denominator ratio is $E_c + 0.5$ (0.5 away from any integer boundary, eliminating IEEE-754 floating-point precision drift in Excel).
     3. Guarantees non-negative integers on every day ($\Delta \text{Clean}_t, \Delta \text{Caught}_t, \Delta \text{Missed}_t \ge 0$) and exact sum reconciliation ($\sum_t \Delta \text{Clean}_t = G_c$, $\sum_t \Delta \text{Caught}_t = K_c$, $\sum_t \Delta \text{Missed}_t = M_c$).

---

### 2.3 Exact FIFO Interval-Overlap Queue & Rework Loops

To keep Python and Excel **100% identical** without VBA macros or circular references, we represent the single FIFO validation queue via **Cumulative Queue Position Intervals**:

1. **Daily Rework Returns Entering Queue on Day $t$:**
   - Caught errors validated on day $t - \text{TAT}_{\text{HR}}$ (default $t - 3$) return corrected on day $t$: $R_{\text{caught}}(t)$.
   - Missed errors validated & uploaded on day $t - \text{TAT}_{\text{Endorse}} - \text{TAT}_{\text{HR}}$ (default $t - 7$, having been rejected on day $t - 3$) return corrected on day $t$: $R_{\text{missed}}(t)$.
   - Total returning corrected records on day $t$: $R(t) = R_{\text{caught}}(t) + R_{\text{missed}}(t)$ (100% clean on re-validation per `ASM-03`).
   - Because $\text{TAT}_{\text{HR}} \ge 1$ and $\text{TAT}_{\text{Endorse}} \ge 1$, $R(t)$ depends **strictly on days $\tau < t$**.

2. **Cumulative Queue Positions on Day $t$:**
   - Let $A_{\text{cum}}(t-1)$ be total records that entered the validation queue through day $t-1$ ($A_{\text{cum}}(-1) = 0$).
   - **Priority 1 on day $t$ (Returning HR Corrections):** Occupies cumulative interval
     $$I_{\text{rework}}(t) = \big[\, A_{\text{cum}}(t-1),\; A_{\text{cum}}(t-1) + R(t) \,\big]$$
     (Further traceable by originating client $c$ in Python and client-level Plan B tables.)
   - **Priority 2 on day $t$ (New Client Arrivals):** Each client $c$ with $A_c = D(t)$ (in Client Schedule row order) occupies a contiguous sub-interval inside
     $$\big[\, A_{\text{cum}}(t-1) + R(t),\; A_{\text{cum}}(t) \,\big]$$
     where $A_{\text{cum}}(t) = A_{\text{cum}}(t-1) + R(t) + \sum_{c: A_c = D(t)} N_c$.

3. **Cumulative Validation Service Window on Day $t$:**
   - Opening backlog on day $t$: $B_{\text{open}}(t) = A_{\text{cum}}(t-1) - V_{\text{cum}}(t-1)$.
   - Total available for validation on day $t$: $\text{Avail}(t) = B_{\text{open}}(t) + R(t) + \text{New}(t) = A_{\text{cum}}(t) - V_{\text{cum}}(t-1)$.
   - Total records actually validated on day $t$: $V(t) = \min\big(\text{Cap}(t),\; \text{Avail}(t)\big)$.
   - Cumulative validated through day $t$: $V_{\text{cum}}(t) = V_{\text{cum}}(t-1) + V(t)$.
   - Closing backlog carried forward: $B_{\text{close}}(t) = A_{\text{cum}}(t) - V_{\text{cum}}(t) = \text{Avail}(t) - V(t)$.
   - **Exact Slice Validated from Any Queue Interval $[S_{\text{start}}, S_{\text{end}}]$ on Day $t$:**
     $$\Delta u_t = \max\!\Big(0,\; \min\big(S_{\text{end}}, V_{\text{cum}}(t)\big) - \max\big(S_{\text{start}}, V_{\text{cum}}(t-1)\big)\Big)$$

4. **Downstream Insurer Pipeline (Calendar-Day Arithmetic Including Sundays):**
   - Clean uploads on day $t$: $U_{\text{clean}}(t) = V_{\text{rework}}(t) + V_{\text{new,clean}}(t)$.
   - Missed-error uploads on day $t$: $U_{\text{missed}}(t) = V_{\text{new,missed}}(t)$.
   - Total insurer uploads on day $t$: $U_{\text{total}}(t) = U_{\text{clean}}(t) + U_{\text{missed}}(t)$.
   - Successful insurer endorsements on day $t$: $\text{Endorsed}(t) = U_{\text{clean}}(t - \text{TAT}_{\text{Endorse}})$.
   - Insurer rejections on day $t$: $\text{Rejected}(t) = U_{\text{missed}}(t - \text{TAT}_{\text{Endorse}})$.
   - Records awaiting endorsement at end of day $t$: $\sum_{\tau = \max(0, t - \text{TAT}_{\text{Endorse}} + 1)}^{t} U_{\text{total}}(\tau)$.
   - Successful e-cards generated on day $t$: $\text{Ecard}(t) = \text{Endorsed}(t - \text{TAT}_{\text{Ecard}}) = U_{\text{clean}}(t - \text{TAT}_{\text{Endorse}} - \text{TAT}_{\text{Ecard}})$.
   - Records awaiting e-card generation at end of day $t$: $\sum_{\tau = \max(0, t - \text{TAT}_{\text{Ecard}} + 1)}^{t} \text{Endorsed}(\tau)$.
   - Cumulative active e-cards through day $t$: $\text{Ecard}_{\text{cum}}(t) = \sum_{\tau=0}^{t} \text{Ecard}(\tau)$.
   - Remaining unresolved lives at end of day $t$: $\text{Total\_Portfolio\_Lives} - \text{Ecard}_{\text{cum}}(t)$.

---

## 3. Dynamic Excel Architecture (`Nova_Renewal_Rush_45K.xlsx`)

### 3.1 Why Excel Never Diverges or Breaks on Live Edits
1. **Zero Circular References (Strict Forward DAG):**
   - In `DAILY_ENGINE`, row $t$ (`Date(t)`) computes `Returned_Corrections(t)` by referencing **only prior rows `$2:(row-1)` strictly above row $t$** via `SUMIFS`.
   - Client arrival intervals on row $t$ reference only `INPUTS` client rows (up to 50 dynamic client slots so evaluators can insert/append additional clients without breaking formulas) and `A_cum(t-1)` + `Returned_Corrections(t)` on row $t$.
   - Helper columns to the right of the 20 primary daily columns track cumulative validated progress $u_t$ for each client slot and daily rework slot using standard Excel 2016+ functions (`MIN`, `MAX`, `IF`, `AND`, `SUMIFS`, `QUOTIENT`, `ROUND`, `WEEKDAY`), ensuring compatibility across all desktop Excel installations and Google Sheets.
2. **Six Required Sheets (`MASTER_Instruction.md` §6):**
   - **`INPUTS`:** Single structured control panel containing all global operational parameters, lever controls, validation status banner, and the 50-slot dynamic Client Schedule (pre-populated with the 25 source clients).
   - **`DAILY_ENGINE`:** Clean 46-row daily operational schedule (`15 Feb 2027` – `1 Apr 2027`) displaying all 20 required daily metrics upfront, backed by the live right-hand cohort FIFO ledger.
   - **`SCENARIOS`:** Live formula-driven comparison of all 8 required scenarios (`Baseline`, `Hiring Only`, `HR Template Only`, `Automation Only`, `Hiring + Template`, `Hiring + Automation`, `Template + Automation`, `Combined Strategy`) computed by a compact multi-scenario formula engine block using identical rules—so changing any underlying global parameter or client row updates all 8 scenarios automatically!
   - **`DECISION_ANALYSIS`:** Live decision tables for Contract Hiring (including the mandatory `+5 calendar day` hiring-delay comparison), HR Validation Template client evaluation, Bulk Automation go-live & marginal value, and Cost per Additional Life Saved.
   - **`EXECUTIVE_DASHBOARD`:** Clean KPI summary cards, bottleneck breakdown, daily capacity utilisation view, and scenario comparison table.
   - **`AUDIT_AND_RECONCILIATION`:** Automated `PASS / FAIL` checks for portfolio totals (`25` clients, `45,000` lives), daily queue balance (`Opening + Arrivals + Returns = Validated + Closing`), cohort rounding conservation, pipeline conservation (`E-carded + Pending Validation + Pending HR + Pending Endorsement + Pending E-card = 45,000`), lever cap checks (`<=10` contractors, `<=5` templates, `>=7d` dispatch lead time), and zero formula error check.

---

## 4. Python Engine Module Design (`02_Calculation_Engine/`)

```
NOVA_RENEWAL_RUSH_45K/02_Calculation_Engine/
├── __init__.py
├── schemas.py          # Dataclasses & input validators (ClientRow, ModelConfig, ValidationReport)
├── rounding.py         # Two-stage QUOTIENT integer quota allocator & reconciliation assertions
├── calendar_logic.py   # Working-day rules, contractor ramp-up & billing schedule, automation build schedule
├── simulator.py        # Deterministic day-by-day Cohort-FIFO engine + client-level audit trail
├── critical_dates.py   # Theoretical vs. queue-adjusted last safe arrival/upload dates per cohort
└── plan_b.py           # Exact client-by-client decomposition of unresolved lives on 1 April into 5 states
```

---

## 5. Edge-Case & Audit Matrix (Phase 2, 3, and 8 Verification)

| Category | Specific Edge Cases Engineered & Tested |
|---|---|
| **Calendar & TAT Boundaries** | Saturday client arrivals (`27 Feb`, `6 Mar`, `13 Mar`, `20 Mar`); Sunday HR returns waiting until Monday; Sunday insurer endorsements & Sunday e-card generation; `27 Mar` upload (makes `1 Apr`) vs. `28 Mar` upload (misses `1 Apr`). |
| **Staffing & Automation** | Hiring decision whose `+5d` lands on a Sunday (productive start shifts to Monday; 6 working-day ramp-up starts Monday; billing starts Monday); `+5d` delayed hiring comparison; automation requested before `1 Mar` vs. on `1 Mar` vs. after `1 Mar` vs. on a Sunday; `50%` contractor ramp-up overlapping `450`/day automation (`225`/day). |
| **HR Template Rules** | Week-1 clients (`15–19 Feb`) blocked by `7`-day rule when `Start_Date = 15 Feb`; template dispatched $<7$ days before arrival rejected from `6%` benefit; $>5$ templates flagged as invalid. |
| **Rounding & Conservation** | Odd client sizes (`450`, `550`, `650`, `750`, `850`, `950`, `1,050`, `1,150`), multi-day split validation of single clients, `0%` and `100%` error rates (`Total_Errors = 0` division-by-zero guard), `0%` and `100%` detection rates. |
| **Invalid Inputs** | Negative lives, duplicate client IDs, empty client schedule, zero associate productivity, invalid insurer names, out-of-range percentages—all surface explicit validation errors rather than silent corruption. |
| **Live Workbook Verification** | Headless Microsoft Excel COM (`win32com.client`) opens `Nova_Renewal_Rush_45K.xlsx`, verifies formulas exist in every calculated cell, checks zero `#REF!`/`#VALUE!`/`#NAME?`/`#DIV/0!`, mutates all 11+ sensitivity test inputs live, triggers `CalculateFullRebuild()`, asserts 100% integer match with Python, and restores baseline values. |

---

## 6. Phase-by-Phase Execution Roadmap

| Phase | Scope | Gate Status |
|---|---|---|
| **Phase 1** | Requirement extraction, source-data verification, conflict/ambiguity flags, assumptions register, RTM, technical architecture & folder structure. | **Completed — Awaiting User Review & Approval** |
| **Phase 2** | Build & test core Python simulation engine (`02_Calculation_Engine/`): daily metrics, 3 cohorts, FIFO queue, critical dates, baseline & sensitivity `pytest` suite. | Pending Phase 1 approval |
| **Phase 3** | Build & verify dynamic Excel workbook (`Nova_Renewal_Rush_45K.xlsx`): all 6 live-formula tabs + automated Python-vs-Excel COM parity verification. | Pending Phase 2 approval |
| **Phase 4** | Decision optimisation & Plan B (`04_Scenario_Analysis/`): exhaustive optimisation of Contract Hiring (+5d delay test), HR Templates (all eligible subsets), Bulk Automation, Combined Strategy, Budget analysis, and 5-segment client-level Plan B. | Pending Phase 3 approval |
| **Phase 5** | Build & test **Nova Verify** mobile-first employee self-verification web app (`05_Employee_Verification_App/` — React + Vite + Tailwind CSS + clean HR CSV export). | Pending Phase 4 approval |
| **Phase 6** | Build & validate optional **Pipeline Ageing Tracker** (`06_Command_Centre_Tracker/`). | Pending Phase 5 approval |
| **Phase 7** | Author executive deliverables (`07_Executive_Documentation/` & `10_Submission_Package/`): exact 5-sentence CEO summary, Part C report (`<=3` pages) incl. AI disagreement, Part D 1-page product impact note, Assumptions sheet, AI link placeholders, live demo guide. | Pending Phase 6 approval |
| **Phase 8** | Final independent audit (`09_Test_Results/` & `README.md`): full cross-system reconciliation, 11+ sensitivity tests, 14+ edge-case tests, adversarial audit challenge, and 15-item Final Audit Report. | Pending Phase 7 approval |
