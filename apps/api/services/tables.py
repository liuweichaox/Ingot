"""Numeric CSV inputs and industrial partition checks for the workbench."""
from ingot_data.table import Schema, Variable, parse_table
from ingot_industrial.splitting import PARTITION_COLUMNS, validate_identifier_partition


def schema_for(dataset):
    return Schema(dataset["observation_id"], tuple(Variable(**v) for v in dataset["variables"]))


def read_table(dataset):
    schema = schema_for(dataset)
    table = parse_table(dataset["csv_text"].encode("utf-8"), schema, identifier_columns=PARTITION_COLUMNS)
    if not 1 <= len(table.rows) <= 10000:
        raise ValueError("Expected 1 to 10000 observations")
    return table


def check_partitions(training, validation):
    if training.ref.sha256 == validation.ref.sha256 or set(training.ids) & set(validation.ids):
        raise ValueError("Training and validation observations must not overlap")
    left, right = dict(training.identifiers), dict(validation.identifiers)
    if left.keys() != right.keys():
        raise ValueError("Training and validation must provide the same partition identifier columns")
    for field, values in left.items():
        validate_identifier_partition(field, set(values), set(right[field]))
    return list(left)
