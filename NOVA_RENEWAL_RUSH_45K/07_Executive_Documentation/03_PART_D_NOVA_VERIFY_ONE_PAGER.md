# PART D — NOVA VERIFY: ONE-PAGE PRODUCT IMPACT NOTE

**Prototype:** [dist/index.html](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/05_Employee_Verification_App/dist/index.html) (Mobile-first React + Vite + Tailwind CSS app) | **Sample Export:** [sample_verified_hr_export.csv](file:///c:/Users/Chandrawat/Desktop/novabenefits_assessment/NOVA_RENEWAL_RUSH_45K/05_Employee_Verification_App/sample_verified_hr_export.csv)

---

## 1. The Hook — Why an Employee Opens It Within 24 Hours
Corporate emails saying *"Please verify your HR master spreadsheet"* fail because the stakes feel clerical and the friction feels high. **Nova Verify** flips both:
- **Loss-aversion + concrete benefit:** Delivered via Slack/WhatsApp/SMS magic link with one clear message: *"Your health policy renews on 1 April. Confirm your details in 45 seconds so your family’s cashless hospital card works on Day 1."*
- **Pre-filled, zero-spreadsheet UX:** Instead of downloading Excel, the employee lands directly on their pre-filled card (`Full Name`, `DOB`, and existing dependents), taps to fix a misspelling or add a spouse/newborn, checks one explicit Aadhaar/PAN DOB confirmation box, and locks their card in three taps on a phone.

## 2. The Social Reward — Why They Finish and Nudge Colleagues
- **Live team progress bar:** Both the top banner and completion screen display real-time aggregate team momentum (*"78% of Engineering has verified — once your team hits 95%, HR unlocks early priority e-card upload"*).
- **One-tap peer nudge:** On completion, employees get an instant *"You're all set for 1 April!"* confirmation badge and a one-tap **Copy Slack / WhatsApp Team Nudge** button so verified employees create organic peer pull inside team channels without HR chasing stragglers individually.
- **HR aggregate leaderboard:** HR sees department-level completion bars (`Engineering`, `Product`, `Operations`, `Finance`) to target reminders only where needed.

## 3. The Guardrail — What Nova Verify Must Never Do
- **Zero health or clinical data:** Must **never** ask for pre-existing diseases, medical histories, prescriptions, maternity plans, or hospital diagnoses.
- **Zero PII exposure on social features:** Team progress bars and HR leaderboards show **aggregate percentages and headcounts only**—never exposing an individual colleague's DOB, age, marital status, dependents, or "unverified" name publicly.
- **Prototype vs. Production boundary:** This prototype uses synthetic dummy records in browser memory. A production rollout requires single-use expiring OTP/SSO links, TLS + encrypted database storage, role-based HR export permissions, audit logs, and automated data retention purge post-endorsement.

## 4. Estimated Impact & How We Validate It in a Pilot
- **Target hypothesis (`15%` $\rightarrow$ `~8%` initial error rate — *hypothesis to validate, not a proven result*):** Employee-originated errors (wrong DOB year/day-month swap, missing spouse/child, inconsistent name spelling) drive the majority of the `15%` error rate, while HR-side duplicate/stale employee IDs account for the remainder. Because Nova Verify enforces calendar-valid adult/child DOB bounds, single-spouse policy rules, automatic Title Case formatting, and unique `employee_id` export deduplication before HR sends the file, we hypothesise cutting total arrival errors roughly in half—from **`15%` toward `~8%`** (comparable to the `6%` KAM template, without consuming KAM bandwidth).
- **Pilot measurement design (2-week randomised A/B pilot across 6 mid-size clients, ~4,000 lives):**
  1. **Split:** Randomly assign 3 renewal clients (Control: standard HR spreadsheet) vs. 3 matched clients (Treatment: 72-hour Nova Verify link before HR submission).
  2. **Primary metrics:** (a) **24-hour & 72-hour employee verification completion rate** (target `>=75%` in 72h), (b) **Ops Pass-1 caught error rate**, and (c) **Day+4 insurer endorsement rejection rate** (ground-truth measure of missed DOB/ID errors).
  3. **Success gate:** Ship network-wide if Treatment reduces combined `(caught + insurer-rejected)` error rate by `>=5` percentage points (e.g., `15% -> <=10%`, stretching toward the `8%` target hypothesis) with `0` privacy incidents and `<60s` median completion time.
