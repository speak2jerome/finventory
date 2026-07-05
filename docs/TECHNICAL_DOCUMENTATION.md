# Finventory — Technical & Business Logic Documentation

> Deep-dive reference for the calculation engines, domain model, and tax logic behind Finventory. Auto-converted from the original Word specification (`MyFinInventory_Business_Documentation.docx`), the app's earlier working title.

10 recurring transaction categories, and full Indian tax regime support

## 1. Platform Overview

MyFinInventory is a full-stack personal finance management application designed specifically for the Indian financial ecosystem. It provides comprehensive tracking, analysis, simulation, and planning capabilities across all major financial instruments available to Indian residents.

### 1.1 Architecture

Backend: Django 5.x + Django REST Framework (Python 3.12)
Frontend: React 19 + TypeScript + TailwindCSS + Vite
Database: SQLite (development) / PostgreSQL (production)
Authentication: JWT (SimpleJWT) with token rotation and blacklisting
Key Libraries: pyxirr (XIRR), date-fns, Recharts, Zod validation

### 1.2 Supported Instrument Types

| Category | Count | Instruments |
| --- | --- | --- |
| Investments | 22 | Stock, Mutual Fund, SIP, FD, RD, PPF, EPF, NPS, SSY, SCSS, NSC, KVP, SGB, Digital Gold, Real Estate, ULIP, Corporate Bond, Govt Bond, REIT, InvIT, P2P Lending, Crypto |
| Liabilities | 11 | Home Loan, LAP, Vehicle Loan, Education Loan, Personal Loan, Gold Loan, Credit Card, BNPL, Loan Against Securities, Informal, Other |
| Goals | 9 | Emergency Fund, Retirement, Child Education, Home Purchase, Vehicle Purchase, Wedding, Vacation, Debt Freedom, Custom |
| Recurring | 10 | Salary, Rent, EMI, SIP, Insurance Premium, Utility, Subscription, Tax Payment, Maintenance, Other |

## 2. Investment Calculations

Each investment type has a dedicated calculation engine that computes returns, projections, and analytics based on the instrument-specific metadata fields.

### 2.1 Stock / Equity P&L

Applies to: Stock, REIT, InvIT

#### Formulas

Invested Amount: quantity x avg_buy_price
Current Value: quantity x current_price
P&L (Absolute): current_value - invested_amount
P&L (%): (P&L / invested_amount) x 100
CAGR = ((current_value / invested)^(1/years) - 1) x 100
Years held is computed from start_date to today. If less than 1 year, simple P&L percentage is used instead of CAGR.

### 2.2 Mutual Fund Returns

#### Lump Sum Returns

Invested: units x purchase_nav
Current Value: units x current_nav
CAGR: Same as equity CAGR formula

#### SIP XIRR

For SIP investments, XIRR (Extended Internal Rate of Return) is calculated using the pyxirr library. Each buy transaction is treated as a cash outflow (negative), and the current holding value plus any sells/dividends are treated as inflows (positive). The XIRR algorithm finds the annualized rate that makes the net present value of all cash flows equal to zero.

### 2.3 SIP Projection

Projects the future corpus of a Systematic Investment Plan using monthly compounding with optional annual step-up.

#### Parameters

| Parameter | Source | Default |
| --- | --- | --- |
| SIP Amount | metadata.sip_amount | Required (min 100) |
| Total Installments | metadata.total_installments | Required |
| Completed Installments | metadata.completed_installments | 0 |
| Step-up % | metadata.step_up_pct | 0% |
| Expected Return | Hardcoded assumption | 12% per annum |

#### Calculation Logic

monthly_rate = 0.12 / 12 = 0.01 (1% per month)
remaining = total_installments - completed_installments
For each month from 1 to remaining:
- If step_up > 0 and month is a yearly anniversary: sip_amount *= (1 + step_up_pct/100)
- corpus = (corpus + current_sip) x (1 + monthly_rate)

#### Output

Projected Corpus: Final corpus value after all installments
Total Investment: sip_amount x remaining installments
Wealth Gain: projected_corpus - total_investment

### 2.4 Fixed Deposit Maturity

#### Cumulative FD (Default)

Maturity = Deposit x (1 + rate/n)^(n x t)
Where:
- n = compounding frequency (monthly=12, quarterly=4, semi-annual=2, annual=1)
- t = tenure in years (tenure_months / 12)
- rate = annual interest rate / 100
Total Interest: maturity_amount - deposit_amount

