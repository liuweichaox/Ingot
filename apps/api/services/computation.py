"""Typed research service functions, independent of HTTP and command parsing."""
import numpy as np
from apps.api.services.tables import check_partitions
from ingot_compute import regression, multivariate, inference
from ingot_discovery.hypotheses import Hypothesis, assess_interval, combine
from ingot_scientist.regression import regression_report
from ingot_scientist.multivariate import analyze
from ingot_scientist.discovery import discover
from ingot_scientist.profile import profile_table
from ingot_compute.profile import summarize, associations

def profile(table):
    return profile_table(table, summarize, associations)

def regress(train, validate, feature):
    return regression_report(train, validate, feature, regression.fit, regression.evaluate, regression.CAPABILITY)

def adjust(train, validate, features):
    return analyze(train, validate, features, multivariate.fit, multivariate.evaluate,
                   multivariate.diagnostics, multivariate.CAPABILITY, {"numpy": np.__version__})

def hypotheses(explore, validate, features, threshold):
    return discover(explore, validate, features, threshold, Hypothesis, inference.estimate,
                    assess_interval, combine, inference.CAPABILITY)


def analyze_pair(train, validate, method, features, threshold, source_kind):
    allowed = {v.name for v in train.schema.variables if v.role == "feature"}
    if not features or len(set(features)) != len(features) or not set(features) <= allowed:
        raise ValueError("Select distinct schema features")
    columns = check_partitions(train, validate)
    if method == "regression":
        if len(features) != 1:
            raise ValueError("Regression requires one feature")
        report = regress(train, validate, features[0])
    elif method == "multivariate":
        report = adjust(train, validate, tuple(features))
    elif method == "hypotheses":
        report = hypotheses(train, validate, tuple(features), threshold)
    else:
        raise ValueError("Unknown analysis method")
    return {
        "method": method, "source_kind": source_kind, "report": report,
        "independence_verified": False, "observation_overlap_checked": True,
        "partition_columns_checked": columns,
        "parameters": {"features": features, "threshold": threshold},
    }
