"""Append completed experimental observations without rewriting source records."""
import csv
import io

def augmented_csv(parent, records):
    reader = csv.reader(io.StringIO(parent["csv_text"].removeprefix("\ufeff"), newline=""), strict=True)
    header = next(reader)
    original = list(reader)
    index = header.index(parent["observation_id"])
    seen = {row[index].strip() for row in original}
    response = next(v["name"] for v in parent["variables"] if v["role"] == "response")
    added = []
    for record in records:
        if record["status"] != "completed":
            continue
        identity = record["observation_id"]
        if identity in seen:
            raise ValueError("Experiment observation already exists")
        seen.add(identity)
        values = {**record["point"], response: record["response"], parent["observation_id"]: identity}
        added.append([values.get(name, "") for name in header])
    if not added:
        raise ValueError("No completed experimental observations")
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows(original)
    writer.writerows(added)
    return output.getvalue(), len(added)