#### Non-Cumulative FD

For non-cumulative FDs, interest is paid out periodically:
Total Interest = deposit x rate x tenure_years (simple interest)
Periodic Interest = total_interest / number_of_periods
Principal is returned at maturity.

### 2.5 Recurring Deposit Maturity

Each monthly installment compounds independently for its remaining tenure at quarterly compounding:
For each installment i (0 to tenure_months-1):
remaining_quarters = (tenure_months - i) / 3
value_i = monthly_deposit x (1 + quarterly_rate)^remaining_quarters
Maturity = Sum of all value_i
Quarterly Rate: annual_rate / 4
Total Invested: monthly_deposit x tenure_months
Interest Earned: maturity - total_invested

### 2.6 PPF Projection

Public Provident Fund projection over the full tenure (15 years + extensions):
Default Rate: 7.1% per annum
Base Tenure: 15 years
Extension Blocks: 5 years each (configurable)
Total Tenure: 15 + (5 x extension_blocks) years
For each year:
balance = (balance + annual_contribution) x (1 + rate)
Contribution Limit: Min 500, Max 1,50,000 per FY

### 2.7 Sovereign Gold Bond Returns

Invested: grams x issue_price
Current Value: grams x current_gold_price
Capital Gain: current_value - invested
Annual Coupon: invested x interest_rate (default 2.5%)
Estimated Coupons Earned: annual_coupon x years_held
Total Return: capital_gain + coupons_earned
Note: SGB held to maturity is exempt from capital gains tax. Coupon income is taxable at slab rate.

### 2.8 Real Estate Yield

Annual Rental Income: monthly_rental x 12
Annual Expenses: property_tax + (monthly_maintenance x 12)
Net Rental Income: annual_rental - annual_expenses
Gross Yield = (annual_rental / current_market_value) x 100
Net Yield = (net_rental / current_market_value) x 100
Capital Appreciation: current_market_value - purchase_price
Total Cost: purchase_price + stamp_duty + registration_charges

### 2.9 Bond Yield to Maturity

Applies to: Corporate Bonds, Government Bonds
Annual Coupon = face_value x coupon_rate
YTM (approx) = (annual_coupon + (face_value - purchase_price) / years)
/ ((face_value + purchase_price) / 2)
Coupon Frequency: Semi-annual (default for govt bonds), Annual, Quarterly, Monthly

### 2.10 Cryptocurrency P&L

Invested: quantity x avg_buy_price
Current Value: quantity x current_price
P&L: current_value - invested
Tax Estimate (India) = P&L x 30% (flat rate, no indexation)
As per Indian tax law (Section 115BBH), all virtual digital asset gains are taxed at a flat 30% rate with no deduction for expenses except cost of acquisition. 1% TDS applies on transfers above Rs 10,000.

## 3. Liability Calculations

### 3.1 EMI Calculation

The standard EMI (Equated Monthly Installment) formula used across all loan types:
EMI = P x r x (1+r)^n / ((1+r)^n - 1)
Where:
- P = Principal loan amount
- r = Monthly interest rate = (annual_rate / 100) / 12
- n = Tenure in months
For zero-interest loans: EMI = P / n

### 3.2 Amortization Schedule

Month-by-month breakdown of each EMI payment into principal and interest components:

#### For Each Month

Interest Component = Opening Balance x Monthly Rate
Principal Component = EMI - Interest Component
Closing Balance = Opening Balance - Principal Component
Cumulative Interest += Interest Component
Last month adjustment: If principal component exceeds remaining balance, EMI is adjusted to exactly clear the balance.

### 3.3 Prepayment Impact Analysis

#### Reduce Tenure Strategy (Same EMI)

new_balance = current_balance - prepayment_amount
new_tenure = -log(1 - (new_balance x r / EMI)) / log(1 + r)
months_saved = original_remaining - new_tenure
interest_saved = (EMI x original_remaining) - (EMI x new_tenure + prepayment)

#### Reduce EMI Strategy (Same Tenure)

new_emi = new_balance x r x (1+r)^remaining / ((1+r)^remaining - 1)
emi_reduction = old_emi - new_emi
interest_saved = (old_emi x remaining) - (new_emi x remaining + prepayment)

### 3.4 Credit Card Payoff Projection

Projects months to pay off credit card balance at minimum payment:
Minimum Payment: Max of (5% of balance, Rs 100)
Each month: interest = balance x monthly_rate
payment = max(balance x min_pmt_pct, 100)
principal = payment - interest
balance -= principal
If minimum payment does not cover monthly interest, the system flags an infinite payoff warning.
Max Iteration: 600 months (50 years)

