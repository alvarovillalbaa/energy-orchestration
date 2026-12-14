# Charge and discharge sizing at the verified TalTech dispatch rating

This study combines EN-01's fixed 100-run dispatch witness with EN-02's
charge-window and robust discharge results. It asks for the least parallel
count of two-cell strings that clears all three resource requirements.

The dispatch uses constant AC limits and AC-deliverable stock. Charge
windows contribute enough terminal power after 90% charge conversion and
match integrated current in each five-second half. The discharge proof
uses a single cutoff setting across equivalent persistence from 0 to 2 s
and across the stated common offset, with 90% discharge conversion. For
counts above those directly screened, a verified per-string discharge
profile can be replicated at the same rate under the even-sharing model.

The fixed stock requirement sizes the existing dispatch witness. A separate
count interval allows a future dispatch with lower stock. Power, work and
window data come from separately reconstructed observations. The joined
screen assumes the charge cap stays available when requested and leaves
instantaneous series current and state-dependent pack delivery unverified.

```sh
python3.12 -B successors/solar-hakadi-bidirectional-v1/run_join.py replay --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
python3.12 -B successors/solar-hakadi-bidirectional-v1/run_join.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
