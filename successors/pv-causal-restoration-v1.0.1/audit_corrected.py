"""Reconstruct the complete causal study and verify the correction boundary."""

import sys

from run_corrected import FIRST, HERE, bind, need, read


def main():
    plan=read(HERE/"protocol.json")
    _,bound=bind(plan)
    current=read(HERE/"results/study.json")
    before=read(FIRST/"results/study.json")
    counts=current.pop("correction")
    current.update(version=before["version"],freeze_sha256=before["freeze_sha256"])
    updated=changed=0
    for label,arms in current["by_gate"].items():
        for arm,group in arms.items():
            for actual,original in zip(group["rows"],before["by_gate"][label][arm]["rows"],strict=True):
                new,old=actual["levels"]["1"],original["levels"]["1"]
                if "causal_witnesses" in new:
                    one,two=new["causal_witnesses"],old["causal_witnesses"]
                    changed+=one["early_low"]!=two["early_low"]
                    updated+=1
                    one["early_low"]=two["early_low"]
    need(current==before and counts=={
        "parent_result_sha256":plan["parent_result_sha256"],
        "regenerated_early_low_ledgers":updated,"ledgers_with_changed_values":changed},
        "only ascending witness ledgers and version provenance changed")

    sys.path.insert(0,str(FIRST))
    try:
        import audit_causal as independent
    finally:
        sys.path.pop(0)
    # Route the unchanged independent algorithm to the corrected evidence.
    original_path,original_bind=independent.HERE,independent.bind
    try:
        independent.HERE=HERE
        independent.bind=lambda _:bound
        independent.main()
    finally:
        independent.HERE,independent.bind=original_path,original_bind


if __name__=="__main__":
    main()