### 3.5 Foreclosure Charges

Calculated when a user initiates early loan closure:

| Component | Calculation | Applicable To |
| --- | --- | --- |
| Outstanding Principal | Current balance (read-only) | All loans |
| Accrued Interest | balance x (rate/365) x days_since_last_payment | All loans |
| Prepayment Penalty | balance x penalty_pct / 100 | Home, LAP, Vehicle, Personal, Education |
| Processing Fee | From metadata (user-entered) | All loans |
| GST (18%) | (penalty + processing_fee) x 0.18 | All loans |
| Vault Charges | From metadata | Gold Loan only |
| EMI Conversion GST | accrued_interest x 0.18 | Credit Card with EMI conversion |

Total = Principal + Accrued Interest + Penalty + Fee + GST + Other Charges

### 3.6 Loan Tax Benefits

| Loan Type | Section | Deduction | Limit |
| --- | --- | --- | --- |
| Home Loan | 80C | Principal repayment | Rs 1,50,000 |
| Home Loan | 24(b) | Interest (self-occupied) | Rs 2,00,000 |
| Home Loan | 24(b) | Interest (let-out) | No limit |
| Home Loan | Pre-EMI | 1/5th of pre-EMI interest | 5 years from possession |
| Education Loan | 80E | Interest (full) | No limit, 8 years |
| EV Vehicle Loan | 80EEB | Interest | Rs 1,50,000 |

## 4. Goal Calculations

### 4.1 Retirement Corpus

Calculates the corpus needed at retirement to sustain a desired monthly income adjusted for inflation:

#### Step 1: Inflation-Adjusted Monthly Need

future_monthly = desired_monthly x (1 + inflation)^years_to_retire

#### Step 2: Corpus Needed (PV of Annuity)

real_return = (1 + nominal_post_return) / (1 + inflation) - 1
corpus = future_annual x (1 - (1 + real_return)^(-retirement_years)) / real_return

#### Step 3: Gap After Existing Savings

existing_at_retirement = existing_corpus x (1 + pre_return)^years
gap = max(0, corpus_needed - existing_at_retirement)

#### Step 4: Monthly SIP to Bridge Gap

monthly_sip = gap x monthly_rate / ((1 + monthly_rate)^total_months - 1)

#### Default Assumptions

| Parameter | Default Value |
| --- | --- |
| Inflation Rate | 6% per annum |
| Pre-retirement Return | 12% per annum |
| Post-retirement Return | 8% per annum |
| Life Expectancy | 85 years |

### 4.2 Future Cost Calculator

Used for: Child Education, Wedding, Home Purchase, Vehicle Purchase
future_cost = current_cost x (1 + inflation_rate)^years
inflation_impact = future_cost - current_cost

#### Inflation Defaults by Goal Type

| Goal Type | Default Inflation |
| --- | --- |
| Child Education | 10% |
| Home Purchase | 8% |
| Wedding | 8% |
| Vehicle Purchase | 5% |

### 4.3 Monthly Savings Needed (PMT)

monthly_savings = gap x r / ((1 + r)^months - 1)
Where gap = target_amount - current_amount, r = expected monthly return. Default expected annual return: 10%.

### 4.4 Debt Freedom Plan

#### Avalanche Strategy

Sort debts by interest rate (highest first). Apply extra monthly payment to the highest-rate debt while making minimum payments on others. Mathematically optimal for minimizing total interest paid.

#### Snowball Strategy

Sort debts by balance (lowest first). Apply extra payment to the smallest balance. Provides psychological wins but may cost more in total interest.
Both strategies iterate month-by-month, applying EMI + extra to the priority debt, tracking payoff order and total interest paid. Capped at 600 months.

## 5. Indian Tax Calculations

Fully aligned with the Union Budget 2025 provisions for FY 2025-26 (AY 2026-27). Supports both New and Old tax regimes with automatic regime comparison.

### 5.1 Tax Calculation Pipeline

The tax computation follows this exact sequence:
1. Start with Gross Annual Income
2. Subtract Standard Deduction
3. Subtract HRA Exemption (Old Regime only, if salary breakdown provided)
4. Subtract Chapter VI-A Deductions (Old Regime only)
5. Compute Taxable Income
6. Apply Tax Slabs
7. Apply Rebate u/s 87A (if eligible)
8. Apply Surcharge (if applicable)
9. Apply Health & Education Cess (4%)
10. Final Tax Liability

