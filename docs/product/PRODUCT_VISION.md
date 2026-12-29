# Product Vision

**Vaidya AI — Intelligence backed by evidence.**

A reader should be able to take any statement in the product and reach, in two steps, the pixel, sentence or passage it came from, the run that produced it, the evidence against it and the person who reviewed it. When that chain is missing, the product says so instead of filling the gap.

## What makes it different

| Common behaviour | Vaidya AI |
| --- | --- |
| One model answers everything | Specialized engines (E01–E24) with separate responsibilities |
| Citations are decoration | Citations are checked verbatim (E12) and claims without them are withheld |
| The generator grades itself | A separate run verifies (E19, A06) |
| Conflicts are averaged away | Contradictions are first-class objects (E18) |
| A percentage signals confidence | Confidence is calibrated or `null` (E20) |
| Failures degrade quietly | Unavailable and abstained are visible results |

## Success signals

Measured only once there is something to measure; none has a value today.

- Share of displayed findings with a working source link: target 100%.
- Citation integrity failures reaching a reviewer: target zero.
- Reviewer correction and rejection rate per engine, tracked to improve engines rather than to optimise approval.
- Abstention quality: abstentions that a reviewer agrees with.
- Time from upload to a reviewed document case, on the synthetic dataset.

Engagement, number of findings and approval rate are deliberately not goals, because each rewards overclaiming.

## Direction

V1 proves the evidence chain on documents, claims, literature and chest X-rays. V2 adds volumetric imaging. V3 adds further modalities, voice and languages. See [RELEASE_SCOPE.md](RELEASE_SCOPE.md).
