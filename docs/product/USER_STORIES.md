# User Stories

Each story names its requirements. Acceptance criteria are in [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md).

| ID | As a | I want to | So that | Requirements |
| --- | --- | --- | --- | --- |
| US-01 | new user | sign in and create a workspace | my work is separate from others' | FR-0101, FR-0102 |
| US-02 | owner | invite members with a role | only reviewers can approve | FR-0102, SEC-02 |
| US-03 | admin | see and control models and providers | no data leaves without permission | FR-0104, SEC-07 |
| US-04 | researcher | see recent cases, running jobs and pending reviews | I know what to do next | FR-0201 |
| US-05 | researcher | create a pseudonymous case and add files | related material stays together | FR-0301, FR-0302 |
| US-06 | researcher | be told why a file was rejected | I can fix it | SEC-04, SAFE-02 |
| US-07 | researcher | get laboratory values from a scanned report | I do not retype them | FR-0401, FR-0402, FR-0404 |
| US-08 | reviewer | click a value and see where it was read | I can check it at once | FR-0405 |
| US-09 | reviewer | see which regions could not be read | I do not assume they were empty | SAFE-03 |
| US-10 | researcher | run a chest X-ray through a named model | I get observations I can trace | FR-0501, FR-0502 |
| US-11 | reviewer | toggle the explanation overlay and read its limits | I do not over-trust a heat map | FR-0503, FR-0504 |
| US-12 | educator | submit a claim and see both sides | I can teach how evidence works | FR-0601, FR-0602, SAFE-06 |
| US-13 | reviewer | know that a different run checked the claim | the generator did not mark its own work | FR-0603, SAFE-07 |
| US-14 | researcher | ask a question and get cited passages | I can read the source | FR-0701, FR-0702 |
| US-15 | researcher | be told when evidence is insufficient | I do not rely on a guess | SAFE-04 |
| US-16 | researcher | see document and image observations together | I notice agreement and conflict | FR-0801, FR-1002 |
| US-17 | researcher | compare measurements over time | I see change between like and like | FR-0901 |
| US-18 | reviewer | follow a finding through the graph | I understand its support | FR-1001 |
| US-19 | AI engineer | inspect each step, cost and error of a run | I can explain and fix failures | FR-1101 |
| US-20 | researcher | watch progress and cancel | I am not left waiting | FR-1102 |
| US-21 | reviewer | approve, reject or correct a finding | only reviewed content is reported | FR-1201, SAFE-12 |
| US-22 | researcher | export a versioned report | others can check it | FR-1202 |
| US-23 | reviewer | compare CT or MRI studies | I can assess volumetric change (V2) | FR-0505, FR-0506, FR-0902 |
| US-24 | user | work by voice or in my language | the product fits my setting (V3) | FR-1304, FR-1305 |
