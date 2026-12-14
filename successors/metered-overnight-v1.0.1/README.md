# Overnight battery operation on consecutive metered days

The [registered comparison](../metered-overnight-v1/README.md)
now supplies the [documented initial rule threshold](deviation.md)
as an explicit protocol field.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
