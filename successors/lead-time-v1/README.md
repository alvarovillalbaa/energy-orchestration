# EN03 perfect signal lead time v1

One new factor on the exposed two-branch model: a correct branch announcement
arrives at each integer hour0..24. Read [protocol](protocol.json) and
[derivation and limits](reference.md). Existing branch-prefix and suffix
certificates are reused in place;23 new common prefixes are captured.

`study.py capture` and `audit.py capture` require external freeze/study pins.
`replay` also requires the stored result pins and never overwrites evidence.
The unit controls use tiny synthetic cards rather than the complete matrix.
No physical controller, empirical forecast skill or new EN05 admission is
claimed. Results and the portfolio preservation receipt are linked from the
owning repository README after closure.
