"""Canonical Terms of Service and Privacy Policy for Finventory by ZynxTech.

This module is the **single source of truth** for the legal text shown
to users at signup. It is git-versioned, so the exact wording the user
agreed to on any given date can always be recovered.

Versioning rules:
    1. ``CURRENT_TERMS_VERSION`` is a date-stamped string. Bump it
       whenever you change ``CURRENT_TERMS_MARKDOWN`` in any way that
       affects user obligations or our processing of their data.
    2. The frontend fetches this content via GET /api/v1/legal/terms/
       and renders it during signup.
    3. Acceptance is recorded against the version string the user
       agreed to (in ``User.terms_version_accepted``), so historical
       acceptances remain provable.

DISCLAIMER: This document is a substantive template prepared with care
but it has NOT been reviewed by legal counsel. Before relying on it for
production, have it reviewed by a qualified lawyer in your jurisdiction.
Operator-specific placeholders are clearly marked with [square brackets].
"""

CURRENT_TERMS_VERSION = "2026-04-07.v2"
CURRENT_TERMS_EFFECTIVE_DATE = "2026-04-07"
CURRENT_TERMS_TITLE = "Finventory by ZynxTech — Terms of Service & Privacy Policy"

# The text below is rendered as markdown by the frontend. Headings,
# paragraphs, lists, and bold are supported. Keep the structure as it
# is — section numbers are referenced from inside the document.

