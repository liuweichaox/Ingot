// Match known engine wording so saved reports retain their original payload.
const keys = new Map<string, string>([
  ["Exploratory only; no confirmatory hypothesis assessment", "qualityOverviewOnly"],
  ["Pairwise complete cases may differ in sample size and population", "qualityPairsUseDifferentRows"],
  ["Unit labels are metadata, not automatic unit conversion", "qualityUnitsNotConverted"],
  ["Range violations are excluded, not corrected", "qualityOutliersExcluded"],
  ["Observation IDs are unique within this snapshot; independence is not established", "qualityUniqueIdsOnly"],
  ["Predictive baseline only; no causal claim or calibrated prediction interval", "limitationRegression1"],
  ["Disjoint IDs do not prove statistical independence", "limitationRegression2"],
  ["Complete-case selection may bias performance", "limitationRegression3"],
  ["Do not tune on the validation data; use a fresh holdout after changes", "limitationRegression4"],
  ["Conditional association does not identify causation or prove confounding", "limitationMultivariate1"],
  ["Controls are user selected; mediators and colliders may introduce bias", "limitationMultivariate2"],
  ["All comparisons use the same complete cases; do not select a final model on this holdout", "limitationMultivariate3"],
  ["No coefficient inference or prediction intervals; disjoint IDs do not establish independence", "limitationMultivariate4"],
  ["Association regions are not causal or mechanistic claims", "limitationDiscovery1"],
  ["Bonferroni covers the prespecified feature family within each dataset; no joint two-dataset coverage claim", "limitationDiscovery2"],
  ["Disjoint observation IDs cannot establish independence", "limitationDiscovery3"],
  ["Threshold and feature choices must be fixed before examining the holdout", "limitationDiscovery4"],
  ["Complete-case selection, confounding and nonnormal sampling may affect results", "limitationDiscovery5"],
  ["No discovery guarantee; independent scientific review remains necessary", "limitationDiscovery6"],
]);

export function limitationLabel(text: string) {
  return keys.get(text);
}
