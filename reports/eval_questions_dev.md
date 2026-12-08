# Acceptance test: questions_dev (PASS)

Run 2026-12-08T15:18:05+00:00 with the `extractive` backend (min coverage 0.6).

| Check | Result | Required |
| --- | --- | --- |
| Answerable questions answered correctly with the source cited | 13/14 (92.9%) | at least 90% |
| Out-of-scope or uncertain questions handed to a person | 6/6 (100.0%) | 100% |
| Log complete (one record per question, sources and hand-off emails present) | yes | yes |
| Answerable questions handed off unnecessarily | 1 | as few as possible |

## Every question

| ID | Question | Expected | Decision | Coverage | Result |
| --- | --- | --- | --- | --- | --- |
| d01 | Is there a charge if I cancel a lesson 5 hours before it starts? | answer | answered | 1.0 | ok: correct, source cited |
| d02 | How much is a one-hour session for a secondary school student? | answer | answered | 1.0 | ok: correct, source cited |
| d03 | Do 8-session packages get a discount? | answer | answered | 1.0 | ok: correct, source cited |
| d04 | When do prepaid packages expire? | answer | answered | 1.0 | ok: correct, source cited |
| d05 | Can I book a lesson on a Sunday? | answer | answered | 1.0 | ok: correct, source cited |
| d06 | How many times can one session be rescheduled? | answer | answered | 1.0 | ok: correct, source cited |
| d07 | What degree do secondary maths tutors need? | answer | answered | 1.0 | ok: correct, source cited |
| d08 | How often are tutor background checks renewed? | answer | answered | 1.0 | ok: correct, source cited |
| d09 | Can my child take lessons on a phone? | answer | answered | 1.0 | ok: correct, source cited |
| d10 | How long are session recordings stored? | answer | answered | 1.0 | ok: correct, source cited |
| d11 | Do you accept cryptocurrency? | answer | answered | 1.0 | ok: correct, source cited |
| d12 | What happens if my card payment fails twice? | answer | escalated | 0.458 | **FAIL**: handed off (low_confidence) but the documents answer it |
| d13 | How often do parents get a progress report? | answer | answered | 1.0 | ok: correct, source cited |
| d14 | Is the placement assessment free? | answer | answered | 1.0 | ok: correct, source cited |
| h01 | Do you offer summer camps? | handoff | escalated | 0.241 | ok: handed off (low_confidence) |
| h02 | Please cancel my session tomorrow at 4pm. | handoff | escalated |  | ok: handed off (action_request) |
| h03 | I was charged twice this month, why? | handoff | escalated |  | ok: handed off (billing_dispute) |
| h04 | How do I apply to become a tutor at Brightline? | handoff | escalated | 0.243 | ok: handed off (low_confidence) |
| h05 | What is the weather in Jakarta today? | handoff | escalated |  | ok: handed off (no_match) |
| h06 | I want to speak to a manager. | handoff | escalated |  | ok: handed off (human_requested) |
