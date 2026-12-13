import {ApiError} from "../services/api";

const messages: Record<string, string> = {
  example_unavailable: "exampleUnavailable",
  project_not_found: "projectNotFound",
  project_has_active_jobs: "projectHasActiveJobs",
  project_limit_reached: "projectLimitReached",
  project_fields_required: "titleAndQuestionRequired",
  dataset_not_found: "datasetNotFound",
  dataset_integrity_failure: "datasetIntegrityFailure",
  report_integrity_failure: "reportIntegrityFailure",
  not_found: "resourceNotFound",
  invalid_request: "requestInvalid",
  conflict: "requestConflict",
  observation_overlap: "observationOverlap",
  partition_overlap: "partitionOverlap",
  partition_columns_missing: "partitionColumnsMissing",
  partition_identifier_blank: "partitionIdentifierBlank",
  same_dataset_content: "sameDatasetContent",
  dataset_schema_mismatch: "datasetSchemaMismatch",
  dataset_source_mismatch: "datasetSourceMismatch",
  network_error: "networkFailure",
};

export function errorMessageKey(error: Error) {
  return error instanceof ApiError ? messages[error.code] ?? "requestFailed" : "requestFailed";
}
