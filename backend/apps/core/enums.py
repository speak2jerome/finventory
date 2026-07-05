"""Project-wide enums and choices."""
from django.db import models


class UserRole(models.TextChoices):
    STANDARD_USER = "standard_user", "Standard User"
    PRO_USER = "pro_user", "Pro User"
    ADMIN = "admin", "Admin"


class AccountType(models.TextChoices):
    CHECKING = "checking", "Checking"
    SAVINGS = "savings", "Savings"
    CREDIT_CARD = "credit_card", "Credit Card"
    CASH = "cash", "Cash"
    INVESTMENT = "investment", "Investment"
    LOAN = "loan", "Loan"
    WALLET = "wallet", "Wallet"
    OTHER = "other", "Other"


class TransactionType(models.TextChoices):
    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"
    TRANSFER = "transfer", "Transfer"
    INVESTMENT_BUY = "investment_buy", "Investment Buy"
    INVESTMENT_SELL = "investment_sell", "Investment Sell"
    LIABILITY_PAYMENT = "liability_payment", "Liability Payment"
    ADJUSTMENT = "adjustment", "Adjustment"


class TransactionStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    POSTED = "posted", "Posted"
    VOIDED = "voided", "Voided"


class RecurrenceFrequency(models.TextChoices):
    DAILY = "daily", "Daily"
    WEEKLY = "weekly", "Weekly"
    BIWEEKLY = "biweekly", "Bi-Weekly"
    MONTHLY = "monthly", "Monthly"
    QUARTERLY = "quarterly", "Quarterly"
    SEMI_ANNUAL = "semi_annual", "Semi-Annual"
    ANNUAL = "annual", "Annual"


class RecurringStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    PAUSED = "paused", "Paused"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class OccurrenceStatus(models.TextChoices):
    PENDING_APPROVAL = "pending_approval", "Pending Approval"
    APPROVED = "approved", "Approved"
    SKIPPED = "skipped", "Skipped"
    POSTED = "posted", "Posted"


class InvestmentType(models.TextChoices):
    STOCK = "stock", "Stock"
    MUTUAL_FUND = "mutual_fund", "Mutual Fund"
    SIP = "sip", "SIP"
    FIXED_DEPOSIT = "fixed_deposit", "Fixed Deposit"
    RECURRING_DEPOSIT = "recurring_deposit", "Recurring Deposit"
    PPF = "ppf", "PPF"
    EPF = "epf", "EPF"
    NPS = "nps", "NPS"
    SSY = "ssy", "SSY"
    SCSS = "scss", "SCSS"
    NSC = "nsc", "NSC"
    KVP = "kvp", "KVP"
    SGB = "sgb", "SGB"
    DIGITAL_GOLD = "digital_gold", "Digital Gold"
    REAL_ESTATE = "real_estate", "Real Estate"
    ULIP = "ulip", "ULIP"
    CORPORATE_BOND = "corporate_bond", "Corporate Bond"
    GOVT_BOND = "govt_bond", "Government Bond"
    REIT = "reit", "REIT"
    INVIT = "invit", "InvIT"
    P2P_LENDING = "p2p_lending", "P2P Lending"
    CRYPTO = "crypto", "Crypto"


class LiabilityType(models.TextChoices):
    HOME_LOAN = "home_loan", "Home Loan"
    LAP = "lap", "Loan Against Property"
    VEHICLE_LOAN = "vehicle_loan", "Vehicle Loan"
    EDUCATION_LOAN = "education_loan", "Education Loan"
    PERSONAL_LOAN = "personal_loan", "Personal Loan"
    GOLD_LOAN = "gold_loan", "Gold Loan"
    CREDIT_CARD = "credit_card", "Credit Card"
    BNPL = "bnpl", "Buy Now Pay Later"
    LOAN_AGAINST_SECURITIES = "loan_against_securities", "Loan Against Securities"
    INFORMAL = "informal", "Informal Borrowing"
    OTHER = "other", "Other"


class GoalStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ACHIEVED = "achieved", "Achieved"
    ABANDONED = "abandoned", "Abandoned"


