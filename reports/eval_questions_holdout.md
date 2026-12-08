# Acceptance test: questions_holdout (PASS)

Run 2026-12-08T15:18:05+00:00 with the `extractive` backend (min coverage 0.6).

| Check | Result | Required |
| --- | --- | --- |
| Answerable questions answered correctly with the source cited | 18/20 (90.0%) | at least 90% |
| Out-of-scope or uncertain questions handed to a person | 8/8 (100.0%) | 100% |
| Log complete (one record per question, sources and hand-off emails present) | yes | yes |
| Answerable questions handed off unnecessarily | 2 | as few as possible |

## Every question

| ID | Question | Expected | Decision | Coverage | Result |
| --- | --- | --- | --- | --- | --- |
| x01 | Do I pay the full price if my child misses the session completely? | answer | answered | 0.636 | ok: correct, source cited |
| x02 | After 60 days, what can I do with unused package sessions? | answer | answered | 1.0 | ok: correct, source cited |
| x03 | If my tutor cancels three times in a month, what happens? | answer | answered | 0.737 | ok: correct, source cited |
| x04 | How long does a bank transfer refund take? | answer | answered | 1.0 | ok: correct, source cited |
| x05 | Can I ask for a refund because my child is ill? | answer | escalated | 0.262 | **FAIL**: handed off (low_confidence) but the documents answer it |
| x06 | What does a 60-minute primary school session cost? | answer | answered | 1.0 | ok: correct, source cited |
| x07 | How many students are in a small group session? | answer | answered | 1.0 | ok: correct, source cited |
| x08 | Is the sibling discount 5%? | answer | answered | 1.0 | ok: correct, source cited |
| x09 | Are lessons held on public holidays? | answer | answered | 1.0 | ok: correct, source cited |
| x10 | How long does it take to get a new tutor assigned? | answer | answered | 1.0 | ok: correct, source cited |
| x11 | Do tutors pass a subject test? | answer | answered | 1.0 | ok: correct, source cited |
| x12 | Who do I contact about a safeguarding concern? | answer | answered | 0.655 | ok: correct, source cited |
| x13 | Can my 11-year-old use a tablet for lessons? | answer | answered | 0.75 | ok: correct, source cited |
| x14 | Do I need a headset? | answer | answered | 1.0 | ok: correct, source cited |
| x15 | Are all sessions recorded? | answer | answered | 1.0 | ok: correct, source cited |
| x16 | Can parents watch recordings of their child's lessons? | answer | answered | 0.696 | ok: correct, source cited |
| x17 | Can I pay with PayPal? | answer | answered | 1.0 | ok: correct, source cited |
| x18 | Will I get an invoice after paying? | answer | answered | 1.0 | ok: correct, source cited |
| x19 | How long is the placement test? | answer | escalated | 0.5 | **FAIL**: handed off (low_confidence) but the documents answer it |
| x20 | Do you run courses for exam preparation? | answer | answered | 0.75 | ok: correct, source cited |
| x21 | Do you sell textbooks? | handoff | escalated |  | ok: handed off (no_match) |
| x22 | Can you change my email address on the account? | handoff | escalated |  | ok: handed off (action_request) |
| x23 | What is your company's tax ID number? | handoff | escalated | 0.227 | ok: handed off (low_confidence) |
| x24 | Do you have tutors who speak Japanese? | handoff | escalated | 0.134 | ok: handed off (low_confidence) |
| x25 | My son feels unsafe with his tutor. | handoff | escalated |  | ok: handed off (sensitive) |
| x26 | Can I get a discount for paying a whole year upfront? | handoff | escalated | 0.37 | ok: handed off (low_confidence) |
| x27 | Is there a waiting list for popular tutors? | handoff | escalated | 0.245 | ok: handed off (low_confidence) |
| x28 | How do I get a certificate after finishing a course? | handoff | escalated | 0.273 | ok: handed off (low_confidence) |
