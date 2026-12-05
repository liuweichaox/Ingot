"""Typed research service functions, independent of HTTP and command parsing."""
import numpy as np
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
