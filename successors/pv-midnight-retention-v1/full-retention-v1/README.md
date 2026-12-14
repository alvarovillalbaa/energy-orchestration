# The complete midnight retention interval

Extend the parent inverse from retention `[0.5, 1]` to
`[0, 1]`. Hold all charge conversion slices, commitments,
standby powers, capacity and summary arms fixed.

At zero retention every day after a connected midnight starts
empty. The first day of each observed run can still receive its
minimum prefix reserve. Arbitrary order eventually starts every
profile empty. Check the within-day capacity and the appropriate
prefix requirements directly at zero.

If zero fails and the parent admitted one half, the missing
observed threshold lies in `(0, 0.5]`. Bisect using exact
rationals. The arbitrary-order threshold has a closed form. It
is the larger of the maximum prefix reserve divided by the
worst saturated closing stock and by that reserve plus the
least daily net gain. If zero is feasible, retain the exact
zero threshold without division. Keep original brackets
and failure outcomes above one half.

Report the minimum supplied opening reserves at each verified
upper endpoint, together with the active arbitrary-order
condition. For an observed run the enclosure keeps one
known-feasible and one known-infeasible end unless the exact
zero endpoint is feasible.

This is the inverse of an authored proportional midnight
debit on the original TalTech catalogue. It leaves measured
self-discharge and prospective storage operation open.
