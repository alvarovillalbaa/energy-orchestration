# Exact import-energy value functions

The producer graph and site frames are unchanged. Write x for battery inventory
before a quarter, y after, z=y-x and D=load-renewable generation in kW. DT=1/4 h,
capacity=2 kWh, power=3 kW, and eta is the exact value of native binary64 0.9.
Mutually exclusive charge/discharge gives stage imported energy

`w(z)=max(0,DT*D+eta*z)` for z<=0,

`w(z)=max(0,DT*D+z/eta)` for z>=0.

The allowed increment interval is the existing continuous-feasibility domain:
battery bus power b lies in `[max(-3,D-grid),min(3,load+grid)]`; mapping b to z
is monotone. The upper bus bound enforces renewable-only curtailment and excludes
destroying battery discharge through fictitious curtailment. Actions retain full
service, exclusive import/export and strict capacity/terminal constraints.

For one future affine piece `v(y)=m*y+b` on closed `[L,U]`, and one cost piece
`w(z)=a*z+c` on closed `[l,u]`, the Bellman candidate at x is

`m*x+b+c + min((a+m)*z : z in [l,u] intersect [L-x,U-x])`.

Its domain is `[L-u,U-l]` intersect `[0,2]`. If a+m>=0 choose the lower feasible
z; otherwise choose the upper. Each candidate has at most two affine pieces.
The exact lower envelope over all pieces represents the quarter transition.
Four compositions give an hourly edge; a minimum over every valid outgoing
thermal edge gives the state value. Terminal thermal state is zero and terminal
battery inventory exactly one. Induction proves Bellman optimality for this
declared model when the complete recurrence and an attaining witness are checked.

Functions may be nonconvex because thermal choices are discrete. Their feasible
domains may have gaps or isolated points. Closed endpoint exceptions are retained;
convex interpolation across a gap, dropping a singleton, or mixing thermal paths
would solve a different problem. All inferred stage/future slopes lie among
0,-eta,-1/eta after the terminal point, although the implementation also tests
general affine inputs. This property bounds the line comparisons in each sweep;
it is not a justification for discarding domain restrictions.

For independent verification, each future/cost piece defines a polygon in (x,y):
`0<=x<=2`, `L<=y<=U`, `l<=y-x<=u`. Map its vertices to `(x,stage+future cost)`.
The polygon's lower boundary supplies all possible Bellman candidate pieces.
Verify that a claimed envelope is below every candidate on their domains and
is attained throughout its own domain. Checking endpoints of each affine
overlap suffices for the inequality; equal-line interval coverage and singleton
attainment prove realizability. Explicit domain-union equality proves no branch
was omitted. This is a separate derivation from choosing the sign of a+m.

Both new arms use the same exact coefficients. The old native lattice optimizer
uses floating-point operation order and tolerance checks, so its recorded costs
are a separate historical comparison. No small discrepancy is rounded into an
exact identity. All original finite failures and continuous witnesses are retained.

As context, the inspected [Kraning, Wang, Akuiyibo and Boyd storage paper (IFAC 2011)](https://web.stanford.edu/~boyd/papers/pdf/storage_opt_ifac.pdf)
models capacity, rates and storage losses in optimization. This study imports no
data, solver or performance result from it. The finite thermal choices here need
their own exact Bellman treatment; this is not a claim that the whole problem is
a single convex program, nor a new general optimization theorem.
