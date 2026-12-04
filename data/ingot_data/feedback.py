"""Append accepted numeric feedback to a new CSV version without mutating source."""
import csv
import io
from ingot_core.artifacts import verify

def augmented_csv(table,feedback,allow_synthetic=False):
    if not verify(feedback) or feedback["body"]["capability"]["identifier"]!="ingot.scientist.experiment_feedback":
        raise ValueError("Invalid feedback artifact")
    body=feedback["body"]
    if body["inputs"]["schema_sha256"]!=table.schema.digest:
        raise ValueError("Schema mismatch")
    result=body["result"]
    if result["source_kind"]=="synthetic" and not allow_synthetic:
        raise ValueError("Synthetic feedback requires explicit synthetic dataset opt-in")
    if result["budget_exceeded"]:
        raise ValueError("Budget overrun requires separate review")
    names=[v.name for v in table.schema.variables]
    response=next(v.name for v in table.schema.variables if v.role=="response")
    seen=set(table.ids)
    out=io.StringIO(newline="")
    writer=csv.writer(out)
    writer.writerow([table.schema.observation_id,*names])
    for key,row in zip(table.ids,table.rows):
        writer.writerow([key,*row])
    for row in result["records"]:
        key=row["observation_id"]
        if key in seen:
            raise ValueError("Feedback observation already exists")
        seen.add(key)
        if row["status"]=="completed":
            values={**row["point"],response:row["response"]}
            writer.writerow([key,*[values[n] for n in names]])
    return out.getvalue()
