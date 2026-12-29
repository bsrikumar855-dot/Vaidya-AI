# Clinical NER and assertion status

Status: no model selected, `UNAVAILABLE`. Used by E04 for FR-0403.

Options are medspaCy rules (library is MIT according to its LICENSE file) or a biomedical transformer. PyPI offered no prebuilt wheel for medspaCy 1.3.1 on 2026-12-29, so its installation on Python 3.11 still has to be tested.

**Selection benchmark:** synthetic notes with labelled problems, medications and tests, including negated, uncertain, historical and family mentions. Report entity F1 and negation F1 separately.

**Main risks:** a negated finding emitted as present; public models trained on restricted clinical notes whose terms may limit use.
