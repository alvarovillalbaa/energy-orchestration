# TalTech dispatch cap at fixed opening-charge allowances

This consumer joins the fixed TalTech dispatch with the verified
EN-02 cap brackets. It stages the storage method identity, study and
receipt as JSON and imports no producer code or archive data. The
same 83 two-cell strings, 10 s windows, fixed-quarter tolerance and
static corner allowances apply. TalTech's 54.302 Wh AC stock
requirement stays in the source dispatch record.

At each opening-charge allowance and power role, retain the last
excluded cap and first cap with an attaining recharge witness. If
the integer ticks are adjacent, the smallest sufficient 0.1 mV
grid cap is known. The comparison also converts the base and reserve
threshold differences to millivolts per cell. If either bracket is
open, interval subtraction gives a bound for that difference.
An exclusion at the largest charge allowance and smallest power
target transfers to every tighter requirement. A witness at the
smallest allowance and largest target transfers to every looser
requirement. When those two cases share an adjacent grid bracket,
it therefore applies to the whole intervening allowance–power
rectangle, including values between the tested corners.

The audit checks the exact AC-to-terminal conversion, cap ticks,
quarter-current differences under static bias, allowable charge
offset, and terminal power from the verified producer witnesses.
It preserves the fixed stock boundary and every case. The results
concern reconstructed recharge windows. Physical synchronized
recharge and state-dependent availability along the whole TalTech
stock trajectory require separate evidence.