CURRENT_TERMS_MARKDOWN = """\
# Finventory by ZynxTech — Terms of Service & Privacy Policy

**Version:** 2026-04-07.v2
**Effective Date:** 7 April 2026
**Provider:** ZynxTech ("we", "us", or "our")
**Service:** Finventory ("the Service" or "the App")

> **Important.** Please read this document in full before creating an account. By ticking the acceptance box at the end and clicking **"I Agree"**, you confirm that you have read, understood, and accepted the terms set out below. If you do not agree, do not register or use the Service.

## 1. Introduction

These Terms of Service and Privacy Policy (collectively, the **"Terms"**) constitute a binding legal agreement between you and ZynxTech. They govern your access to and use of Finventory, a self-managed personal financial tracking application provided through web and related interfaces.

By creating an account or using the Service in any way, you accept these Terms in full. If you accept these Terms on behalf of an organisation, you represent and warrant that you have the authority to bind that organisation.

## 2. Definitions

For the purposes of these Terms, the following capitalised words have the meanings set out below:

- **"Account"** means the user account you create when you register for the Service.
- **"Content"** means any data, text, numbers, descriptions, files, notes, or other information you submit, upload, generate, or store through the Service, including records of your accounts, transactions, holdings, liabilities, goals, and notes.
- **"Personal Data"** means any information relating to an identified or identifiable natural person, as defined in Article 4(1) of the EU General Data Protection Regulation (**"GDPR"**) and Section 2(t) of India's Digital Personal Data Protection Act, 2023 (**"DPDPA"**).
- **"Service"** means the Finventory web application, related APIs, and any documentation we provide.
- **"You"** or **"User"** means the individual who creates and uses an Account.

## 3. Acceptance and Eligibility

3.1 **Binding acceptance.** By creating an Account, ticking the acceptance box, and clicking **"I Agree"** during registration, you enter into a binding agreement with ZynxTech.

3.2 **Age.** The Service is intended for users who are at least eighteen (18) years of age. By accepting these Terms, you represent that you are at least 18 years old. If you are between 13 and 17, you may use the Service only with the verifiable consent of a parent or legal guardian who agrees to be bound by these Terms on your behalf. If you are under 13, you must not use the Service.

3.3 **Legal capacity.** You represent that you have the legal capacity to enter into binding contracts in your jurisdiction.

3.4 **Compliance with local law.** You are solely responsible for complying with all laws applicable to you. The Service is offered globally, but you must not use it where doing so would contravene local law.

## 4. The Service

4.1 **Description.** Finventory is a personal finance tracking and visualisation tool. It allows you to record information about your financial accounts, transactions, investments, liabilities, savings goals, and net worth, and to view that information in dashboards, reports, and charts. **All data is entered manually by you.** The Service does not connect to any bank, brokerage, exchange, payment provider, or other financial institution, and does not aggregate, sync, scrape, or import data from any third-party financial provider.

4.2 **Tool, not advice.** The Service is provided as a record-keeping and visualisation tool only. It is **not a financial product, financial service, fiduciary service, investment adviser, broker, agent, or money manager**. We do not hold your money. We do not execute transactions. We do not provide investment, tax, accounting, legal, or professional advice. You are solely responsible for your financial decisions.

4.3 **Estimates and calculations.** Any calculation, projection, return rate, internal rate of return, tax estimate, or report generated by the Service is based on the data you enter and on standard formulas. Such outputs are provided for your convenience only and must not be relied upon as accurate, complete, or fit for any particular purpose. You are responsible for verifying all calculations independently and for consulting a qualified professional before making financial, tax, or legal decisions.

## 5. Account Registration

5.1 **Accuracy.** You agree to provide true, accurate, current, and complete information during registration and to keep that information up to date.

5.2 **Email verification.** Account creation requires email verification through a one-time passcode (OTP) sent to the email address you provide. By submitting an email address you confirm that the address is yours and that you have authority to receive communications at it.

5.3 **Credentials.** You are responsible for safeguarding your password and for any activity that occurs under your Account. Choose a strong password and do not share it. Notify us immediately at security@zynxtech.in if you become aware of any unauthorised use of your Account.

5.4 **One Account per person.** Each individual may hold only one personal Account. We reserve the right to merge or close duplicate Accounts.

## 6. User Obligations

You agree that you will:

- Provide accurate information when creating and maintaining your Account.
- Use the Service only for your own personal, non-commercial financial record-keeping, unless we expressly permit otherwise in writing.
- Comply with all applicable laws, regulations, and these Terms.
- Maintain the security of your Account credentials.
- Take regular backups of important data using any export functionality we provide.
- Notify us promptly of any errors, security incidents, or unauthorised access.

## 7. Acceptable Use

The Service is offered "as is" for personal use. You may:

- Record and track your own financial information.
- Generate reports, charts, and analyses for your own use.
- Set up recurring entries, reminders, and notifications.
- Export your own data to standard formats where supported.

## 8. Prohibited Conduct

You must not, and must not allow any other person to:

- Use the Service to record, store, or process information that is not your own without lawful authority.
- Use the Service for any unlawful purpose, including money laundering, terrorist financing, fraud, or evasion of taxes or regulation.
- Reverse-engineer, decompile, disassemble, or attempt to derive the source code of the Service, except to the extent expressly permitted by applicable law.
- Probe, scan, or test the vulnerability of any system or network connected to the Service without our prior written consent.
- Interfere with or disrupt the integrity or performance of the Service.
- Bypass any access control, rate limit, throttle, or security measure.
- Use any robot, spider, crawler, scraper, or other automated means to access the Service.
- Resell, sublicense, redistribute, or commercialise the Service.
- Upload viruses, malware, or any code intended to harm the Service or other users.
- Misrepresent your identity or impersonate any person or entity.
- Use the Service in a way that violates the rights of others, including intellectual property, privacy, and publicity rights.
- Enter government identity numbers (such as Aadhaar, PAN, SSN, passport numbers), full bank account numbers, full card numbers, CVV codes, net-banking credentials, or biometric data anywhere in the Service. The Service is not designed to store such data and you accept full responsibility for any harm arising from doing so.

## 9. User Content and Data

9.1 **Ownership.** You retain all rights to the Content you submit. We claim no ownership over the financial records you enter.

9.2 **Limited licence to us.** You grant us a worldwide, non-exclusive, royalty-free licence to host, store, process, transmit, copy, back up, display, and otherwise use your Content **strictly for the purpose of providing, securing, supporting, and improving the Service to you**. This licence terminates when you delete your Account, except to the extent we are required by law to retain certain records (see Section 11.7).

9.3 **Responsibility.** You are solely responsible for the accuracy, legality, completeness, and quality of the Content you submit. We do not verify, audit, or independently confirm any data you enter.

9.4 **Backups.** While we take commercially reasonable steps to back up data, you are responsible for maintaining your own copies of important records.

## 10. Important Disclaimers

**No financial advice.** The Service is informational and organisational only. Nothing displayed by the Service — including projections, returns, tax estimates, asset allocations, retirement projections, "what-if" scenarios, or comparisons of investment instruments — constitutes financial, investment, tax, legal, accounting, or other professional advice. **Always consult a qualified, licensed professional before making any financial decision.**

**No guarantees.** Past performance is not indicative of future results. Any future-looking calculation produced by the Service is an estimate based on assumptions you provide and is not a prediction or guarantee.

**No custody.** We do not hold, custody, transfer, or have access to any of your money, assets, or accounts at any financial institution.

**Manual entry.** All data in the Service is entered manually by you. We do not auto-sync, scrape, or import data from any bank, broker, exchange, payment provider, or financial aggregator. Errors in your data entry will result in incorrect outputs.

**Tax calculations.** Any tax-related computation provided by the Service (including but not limited to capital gains, House Rent Allowance, regime comparisons, and Tax Deducted at Source estimates) is a simplified illustration only. Tax law is complex and changes frequently. You must consult a qualified tax adviser before relying on any tax figure for filing or planning purposes.

**India-specific instruments.** The Service supports record-keeping for Indian financial instruments such as PPF, EPF, NPS, SSY, SCSS, NSC, KVP, SGB, ULIPs, and others. The classifications, return assumptions, and tax treatment used by the Service may not reflect the most current rules. You are responsible for verifying instrument-specific terms with the relevant scheme operator or financial institution.

## 11. Privacy and Data Protection

This Section forms our **Privacy Policy** and applies to all Personal Data we process about you. We aim to comply with the EU/UK General Data Protection Regulation, India's Digital Personal Data Protection Act, 2023, and any other privacy laws applicable to us, where each applies.

### 11.1 Data Controller

ZynxTech is the data controller for the Personal Data we process about you in connection with the Service. You can contact us about data-protection matters at:

- **Privacy / Data Protection Officer:** privacy@zynxtech.in
- **Postal address:** [ZynxTech postal address — to be inserted by the operator]

### 11.2 What We Collect

We collect and process the following categories of Personal Data:

**Account data:**

- Email address, first name, last name, default currency, default timezone.
- Hashed password (we never store or log your plaintext password).
- Email verification status, password change history (timestamp only), welcome email status, and your acceptance record for these Terms (version and timestamp).

**Financial Content (entered by you):**

- Account names and types, institution names, balances, currency, and the **last four digits of any account number you choose to record**. We never collect full account numbers, routing numbers, sort codes, IBANs, card numbers, CVV codes, or banking credentials.
- Transactions: amounts, dates, descriptions, notes, categories, status, references.
- Investments: holding name, type, principal, current value, return rate, units, prices, dates, provider name.
- Liabilities: type, principal, current balance, interest rate, EMI, lender name, payment account.
- Goals: name, target amount, target date, current progress, linked records.
- Net worth snapshots and aggregated reports derived from the above.

**Technical data:**

- IP address (recorded on signup, login, OTP request, password reset, terms acceptance, and significant audit events).
- Browser user-agent string.
- Session identifiers (refresh-token JTI), device information.
- Request timestamps and audit logs of significant actions.

**We do not collect:**

- Full bank account numbers, card numbers, CVV codes, or net-banking credentials.
- Government identity numbers such as Aadhaar, PAN, SSN, or passport numbers.
- Biometric data.
- Geolocation data beyond the approximate location implied by your IP address.

### 11.3 Lawful Basis (GDPR Article 6)

Where the GDPR applies, we process your Personal Data on the following lawful bases:

- **Contract (Art. 6(1)(b)):** to create your Account and to provide the Service that you request, including storing the financial records you enter.
- **Legitimate interests (Art. 6(1)(f)):** to keep the Service secure, prevent fraud and abuse, monitor performance, and improve the Service. We balance these interests against your rights and expectations.
- **Legal obligation (Art. 6(1)(c)):** to comply with applicable laws, including responding to lawful requests from authorities.
- **Consent (Art. 6(1)(a)):** for any processing not covered by the bases above. Where we rely on consent, you may withdraw it at any time without affecting the lawfulness of processing carried out before withdrawal.

### 11.4 How We Use Your Data

We process your Personal Data to:

- Create and manage your Account.
- Authenticate you and protect your Account from unauthorised access.
- Store and display the financial Content you enter.
- Send transactional emails — including verification codes, password resets, account notifications, and the welcome email.
- Maintain audit logs of significant actions for security, compliance, and dispute resolution.
- Detect, investigate, and prevent fraud, abuse, and security incidents.
- Comply with our legal obligations.
- Communicate with you about the Service when necessary.

We do not use your Personal Data for advertising, profiling, or automated decision-making that produces legal or similarly significant effects on you.

### 11.5 Data Sharing

We do not sell your Personal Data. We share data only with:

- **Microsoft Corporation** — for transactional email delivery via the Microsoft Graph API. Microsoft acts as a sub-processor and processes the recipient's email address and the message content (which contains your name and a verification code or notification text).
- **Hosting and infrastructure providers** — to host the Service and store your data. Our infrastructure providers process data only on our instructions and under contractual data-protection commitments.
- **Professional advisers** — such as auditors, lawyers, and accountants, where required.
- **Authorities** — where we are compelled by law, court order, or other valid legal process.
- **In a corporate event** — such as a merger, acquisition, or sale of assets, in which case the recipient must honour the commitments in this Privacy Policy.

### 11.6 International Transfers

Our hosting and email infrastructure may process data in countries outside your country of residence, including India, the European Economic Area, the United Kingdom, and the United States. Where personal data of EU/UK residents is transferred outside the EEA/UK, we rely on appropriate safeguards under GDPR Article 46, including the European Commission's Standard Contractual Clauses, where required.

### 11.7 Data Retention

- **Active Account data:** retained for as long as your Account is active.
- **Financial Content:** retained for as long as your Account is active. You may delete individual records using the in-app controls. Deleted records are soft-deleted and removed from your dashboard, but a record of the deletion is preserved in the audit log.
- **Audit logs:** retained for up to seven (7) years from the date of the logged event for security, fraud-prevention, and legal-compliance purposes.
- **Account closure:** when you close your Account, your active financial Content will be permanently deleted within thirty (30) days, except to the extent we are required to retain it by law (in which case we will isolate and protect it).
- **Backups:** backup copies may persist for up to ninety (90) days after deletion.

### 11.8 Your Rights Under GDPR

If you are in the European Economic Area, the United Kingdom, or any jurisdiction where the GDPR applies, you have the following rights:

- **Right of access** (Art. 15) — to obtain a copy of the Personal Data we hold about you.
- **Right to rectification** (Art. 16) — to correct inaccurate or incomplete data.
- **Right to erasure** (Art. 17) — to ask us to delete your Personal Data ("right to be forgotten"), subject to legal exceptions.
- **Right to restriction** (Art. 18) — to limit how we process your data.
- **Right to data portability** (Art. 20) — to receive your data in a structured, commonly used, machine-readable format.
- **Right to object** (Art. 21) — to processing based on legitimate interests.
- **Right to withdraw consent** (Art. 7(3)) — where processing is based on consent.
- **Right to lodge a complaint** with your local data-protection authority.

To exercise any of these rights, please contact privacy@zynxtech.in. We will respond within thirty (30) days.

### 11.9 Your Rights Under India DPDPA, 2023

If you are in India, you have the following rights under Section 11 of the DPDPA:

- **Right to access** the summary of Personal Data we process about you.
- **Right to correction and erasure** of your Personal Data.
- **Right to nominate** another person to exercise your rights in case of death or incapacity.
- **Right to grievance redressal** — contact privacy@zynxtech.in. If your grievance is not addressed, you may approach the Data Protection Board of India.

### 11.10 Children

The Service is not intended for children under the age of 13. We do not knowingly collect Personal Data from children under 13. If we discover that we have collected data from a child under 13, we will delete it promptly.

### 11.11 Cookies and Local Storage

The Service uses minimal cookies and browser local storage to keep you signed in (storing JWT access and refresh tokens). We do not use third-party advertising or analytics cookies. We do not track you across other websites.

## 12. Security

12.1 We employ commercially reasonable technical and organisational measures to protect your Personal Data, including:

- HTTPS / TLS encryption in transit.
- Hashed and salted password storage (we never store plaintext passwords).
- Hashed one-time passcodes (we never store plaintext OTPs).
- Throttling, lockouts, and rate-limiting on authentication endpoints.
- A maximum of two (2) concurrent active sessions per Account.
- Audit logging of significant actions.
- Soft-delete and recovery windows for accidentally deleted records.

12.2 No system can be guaranteed to be 100% secure. You acknowledge that you provide your Content at your own risk and agree that we are not liable for unauthorised access caused by factors beyond our reasonable control.

12.3 In the event of a personal data breach affecting you, we will notify the relevant supervisory authority within 72 hours where required by law and will notify you without undue delay where the breach is likely to result in a high risk to your rights and freedoms.

## 13. Intellectual Property

13.1 **Our IP.** The Service, including its software, design, branding, logos, text, graphics, and interfaces, is owned by ZynxTech or its licensors and is protected by copyright, trademark, and other intellectual-property laws. We grant you a personal, limited, non-exclusive, non-transferable, revocable licence to use the Service strictly in accordance with these Terms.

13.2 **Feedback.** If you provide us with feedback, suggestions, or ideas about the Service, you grant us a perpetual, royalty-free, worldwide licence to use them without restriction.

13.3 **Trademarks.** "Finventory" and "ZynxTech" are trademarks of ZynxTech. You may not use them without our prior written permission.

## 14. Service Availability

14.1 We will use commercially reasonable efforts to keep the Service available, but we do not warrant uninterrupted, error-free, or fault-free operation. The Service may be temporarily unavailable due to maintenance, updates, or factors beyond our control.

14.2 We may modify, suspend, or discontinue any feature of the Service at any time, with or without notice. We will provide reasonable notice for material changes that affect your use of the Service.

14.3 We provide no service-level guarantee or uptime commitment unless explicitly agreed in a separate written contract.

## 15. Termination

15.1 **By you.** You may close your Account at any time using in-app controls or by contacting support@zynxtech.in.

15.2 **By us.** We may suspend or terminate your Account, with or without notice, if you breach these Terms; if we are required to do so by law or court order; if your conduct creates security, legal, or reputational risk to us or other users; or if the Service is discontinued.

15.3 **Effect of termination.** On termination, your right to access the Service ends immediately. Sections of these Terms that by their nature should survive termination — including Sections 9, 10, 11, 13, 16, 17, 18, 20, and 21 — will continue in effect.

## 16. Disclaimer of Warranties

TO THE FULLEST EXTENT PERMITTED BY APPLICABLE LAW, THE SERVICE IS PROVIDED **"AS IS"** AND **"AS AVAILABLE"**, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO IMPLIED WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, NON-INFRINGEMENT, TITLE, ACCURACY, AND COMPLETENESS. WE DO NOT WARRANT THAT THE SERVICE WILL MEET YOUR REQUIREMENTS, BE UNINTERRUPTED, SECURE, OR ERROR-FREE; THAT DEFECTS WILL BE CORRECTED; OR THAT THE SERVICE OR ITS SERVERS ARE FREE OF VIRUSES OR OTHER HARMFUL COMPONENTS. ANY MATERIAL DOWNLOADED OR OTHERWISE OBTAINED THROUGH THE SERVICE IS DONE AT YOUR OWN RISK. NOTHING IN THESE TERMS EXCLUDES OR LIMITS ANY WARRANTY OR LIABILITY THAT CANNOT LAWFULLY BE EXCLUDED OR LIMITED.

## 17. Limitation of Liability

17.1 TO THE FULLEST EXTENT PERMITTED BY APPLICABLE LAW, IN NO EVENT WILL ZYNXTECH, ITS DIRECTORS, OFFICERS, EMPLOYEES, AGENTS, OR LICENSORS BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, EXEMPLARY, OR PUNITIVE DAMAGES, INCLUDING BUT NOT LIMITED TO LOSS OF PROFITS, REVENUE, GOODWILL, USE, DATA, OR OTHER INTANGIBLE LOSSES, ARISING OUT OF OR IN CONNECTION WITH THE SERVICE, EVEN IF WE HAVE BEEN ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.

17.2 OUR TOTAL CUMULATIVE LIABILITY TO YOU FOR ALL CLAIMS ARISING OUT OF OR RELATING TO THE SERVICE OR THESE TERMS, WHETHER IN CONTRACT, TORT, NEGLIGENCE, STRICT LIABILITY, OR OTHERWISE, SHALL NOT EXCEED THE GREATER OF (A) THE AMOUNT YOU PAID US IN THE TWELVE (12) MONTHS PRECEDING THE EVENT GIVING RISE TO THE LIABILITY, OR (B) ONE THOUSAND INDIAN RUPEES (Rs. 1,000).

17.3 The limitations and exclusions in this Section 17 do not apply to liability that cannot be excluded or limited under applicable law, including (where applicable) fraud, gross negligence, wilful misconduct, death or personal injury caused by negligence, or any liability that cannot be excluded or limited under consumer-protection law.

## 18. Indemnification

You agree to defend, indemnify, and hold harmless ZynxTech and its directors, officers, employees, agents, and affiliates from and against any and all claims, damages, obligations, losses, liabilities, costs, and expenses (including reasonable legal fees) arising out of or in connection with: (a) your use of the Service; (b) your breach of these Terms; (c) your violation of any law or third-party right; or (d) any Content you submit to the Service.

## 19. Modifications to the Service and to these Terms

19.1 We may modify these Terms from time to time. When we do, we will update the "Version" and "Effective Date" at the top of this document and notify you through the Service or by email.

19.2 If a change is material, we will require you to accept the new Terms before continuing to use the Service.

19.3 If you do not accept a modification, your sole remedy is to close your Account.

## 20. Governing Law and Jurisdiction

20.1 These Terms are governed by and construed in accordance with the laws of India, without regard to its conflict-of-laws principles.

20.2 Subject to Section 21, you and we agree to submit to the exclusive jurisdiction of the courts of [city — to be inserted by the operator, e.g. Bengaluru], India for any dispute that is not resolved through the dispute-resolution procedure in Section 21.

20.3 Nothing in this Section 20 limits the rights of consumers under the mandatory consumer-protection laws of their country of residence.

## 21. Dispute Resolution

21.1 **Good-faith negotiation.** In the event of any dispute, claim, or controversy arising out of or in connection with these Terms, the parties shall first attempt to resolve it through good-faith negotiations. Either party may initiate negotiations by sending a written notice to the other.

21.2 **Mediation and arbitration.** If negotiations do not resolve the dispute within thirty (30) days, either party may refer the dispute to mediation, and failing mediation, to binding arbitration in accordance with the Arbitration and Conciliation Act, 1996 (India). The seat of arbitration shall be [city — to be inserted]. The proceedings shall be conducted in English. The decision of the arbitrator shall be final and binding.

21.3 **Injunctive relief.** Notwithstanding the above, either party may seek injunctive or equitable relief in court at any time to protect its intellectual-property rights, confidential information, or to enforce restrictions on use of the Service.

## 22. Force Majeure

We are not liable for any delay or failure to perform our obligations under these Terms caused by events beyond our reasonable control, including but not limited to acts of God, war, terrorism, civil unrest, government action, pandemic, internet or power outage, denial-of-service attacks, or failure of upstream service providers.

## 23. Severability

If any provision of these Terms is held to be invalid, illegal, or unenforceable by a court of competent jurisdiction, the remaining provisions shall continue in full force and effect. The invalid provision shall be modified to the minimum extent necessary to make it valid and enforceable.

## 24. Entire Agreement

These Terms (together with any documents expressly incorporated by reference) constitute the entire agreement between you and ZynxTech with respect to the Service and supersede all prior agreements, understandings, or representations, whether written or oral.

## 25. Assignment

You may not assign or transfer your rights or obligations under these Terms without our prior written consent. We may assign our rights and obligations under these Terms in connection with a merger, acquisition, sale of assets, or operation of law without your consent.

## 26. Contact Us

For any questions about these Terms or the Service, please contact us at:

- **General support:** support@zynxtech.in
- **Privacy and data protection:** privacy@zynxtech.in
- **Security incidents:** security@zynxtech.in
- **Postal address:** [to be inserted by the operator]

---

**Acknowledgement.** By ticking the "I have read and accept the Terms of Service and Privacy Policy" box and clicking **"I Agree"**, you acknowledge that you have read this document in full, that you understand its contents, and that you accept these Terms as a binding legal agreement.
"""
