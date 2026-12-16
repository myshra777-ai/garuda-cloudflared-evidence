{
  schema_version: 1,
  pull_request: {number: ($pr | tonumber), head_sha: $head, base_ref: $base},
  engine: {version: $ver},
  check: {
    governance_outcome: .governance_outcome,
    affected_entities: (.affected_entities // 0),
    by_severity: (.by_severity // {}),
    policies_evaluated: (.policies_evaluated // 0),
    net_new_violations: (.net_new_violations // 0),
    baseline_violations: (.baseline_violations // 0),
    adr_contradictions: (.adr_contradictions // 0),
    violations: (.violations // []),
    touched_files: (.touched_files // []),
    touched_symbols: (.touched_symbols // []),
    evidence_coverage: .evidence_coverage,
    impacted_entities: (.impacted_entities // []),
    impacted_entities_truncated: (.impacted_entities_truncated // false),
    receipt_hash: (.build_context.receipt_hash // ""),
    duration_ms: (.duration_ms // 0)
  }
}
