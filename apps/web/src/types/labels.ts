export const methods: Record<string, string> = {
  profile: "dataQuality",
  regression: "linearRegression",
  multivariate: "multivariateAnalysis",
  hypotheses: "hypothesisDiscovery",
  experiment_design: "experimentProposal",
  experiment_review: "experimentReview",
  experiment_feedback: "experimentFeedback",
  training_update: "trainingDataUpdate",
  ai_suggestion: "modelSuggestionNotEvidence",
  ai_review: "modelPlanReview",
  ai_execution: "modelPlanExecution",
};

export const sourceLabel = (source: string) => source === "synthetic" ? "syntheticData" : "userProvided";

const resultLabels = new Map([
  ["queued", "queued"],
  ["running", "running"],
  ["cancelled", "cancelled"],
  ["interrupted", "interrupted"],
  ["completed", "completed"],
  ["failed", "failed"],
  ["paused", "paused"],
  ["pending", "pending"],
  ["accepted", "accepted"],
  ["rejected", "rejected"],
  ["withdrawn", "withdrawn"],
  ["training_profile", "trainingProfileTask"],
  ["validation_profile", "validationProfileTask"],
  ["discovery", "discoveryTask"],
  ["decision", "decisionTask"],
  ["literature", "literature"],
  ["dataset", "datasetKind"],
  ["computation", "computation"],
  ["protocol", "protocol"],
  ["synthetic", "syntheticData"],
  ["supports", "supports"],
  ["contradicts", "contradicts"],
  ["context", "context"],
]);

export const resultLabel = (code: string) => resultLabels.get(code) ?? code;
