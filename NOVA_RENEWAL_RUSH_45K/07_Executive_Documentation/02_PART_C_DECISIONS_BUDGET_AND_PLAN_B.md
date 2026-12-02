# PART A & PART C — OPERATIONAL ANSWERS, THREE DATED DECISIONS, BUDGET & PLAN B

---

## 1. Part A — Baseline Diagnosis & Critical Dates

- **Baseline (no levers):** **`13,290` lives miss 1 April** (`31,710 / 45,000` active e-cards = **`70.47%`**). Clients D–Y (`18,000` lives arriving `15 Feb – 13 Mar`) achieve `100%` coverage, whereas Clients A (`1,800` missed), B (`5,490` missed), and C (`6,000` missed) suffer all `13,290` misses.
- **Primary bottleneck:** **Ops validation throughput during the `18–27 March` surge.** Clients A, B, and C drop `27,000` lives in 5 calendar days (`18–22 Mar`), leaving only `9` Mon–Sat working days (`16,200` validation slots at `1,800/day`) before the insurer upload cutoff. In addition, Client A's `1,440` caught errors return `21–28 Mar` *behind* Client B (`9,000` on `20 Mar`) and Client C (`6,000` on `22 Mar`) in the FIFO queue.
- **Last safe dates for a 1 April e-card (`4d` endorsement + `1d` e-card calendar TAT):**

| Pathway | Theoretical (Zero Queue) | Baseline Operational (Queue-Adjusted) | Combined Plan Operational | Why |
|---|---|---|---|---|
| **Last safe insurer upload** | **Sat 27 Mar 2027** | **Sat 27 Mar 2027** | **Sat 27 Mar 2027** | `27 Mar + 4d endorse (31 Mar) + 1d e-card = Thu 1 Apr`. |
| **Initially clean arrival (Cohort 1)** | Sat 27 Mar | Sat 20 Mar (partial) / Fri 19 Mar (full) | Sat 27 Mar | Combined plan clears validation queue before `27 Mar`. |
| **Caught error arrival (Cohort 2)** | Wed 24 Mar | Wed 17 Mar | Wed 24 Mar | Needs Pass 1 + `3d` HR return + Pass 2 upload `<= 27 Mar`. |
| **Missed error arrival (Cohort 3)** | Sat 20 Mar | Sat 13 Mar | Fri 19 Mar (partial) | Needs Pass 1 + `4d` insurer reject + `3d` HR + Pass 2 `<= 27 Mar`. |
| **Corrected HR return** | Sat 27 Mar | Sat 20 Mar | Sat 27 Mar | Enters at rework priority; needs 1 re-validation pass `<= 27 Mar`. |

- **With our selected plan:** **`186` lives miss 1 April** (`44,814 / 45,000` e-carded = **`99.59%`**, saving **`13,104` additional lives**).
- **Why zero misses is mathematically impossible:** Client C (`6,000` lives) arrives **`Mon 22 March`** and Client B (`9,000` lives) arrives **`Sat 20 March`**. Even with HR templates (`6%` error, `80%` detection $\implies$ `1.2%` missed errors) and **infinite validation capacity**, Client C's `72` insurer-rejected missed errors (`22 Mar + 4d reject = 26 Mar + 3d HR = Mon 29 Mar`) cannot physically return from HR until **`Mon 29 March`**—two days *after* the `Sat 27 March` upload cutoff. Even hiring the maximum `10` associates on `15 Feb` (`₹612,000`) still leaves `94` unavoidable misses (`44,906` max e-cards).

---

## 2. Part C — Three Decisions with Exact Dates & Model Proof