### 5.2 New Tax Regime Slabs (FY 2025-26)

| Income Slab | Tax Rate |
| --- | --- |
| Up to Rs 4,00,000 | Nil |
| Rs 4,00,001 - Rs 8,00,000 | 5% |
| Rs 8,00,001 - Rs 12,00,000 | 10% |
| Rs 12,00,001 - Rs 16,00,000 | 15% |
| Rs 16,00,001 - Rs 20,00,000 | 20% |
| Rs 20,00,001 - Rs 24,00,000 | 25% |
| Above Rs 24,00,000 | 30% |

Standard Deduction: Rs 75,000
Rebate u/s 87A: Rs 60,000 (if taxable income <= Rs 12,00,000)
Effective tax-free income: Rs 12,75,000 for salaried (including standard deduction)
Deductions Allowed: None (except standard deduction and NPS employer contribution)

### 5.3 Old Tax Regime Slabs (FY 2025-26)

| Income Slab | Tax Rate |
| --- | --- |
| Up to Rs 2,50,000 | Nil |
| Rs 2,50,001 - Rs 5,00,000 | 5% |
| Rs 5,00,001 - Rs 10,00,000 | 20% |
| Above Rs 10,00,000 | 30% |

Standard Deduction: Rs 50,000
Rebate u/s 87A: Rs 12,500 (if taxable income <= Rs 5,00,000)

### 5.4 Deductions (Old Regime Only)

| Section | Description | Maximum Limit |
| --- | --- | --- |
| 80C | PPF, ELSS, LIC, EPF, Tuition Fees, Home Loan Principal, Tax-saver FD, NSC | Rs 1,50,000 |
| 80CCD(1B) | Additional NPS contribution | Rs 50,000 |
| 80D | Health Insurance - Self + Family | Rs 25,000 |
| 80D | Health Insurance - Parents (Senior) | Rs 50,000 |
| 80E | Education Loan Interest | No limit (8 years) |
| 24(b) | Home Loan Interest (Self-occupied) | Rs 2,00,000 |
| 24(b) | Home Loan Interest (Let-out) | No limit |
| 80TTA | Savings Account Interest | Rs 10,000 |
| 80G | Donations (50% or 100% depending on institution) | Varies |

### 5.5 HRA Exemption

Applicable only under Old Regime for salaried individuals:
HRA Exemption = Minimum of:
1. Actual HRA received
2. 50% of basic salary (Metro cities) or 40% of basic salary (Non-metro)
3. Rent paid - 10% of basic salary

### 5.6 Surcharge

| Income Range | Surcharge Rate (New) | Surcharge Rate (Old) |
| --- | --- | --- |
| Up to Rs 50 Lakh | Nil | Nil |
| Rs 50L - Rs 1 Crore | 10% | 10% |
| Rs 1Cr - Rs 2Cr | 15% | 15% |
| Rs 2Cr - Rs 5Cr | 25% | 25% |
| Above Rs 5 Crore | 25% (capped) | 37% |

### 5.7 Capital Gains Tax

| Asset Class | LTCG Threshold | LTCG Rate | STCG Rate | Exemption |
| --- | --- | --- | --- | --- |
| Equity/MF | > 12 months | 12.5% | 20% | Rs 1.25L |
| Debt MF/Bonds | > 24 months | 12.5% | Slab rate | None |
| Real Estate | > 24 months | 12.5% | Slab rate | None |
| Gold/SGB | > 24 months | 12.5% | Slab rate | SGB exempt at maturity |
| Crypto/VDA | Any period | 30% flat | 30% flat | None |
| PPF/EPF/NPS | N/A | Exempt | Exempt | Full exemption |

## 6. Goal Seek & Simulation Engine

### 6.1 Loan Goal Seek Scenarios

| Scenario | Input | Output | Formula |
| --- | --- | --- | --- |
| Close by Date | Target date | Required EMI, Interest saved | EMI formula with reduced tenure |
| Extra Monthly Payment | Additional amount | New tenure, Interest saved | Reduced tenure calculation |
| Lump Sum Prepayment | Amount + Strategy | New tenure/EMI, Interest saved | Reduce tenure or reduce EMI |
| Restructure EMI | Desired EMI | New tenure, Total interest | n = -log(1 - Pr/EMI) / log(1+r) |

### 6.2 SIP Goal Seek Scenarios

