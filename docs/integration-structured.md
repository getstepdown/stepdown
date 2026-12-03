# Finite structured outputs

`examples/13_structured.py` defines an intent enum, priority enum and needs-human
boolean, with a fake JSON teacher and explicit finite `output_schema`.
It requests **joint** certification: disagreement means any complete-object
mismatch, not a separate free risk allowance for every field. Parsed route output
is checked against the teacher and a real local route is required.
The API keeps JSON as canonical strings; the example does not pretend
that every route returns a Python dictionary. Free-form text and arbitrary nested JSON remain outside the
finite schema illustrated here. No live provider or model download is involved.