### Decision 1 — Contract Hiring: Hire **4 Associates** Decided on **Saturday, 6 March 2027**
- **Exact schedule:** Decision **`Sat 6 Mar`** $\rightarrow$ `+5` calendar days = Productive Day 1 **`Thu 11 Mar`** $\rightarrow$ `6` working-day `50%` ramp **`Thu 11 Mar – Wed 17 Mar`** (`+300/day` on `11 Mar`; `+900/day` on `12–17 Mar` once automation goes live) $\rightarrow$ `100%` full productivity **`Thu 18 Mar`** (`+1,800/day` at `450`/associate, coinciding with Client A's `12,000`-life arrival).
- **Why `6 March` and why `4` associates (not `10`):**
  - **Timing:** Zero validation backlog exists before `18 March`. Deciding earlier than `6 March` (e.g., `15 Feb` at `₹244,800`) produces the **exact same `44,814` e-cards** while wasting `₹115,200` on idle February capacity.
  - **Headcount knee (`marginal lives >= 100` rule):** Inside the combined plan, `n=0 -> 1` saves `+3,595` lives (`₹9/life`); `n=2` saves `+130` (`₹249/life`); `n=3` saves `+142` (`₹228/life`); **`n=4` saves `+144` lives (`₹225/life`)**—eliminating `100%` of `27 March` validation backlog. At `n=5`, marginal gain collapses to `+40` lives (`₹810/life`), and `n=6..10` save only `5–16` lives per person (`₹2,025–₹6,480/life`).
- **Total cost & impact:** `4 × 18 working days (11–31 Mar) × ₹1,800` = **`₹129,600`**. Saves **`4,011` incremental lives** vs. Template + Automation (`44,814` vs. `40,803`) at **`₹32.31` per life saved** (`9,287` lives standalone vs. Baseline).
- **Impact of deciding 5 calendar days later (`Thu 11 March 2027`):** Productive start slips to `Tue 16 Mar` and `100%` productivity slips to `Tue 23 Mar`—missing the critical `18–22 Mar` arrival wave. Active 1 April e-cards drop from `44,814` to **`44,614` (`200` extra missed lives; misses more than double from `186` to `386`)**, saving only `₹28,800` (`₹100,800` cost).

### Decision 2 — HR Validation Template: Send on **Monday, 15 February 2027** to **Clients A, B, C, I, and W**
- **Eligibility enforcement:** Clients D, E, F, G, and H (`15–19 Feb`) are `<7` calendar days from `15 Feb` and **ineligible**.
- **Selected 5 clients (dispatched `Mon 15 Feb 2027`):**

| Client | Lives | Arrival Date | Latest Valid Dispatch | Initial Errors (`15%` $\rightarrow$ `6%`) | Errors Avoided | Operational Role |
|---|---:|---|---|---|---|---|
| **Client A** | `12,000` | Thu 18 Mar | Thu 11 Mar | `1,800` $\rightarrow$ `720` | **`1,080`** | Cuts `864` caught + `216` missed errors in surge week |
| **Client B** | `9,000` | Sat 20 Mar | Sat 13 Mar | `1,350` $\rightarrow$ `540` | **`810`** | Cuts `162` missed errors whose rework crosses `27 Mar` |
| **Client C** | `6,000` | Mon 22 Mar | Mon 15 Mar | `900` $\rightarrow$ `360` | **`540`** | Directly eliminates `108` unrecoverable missed errors (`180 -> 72`) |
| **Client W** | `700` | Thu 11 Mar | Thu 4 Mar | `105` $\rightarrow$ `42` | **`63`** | Eliminates missed rework returning `18 Mar` during Client A arrival |
| **Client I** | `1,000` | Mon 22 Feb | Mon 15 Feb | `150` $\rightarrow$ `60` | **`90`** | Largest early-eligible client (`15 Feb` exact 7-day cutoff) |
| **Total** | **`28,700`** | | | **`4,305` $\rightarrow$ `1,722`** | **`2,583`** | **`+1,463` lives standalone; `+359` incremental in combined plan** |

### Decision 3 — Bulk Automation: Request on **Monday, 15 February 2027**
- **Schedule:** Requested **`Mon 15 Feb`** $\rightarrow$ Engineering starts **`Mon 1 Mar`** $\rightarrow$ `10` Mon–Sat build days (**`Mon 1 Mar – Thu 11 Mar`**) $\rightarrow$ **Live `Fri 12 Mar 2027`** (`450` vs. `300` records/associate/day).
- **Capacity & coverage impact:** Adds `+900` records/day across the `6` permanent associates (`1,800 -> 2,700/day`) plus `+600/day` across the `4` contractors at full speed (`4,500/day` combined). Note that a `50%` throughput gain does **not** mean `50%` more e-cards because only pre-`27 Mar` congested days matter:
  - **Automation Only vs. Hiring Only:** Automation (`₹0`) achieves `38,692` e-cards (`+6,982` vs. Baseline); Hiring 4 alone (`₹129,600`) achieves `40,997` (`+9,287`).
  - **Hiring + Automation (`44,455`):** Adds **`+3,458` lives** on top of Hiring Only (`40,997`) and **`+1,471` lives** inside the full Combined Plan (`44,814` vs. `43,343`).

| Scenario (Identical Engine Rules) | Active E-Cards (1 Apr) | Missed Lives | Coverage | Saved vs. Baseline | Staffing Cost |
|---|---:|---:|---:|---:|---:|
| 1. Baseline (No Levers) | `31,710` | `13,290` | `70.47%` | `0` | `₹0` |
| 2. Hiring Only (4 assoc, 6 Mar) | `40,997` | `4,003` | `91.10%` | `+9,287` | `₹129,600` |
| 3. HR Template Only (A, B, C, I, W) | `33,173` | `11,827` | `73.72%` | `+1,463` | `₹0` |
| 4. Automation Only (req 15 Feb, live 12 Mar) | `38,692` | `6,308` | `85.98%` | `+6,982` | `₹0` |
| 5. Hiring + HR Template | `43,343` | `1,657` | `96.32%` | `+11,633` | `₹129,600` |
| 6. Hiring + Automation | `44,455` | `545` | `98.79%` | `+12,745` | `₹129,600` |
| 7. HR Template + Automation | `40,803` | `4,197` | `90.67%` | `+9,093` | `₹0` |
| **8. Recommended Combined Plan** | **`44,814`** | **`186`** | **`99.59%`** | **`+13,104`** | **`₹129,600`** |

---

## 3. Budget Justification & Where We Disagreed with AI

- **Budget Justification:** Our plan costs **`₹129,600`** in contract staffing (`4` associates × `18` productive working days from `11–31 Mar` × `₹1,800/day`). Without inventing a per-life rupee figure, `₹129,600` eliminates **`4,011` missed e-cards** that zero-cost levers (`Template + Automation = 4,197` missed) cannot clear—at **`₹32.31` per additional e-card**. Against **`₹1.2 crore` (`₹1,20,00,000`)** in annual brokerage from Clients A, B, and C (`1.08%` of their annual revenue), spending `₹129,600` to take A/B/C from thousands of hospital escalations to `99.3%+` Day-1 readiness (`100%` of Client A, `98.99%` of B, `98.42%` of C) is commercially decisive.
- **Where We Disagreed with AI:** An initial AI recommendation proposed *"Hire the maximum 10 contract associates immediately on Day 1 (15 February) and send HR templates to the 5 largest clients (A, B, C, G, and R)."* We rejected **both** parts:
  1. **Client G (`1,150` lives, `18 Feb`) is ineligible** for the HR template (`3` days from `15 Feb` vs. mandatory `7`-day lead time)—claiming `6%` on Client G would violate operating rules.
  2. **Hiring 10 associates on `15 Feb` costs `₹612,000`** (`4.7×` our budget), pays `₹288,000` while associates sit idle before `18 March`, and yields only **`92` more e-cards** (`44,906` vs. `44,814`) than hiring `4` on `6 March` (`₹5,243` per extra life on associates `5–10`).

---

## 4. Plan B — Failure & Exception Management (`186` Unresolved Lives on 1 April)

### 4.1 Exact 1 April State & Client Breakdown (Combined Plan)
All `45,000` records complete initial validation by `Sat 27 Mar`, and all `186` remaining lives have **already been re-validated and uploaded to insurers on `29–31 March`**:

| Segment on 1 April 2027 | Client B (`Insurer 1`) | Client C (`Insurer 2`) | All Other 23 Clients | Total | Operational Owner | Target Closure |
|---|---:|---:|---:|---:|---|---|
| Awaiting validation | `0` | `0` | `0` | **`0`** | Ops Queue Lead | Closed `31 Mar` |
| Awaiting HR correction (caught) | `0` | `0` | `0` | **`0`** | KAM Lead | Closed `27 Mar` |
| **Awaiting insurer endorsement** | **`91`** | **`95`** | `0` | **`186`** | **Insurer Ops Lead** | **Endorsed `2–4 Apr`, E-card `3–5 Apr`** |
| Awaiting e-card generation | `0` | `0` | `0` | **`0`** | Insurer Ops Lead | Tracked daily |
| Insurer-rejected in HR loop | `0` | `0` | `0` | **`0`** | Quality & KAM Lead | Closed `31 Mar` |
| **Total Missing 1 April E-Card** | **`91`** | **`95`** | **`0`** | **`186`** | **Head of Operations** | **100% closed by `Mon 5 Apr`** |

*(If live conditions slip and leave lives in any of the other 4 states, the same owner matrix applies: KAM Lead drives same-day HR corrections at 11:00; Ops Queue Lead runs priority morning drain; Insurer Ops Lead chases TPA card sync at 17:00.)*

### 4.2 Pre-1-April Escalation Timeline, Honest HR Comms & Daily Closure Protocol
- **`Wed 25 Mar` (T–7):** Insurer Ops Lead requests priority underwriting batch window for late-March rework uploads with `Insurer 1` (Client B) and `Insurer 2` (Client C).
- **`Sun 28 Mar` (T–4):** Lock exact post-`27 Mar` exception roster (`186` named employees/dependents).
- **`Mon 29 Mar` (T–3) — Proactive Client HR Communication (KAM Director $\rightarrow$ Client B & C HR Heads):** Share two separate files: (1) **Confirmed Active Roster** (`12,000` Client A, `8,909` Client B, `5,905` Client C) and (2) **Named Pending-Endorsement Roster** (`91` Client B, `95` Client C, with upload batch IDs and exact expected e-card dates `3–5 April`). **Strict guardrail:** Explicitly state these `186` lives are *uploaded and pending insurer endorsement*—**never promise cashless hospital admission or active policy coverage until insurer endorsement confirmation is received**; provide a dedicated 24×7 Nova Claims Concierge desk for any planned/emergency `1–5 April` admission to request urgent manual insurer endorsement confirmation or guide reimbursement filing once endorsed.
- **`Thu 1 Apr – Mon 5 Apr` Daily Closure Cadence:** 09:30 insurer endorsement batch check $\rightarrow$ 14:00 TPA e-card generation pull $\rightarrow$ 17:30 daily burn-down email to Client B & C HR until unresolved count hits `0` on `5 April`.