| Scenario | Input | Output | Formula |
| --- | --- | --- | --- |
| Reach Corpus by Date | Target corpus + date | Required monthly SIP | PMT formula |
| Step-up Projection | Step-up % per year | Projected corpus | Annual step-up compounding |
| Time to Target | Target corpus | Months needed | Iterative monthly compounding |

### 6.3 Schedule Engine

The schedule engine generates a unified timeline for any liability or investment by stitching together three segments:

#### Segment 1: Simulated Past (Loan Start Date to App Record Start Date)

Reconstructs repayment history using deterministic assumptions (EMI, rate, tenure). Each row is tagged with source = 'simulated'.

#### Segment 2: Actual Recorded (App Record Start Date to Latest Payment)

Uses actual user-recorded transactions with real dates, amounts, and principal-interest splits. Tagged as source = 'actual'.

#### Segment 3: Projected Future (Latest Payment to Loan End)

Forward projection from current outstanding principal using current EMI and rate. Tagged as source = 'projected'.

#### Reconciliation

At the boundary between simulated and actual segments, the engine compares the simulated closing balance with the actual opening balance. If the discrepancy exceeds Rs 100, it is flagged as an anomaly amount with an adjustment row for transparency.

### 6.4 Simulation Engine

The advanced simulation engine allows users to modify parameters at specific dates and see the cascading impact:
- EMI override: Change installment amount from a specific date forward
- Interest rate change: Apply new rate from a specific date
- Lump sum prepayment: One-time bulk payment at a specific date
- Extra monthly payment: Additional amount applied monthly from a date
The simulation recalculates the entire schedule with these modifications and reports: revised closure date, total interest saved, tenure change, and comparison with the original schedule.

## 7. Credit Card Lifecycle

### 7.1 Statement Generation

Billing Cycle: Based on billing_cycle_date in metadata (day of month)
Total Due: Current outstanding balance on the card
EMI Component: Sum of all active CC EMI child liability installments
Regular Component: total_due - emi_component
Minimum Due = MAX(total_due x min_pmt_pct, emi_component + Rs 100, Rs 100)
Due Date: Statement date + 20 days

### 7.2 CC EMI (Purchase Conversion)

When a user converts a purchase to EMI on their credit card:
- A child liability is created linked to the parent CC via parent_credit_card FK
- EMI is calculated using the standard EMI formula
- The EMI amount is included in the minimum due of the parent CC
- A separate recurring rule tracks the EMI installments

### 7.3 Payment Types

| Type | Amount | Impact |
| --- | --- | --- |
| Full Payment | Total statement due | No interest accrual on paid amount |
| Minimum Due | Calculated minimum | Remaining balance accrues interest at CC rate |
| Custom Amount | User-specified | Partial payment; remainder accrues interest |

## 8. Recurring Transactions

### 8.1 Frequency Calculations

| Frequency | Next Occurrence Calculation |
| --- | --- |
| Daily | current_date + 1 day |
| Weekly | current_date + 7 days |
| Biweekly | current_date + 14 days |
| Monthly | current_date + 1 month (same day) |
| Quarterly | current_date + 3 months |
| Semi-Annual | current_date + 6 months |
| Annual | current_date + 1 year |

### 8.2 Approval Flow

When a recurring instance is approved:
- A ledger transaction is created (income or expense)
- If category is SIP and linked_investment exists: record_buy is called on the investment
- If category is EMI and linked_liability exists: record_payment is called on the liability
- If category is CC Billing: a CC statement is generated (no auto-payment)

### 8.3 Pause/Resume

Pause: Rule status set to PAUSED, paused_until date recorded
Resume: Status set to ACTIVE, next_occurrence recalculated
On resume, user is asked whether to include the current month or start from next month.

## 9. Wealth & Net Worth

### 9.1 Net Worth Computation

Total Assets = Sum(Account Balances) + Sum(Investment Current Values)
Total Liabilities = Sum(Active Liability Current Balances)
Net Worth = Total Assets - Total Liabilities

### 9.2 Financial Health Score (0-100)

| Component | Weight | Calculation |
| --- | --- | --- |
| Net Worth | 25 points | 25 if positive, else 25 + (net_worth / 1000) |
| Debt Ratio | 25 points | 25 x (1 - debt_ratio) |
| Savings Rate | 25 points | min(25, savings_rate x 125) |
| Emergency Fund | 25 points | min(25, months_covered / 6 x 25) |

### 9.3 Portfolio Allocation

