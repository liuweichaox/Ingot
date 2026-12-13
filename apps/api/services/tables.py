"""Numeric CSV inputs and industrial partition checks for the workbench."""
from hashlib import sha256
from ingot_data.table import Schema, Variable, parse_table
from ingot_industrial.splitting import PARTITION_COLUMNS, validate_identifier_partition


def dataset_body(request, table):
    # Source classification is part of the stored identity.
    identity = sha256((table.snapshot_id + ":" + request.source_kind).encode()).hexdigest()
    return {**request.model_dump(), "id": identity, "snapshot_id": table.snapshot_id,
            "raw_sha256": table.ref.sha256, "schema_sha256": table.schema.digest,
            "row_count": len(table.rows)}


def schema_for(dataset):
    return Schema(dataset["observation_id"], tuple(Variable(**v) for v in dataset["variables"]))


def read_table(dataset):
    schema = schema_for(dataset)
    table = parse_table(dataset["csv_text"].encode("utf-8"), schema, identifier_columns=PARTITION_COLUMNS)
    if not 1 <= len(table.rows) <= 10000:
        raise ValueError("Expected 1 to 10000 observations")
    return table


class PartitionError(ValueError):
    def __init__(self, code, detail, **context):
        super().__init__(detail)
        self.code = code
        self.context = context


def check_partitions(training, validation):
    if training.ref.sha256 == validation.ref.sha256 or set(training.ids) & set(validation.ids):
        raise PartitionError("observation_overlap", "Training and validation observations must not overlap")
    left, right = dict(training.identifiers), dict(validation.identifiers)
    if left.keys() != right.keys():
        side, columns = ("validation", left.keys() - right.keys()) if left.keys() - right.keys() else ("training", right.keys() - left.keys())
        raise PartitionError("partition_columns_missing",
                             "Training and validation must provide the same partition identifier columns",
                             side=side, columns=", ".join(sorted(columns)))
    for field, values in left.items():
        train_ids, validation_ids = set(values), set(right[field])
        try:
            validate_identifier_partition(field, train_ids, validation_ids)
        except ValueError as error:
            code = "partition_identifier_blank" if "" in train_ids or "" in validation_ids else "partition_overlap"
            raise PartitionError(code, str(error), column=field) from error
    return list(left)
