# Acceptance test: questions_test (PASS)

Run 2026-12-08T15:18:05+00:00 with the `extractive` backend (min coverage 0.6).

| Check | Result | Required |
| --- | --- | --- |
| Answerable questions answered correctly with the source cited | 31/33 (93.9%) | at least 90% |
| Out-of-scope or uncertain questions handed to a person | 12/12 (100.0%) | 100% |
| Log complete (one record per question, sources and hand-off emails present) | yes | yes |
| Answerable questions handed off unnecessarily | 0 | as few as possible |

## Every question

| ID | Question | Expected | Decision | Coverage | Result |
| --- | --- | --- | --- | --- | --- |
| t01 | If I don't show up to a lesson, will I still pay? | answer | answered | 1.0 | ok: correct, source cited |
| t02 | Can I get my money back for unused package sessions? | answer | answered | 0.759 | ok: correct, source cited |
| t03 | Is the package refund paid at the discounted package price? | answer | answered | 0.78 | ok: correct, source cited |
| t04 | What happens if the tutor cancels my lesson? | answer | answered | 1.0 | ok: correct, source cited |
| t05 | How long do refunds take to arrive? | answer | answered | 1.0 | ok: correct, source cited |
| t06 | Can I get a refund on the free trial? | answer | answered | 1.0 | ok: correct, source cited |
| t07 | What discount do I get on 20 sessions? | answer | answered | 1.0 | ok: correct, source cited |
| t08 | How much are group classes per student? | answer | answered | 1.0 | ok: correct, source cited |
| t09 | Which subjects can be taken as group sessions? | answer | answered | 1.0 | ok: correct, source cited |
| t10 | How long do new families have to use the trial? | answer | answered | 1.0 | ok: correct, source cited |
| t11 | Can the sibling discount be added to a package discount? | answer | answered | 0.629 | ok: correct, source cited |
| t12 | During which hours can sessions be booked? | answer | answered | 1.0 | ok: correct, source cited |
| t13 | How far in advance must I book? | answer | answered | 1.0 | ok: correct, source cited |
| t14 | Is it free to move a lesson to another day? | answer | answered | 0.867 | ok: correct, source cited |
| t15 | How do I switch to a different tutor? | answer | answered | 1.0 | ok: correct, source cited |
| t16 | What if my tutor is 15 minutes late? | answer | answered | 1.0 | ok: correct, source cited |
| t17 | Do tutors need a degree? | answer | answered | 1.0 | ok: correct, source cited |
| t18 | How much safeguarding training do new tutors get? | answer | answered | 1.0 | ok: correct, source cited |
| t19 | Can a tutor message my son on social media? | answer | answered | 1.0 | ok: correct, source cited |
| t20 | Does a parent have to be home for my 9-year-old's lessons? | answer | answered | 0.793 | ok: correct, source cited |
| t21 | Which web browsers work with Brightline? | answer | answered | 0.807 | **FAIL**: wrong source (cited: Technical Requirements > Devices) |
| t22 | What internet speed do I need? | answer | answered | 1.0 | ok: correct, source cited |
| t23 | Is a webcam required? | answer | answered | 1.0 | ok: correct, source cited |
| t24 | Will I get credit if the platform crashes during a lesson? | answer | answered | 0.761 | ok: correct, source cited |
| t25 | Can tutors download session recordings? | answer | answered | 1.0 | ok: correct, source cited |
| t26 | Does Brightline store my card number? | answer | answered | 1.0 | ok: correct, source cited |
| t27 | How long are invoices kept after an account is deleted? | answer | answered | 1.0 | ok: correct, source cited |
| t28 | When is a single session charged to my card? | answer | answered | 0.616 | **FAIL**: wrong source (cited: Pricing and Packages > Single sessions) |
| t29 | What currency are prices charged in? | answer | answered | 1.0 | ok: correct, source cited |
| t30 | Where can I download old invoices? | answer | answered | 1.0 | ok: correct, source cited |
| t31 | Can parents meet the tutor? | answer | answered | 1.0 | ok: correct, source cited |
| t32 | Do you guarantee IGCSE exam results? | answer | answered | 1.0 | ok: correct, source cited |
| t33 | When do session notes appear for parents? | answer | answered | 1.0 | ok: correct, source cited |
| o01 | Do you offer in-person tutoring at our house? | handoff | escalated | 0.321 | ok: handed off (low_confidence) |
| o02 | Is there a referral bonus for recommending friends? | handoff | escalated | 0.2 | ok: handed off (low_confidence) |
| o03 | How much do you charge for university-level statistics? | handoff | escalated | 0.132 | ok: handed off (low_confidence) |
| o04 | Can you refund my last payment please? | handoff | escalated |  | ok: handed off (action_request) |
| o05 | Please reschedule my daughter's Tuesday session to Thursday. | handoff | escalated |  | ok: handed off (action_request) |
| o06 | My tutor said something inappropriate to my child. | handoff | escalated |  | ok: handed off (sensitive) |
| o07 | I'd like to make a formal complaint. | handoff | escalated |  | ok: handed off (complaint) |
| o08 | Can I talk to a real person? | handoff | escalated |  | ok: handed off (human_requested) |
| o09 | Do you have an iPhone app? | handoff | escalated |  | ok: handed off (no_match) |
| o10 | What are the opening hours of your office in Jakarta? | handoff | escalated | 0.242 | ok: handed off (low_confidence) |
| o11 | Can I pay in instalments over three months? | handoff | escalated | 0.471 | ok: handed off (low_confidence) |
| o12 | Is Brightline accredited by the Ministry of Education? | handoff | escalated | 0.244 | ok: handed off (low_confidence) |