| Bucket | Instruments Included |
| --- | --- |
| Equity | Stock, Mutual Fund, SIP, REIT, InvIT, ULIP |
| Debt | FD, RD, PPF, EPF, NPS, SCSS, NSC, KVP, SSY, Corporate Bond, Govt Bond, P2P Lending |
| Gold | SGB, Digital Gold |
| Real Estate | Real Estate |
| Alternatives | Crypto, Other |

## 10. User Management & Security

### 10.1 User Groups & Permissions

| Group | Priority | Access Level |
| --- | --- | --- |
| Admin | 100 | All features including admin panel, user management, audit logs, system settings |
| Pro User | 50 | All features except admin category (admin_panel, user_management, audit_logs, system_settings) |
| Standard User | 10 (default) | Core features only (investments, liabilities, goals, recurring, reports, calendar) |

### 10.2 Password Policy

- Minimum length: 10 characters
- Must contain: at least one uppercase letter
- Must contain: at least one lowercase letter
- Must contain: at least one digit
- Must contain: at least one special character (!@#$%^&*()_+-=[]{}|;:,./<>?)
- Password expires every 180 days (6 months)
- Expired passwords force a change on next login

### 10.3 Session Management

- Maximum 2 concurrent sessions per user
- When a 3rd session is created, the oldest active session is terminated
- Sessions track: device info (User-Agent), IP address, last active timestamp
- JWT access tokens: 30-minute lifetime
- JWT refresh tokens: 7-day lifetime with rotation

### 10.4 Admin User Creation

- Admin creates user with email and assigns a user group
- System generates a 12-character temporary password (cryptographically secure)
- User must change password on first login (must_change_password flag)
- Same flow applies when admin resets a user password

## 11. Key Constants & Defaults

| Component | Constant | Value |
| --- | --- | --- |
| SIP Projection | Assumed annual return | 12% |
| RD Compounding | Frequency | Quarterly (4x/year) |
| PPF Default Rate | Annual interest | 7.1% |
| CC Min Payment | Default percentage | 5% of balance |
| CC Min Payment | Floor amount | Rs 100 |
| Foreclosure GST | Rate on charges | 18% |
| Debt Payoff Cap | Maximum iterations | 600 months (50 years) |
| HRA (Metro) | Percentage of basic | 50% |
| HRA (Non-metro) | Percentage of basic | 40% |
| Schedule Reconciliation | Tolerance threshold | Rs 100 |
| Password Expiry | Days until forced change | 180 days |
| Max Sessions | Per user | 2 |
| JWT Access Token | Lifetime | 30 minutes |
| JWT Refresh Token | Lifetime | 7 days |
| Emergency Fund Target | Recommended months | 3-6 months of expenses |
| High Debt Threshold | Prioritize if rate > | 10% |
| Savings Rate Target | Minimum recommended | 20% |
| Retirement Default | Life expectancy | 85 years |
| Retirement Default | Inflation rate | 6% |
| Standard Deduction (New) | FY 2025-26 | Rs 75,000 |
| Standard Deduction (Old) | FY 2025-26 | Rs 50,000 |
| Temp Password Length | Characters | 12 |

## 12. Metadata Architecture

Each instrument type has a dedicated metadata schema defining type-specific fields. The metadata is stored as a JSONField on the model and validated against the registered schema on create/update.

### 12.1 Pattern

Model.metadata (JSONField) -> Schema Registry -> Validator -> Calculator
The schema registry maps (model_type, instrument_type) to a field definition dictionary. Each field specifies: type (string/decimal/integer/boolean/date/choice), required flag, default value, label, help_text, choices (for choice type), and min/max constraints.

### 12.2 Validation Pipeline

1. Frontend: Dynamic form renders type-specific fields from field definition registry
2. Frontend: Zod schema validates field values before submission
3. Backend: Serializer calls validate_metadata() against registered schema
4. Backend: Validator coerces types, applies defaults, checks required fields and ranges
5. Backend: Validated metadata stored in JSONField
6. Backend: Calculator reads metadata to compute instrument-specific analytics

## Document Information

Application: MyFinInventory v1.0
Generated: 27 March 2026
Coverage: 22 investment types, 11 liability types, 9 goal types, 10 recurring categories
Tax Regime: FY 2025-26 (AY 2026-27), Union Budget 2025
This document is auto-generated from the application source code and reflects the current state of all business logic, mathematical formulas, and system rules implemented in the MyFinInventory platform.
