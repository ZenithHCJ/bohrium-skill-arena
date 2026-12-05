# Twenty synthetic assertion review examples

These are illustrative quality boundaries, not results or answers for any official case. Always derive the actual assertions from the actual input.

| # | Illustrative source | Extraction decision |
|---|---|---|
| 1 | A and B increased C. | Split A→C and B→C when the source asserts both independently. |
| 2 | A increased C only at 300 K. | Keep 300 K as a condition. |
| 3 | A did not increase C. | Preserve negation; do not emit positive increases. |
| 4 | A may increase C. | Preserve tentative modality. |
| 5 | A correlated with C. | Use association, not causes. |
| 6 | A caused C in the randomized experiment. | Retain experiment design and source attribution; verify actual evidence. |
| 7 | The authors hypothesize A causes C. | Record hypothesis, not established causation. |
| 8 | A exceeded B by 2 units on dataset D. | Keep comparator, difference, unit and dataset. |
| 9 | A was 2 units; B was 3 units. | Two measured properties; any comparison is a labelled derivation. |
| 10 | No significant difference was observed. | Not equivalent to equal effects or zero difference. |
| 11 | A improved accuracy but increased cost. | Split benefit and cost with shared conditions. |
| 12 | A worked for subgroup S. | Do not generalize beyond S. |
| 13 | A failed under condition X. | Retain the negative result and X. |
| 14 | A is reported by a cited prior study. | Mark secondary attribution; do not imply direct observation in this paper. |
| 15 | Table cell is 5; header is mg; note says dry weight. | Evidence must include cell, header and qualifying note. |
| 16 | Abstract says 5; Results says 6 for the same object. | Retain conflict with both locations; do not pick one silently. |
| 17 | Paper A says 5; paper B says 6 for different specimens. | Two source-scoped facts, not automatically a contradiction. |
| 18 | Dose was not reported. | Absence record, not dose=0. |
| 19 | Plot appears increasing but no underlying values are supplied. | Qualitative visual evidence only if pixels are available; do not fabricate values. |
| 20 | Formula exponent is unreadable. | Unreadable symbol with source location; no reconstruction by plausibility. |