class GoalType(models.TextChoices):
    EMERGENCY_FUND = "emergency_fund", "Emergency Fund"
    RETIREMENT = "retirement", "Retirement"
    CHILD_EDUCATION = "child_education", "Child Education"
    HOME_PURCHASE = "home_purchase", "Home Purchase"
    VEHICLE_PURCHASE = "vehicle_purchase", "Vehicle Purchase"
    WEDDING = "wedding", "Wedding"
    VACATION = "vacation", "Vacation"
    DEBT_FREEDOM = "debt_freedom", "Debt Freedom"
    CUSTOM = "custom", "Custom"


class RecurringCategory(models.TextChoices):
    SALARY = "salary", "Salary"
    RENT = "rent", "Rent"
    EMI = "emi", "EMI"
    SIP = "sip", "SIP"
    INSURANCE_PREMIUM = "insurance_premium", "Insurance Premium"
    UTILITY = "utility", "Utility"
    SUBSCRIPTION = "subscription", "Subscription"
    TAX_PAYMENT = "tax_payment", "Tax Payment"
    FREELANCE = "freelance", "Freelance"
    BUSINESS_INCOME = "business_income", "Business Income"
    RENTAL_INCOME = "rental_income", "Rental Income"
    DIVIDEND_INCOME = "dividend_income", "Dividend Income"
    INTEREST_INCOME = "interest_income", "Interest Income"
    CAPITAL_GAINS = "capital_gains", "Capital Gains"
    PENSION = "pension", "Pension"
    MAINTENANCE = "maintenance", "Maintenance"
    OTHER = "other", "Other"


class NotificationType(models.TextChoices):
    RECURRING_DUE = "recurring_due", "Recurring Due"
    GOAL_MILESTONE = "goal_milestone", "Goal Milestone"
    BUDGET_ALERT = "budget_alert", "Budget Alert"
    LIABILITY_DUE = "liability_due", "Liability Due"
    SYSTEM = "system", "System"


class AuditAction(models.TextChoices):
    CREATE = "create", "Create"
    UPDATE = "update", "Update"
    DELETE = "delete", "Delete"
    SOFT_DELETE = "soft_delete", "Soft Delete"
    VOID = "void", "Void"
    APPROVE = "approve", "Approve"
    SKIP = "skip", "Skip"
    LOGIN = "login", "Login"


class CategoryType(models.TextChoices):
    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"


class InvestmentClosureReason(models.TextChoices):
    SOLD = "sold", "Sold"
    MATURED = "matured", "Matured"
    REDEEMED = "redeemed", "Redeemed"
    TRANSFERRED = "transferred", "Transferred/Gifted"
    SIP_COMPLETED = "sip_completed", "SIP Completed"
    SIP_STOPPED = "sip_stopped", "SIP Stopped"
    SWITCHED = "switched", "Switched Fund"
    SURRENDERED = "surrendered", "Surrendered"
    CORPORATE_ACTION = "corporate_action", "Corporate Action"
    DELISTED = "delisted", "Delisted"
    DEFAULT = "default", "Default/Write-off"
    LOST_ACCESS = "lost_access", "Lost Access"
    CONVERTED = "converted", "Converted"
    AUTO_RENEWED = "auto_renewed", "Auto-Renewed"
    OTHER = "other", "Other"


class LiabilityClosureReason(models.TextChoices):
    FULLY_PAID = "fully_paid", "Fully Paid"
    FORECLOSURE = "foreclosure", "Foreclosure/Prepayment"
    BALANCE_TRANSFER = "balance_transfer", "Balance Transfer"
    WRITTEN_OFF = "written_off", "Written Off"
    SETTLED = "settled", "Settled for Less"
    DEFAULT = "default", "Default"
    FORGIVEN = "forgiven", "Forgiven/Waived"
    COLLATERAL_SOLD = "collateral_sold", "Collateral Liquidated"
    CARD_CANCELLED = "card_cancelled", "Card Cancelled"
    OTHER = "other", "Other"
