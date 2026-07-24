import React from "react";
import { useSelector } from "react-redux";

function severityClass(sev) {
  if (!sev) return "neutral";
  const s = sev.toLowerCase();
  if (s === "critical") return "severity-critical";
  if (s === "major") return "severity-major";
  if (s === "minor") return "severity-minor";
  return "neutral";
}

export default function RiskAssessmentPanel() {
  const c = useSelector((s) => s.complaint.data);

  const hasAssessment = c.severity || c.next_action || c.ai_summary;
  let duplicates = [];
  try {
    duplicates = c.duplicate_flag ? JSON.parse(c.duplicate_flag) : [];
  } catch {
    duplicates = [];
  }

  return (
    <div>
      <div className="form-section-title">AI Copilot Risk Assessment</div>
      {!hasAssessment ? (
        <div className="risk-card" style={{ color: "var(--text-muted)", fontSize: 13 }}>
          Risk assessment will appear here automatically once the AI Copilot processes a
          complaint (chat message or uploaded document).
        </div>
      ) : (
        <div className="risk-card">
          <div className="risk-badges">
            {c.severity && (
              <span className={`badge ${severityClass(c.severity)}`}>Severity: {c.severity}</span>
            )}
            {c.priority && <span className="badge neutral">Priority: {c.priority}</span>}
            {c.risk_score && <span className="badge neutral">Risk Score: {c.risk_score}/10</span>}
            {c.regulatory_reportable && (
              <span
                className={`badge ${c.regulatory_reportable.toLowerCase() === "yes" ? "reportable-yes" : "reportable-no"}`}
              >
                Regulatory Reportable: {c.regulatory_reportable}
              </span>
            )}
          </div>

          {c.next_action && (
            <div className="risk-row">
              <b>Next Action:</b> {c.next_action}
            </div>
          )}
          {c.ai_rationale && (
            <div className="risk-row">
              <b>Rationale:</b> {c.ai_rationale}
            </div>
          )}
          {c.root_cause_suggestion && (
            <div className="risk-row">
              <b>Root Cause Suggestion:</b> {c.root_cause_suggestion}
            </div>
          )}
          {c.capa_recommendation && (
            <div className="risk-row">
              <b>CAPA Recommendation:</b> {c.capa_recommendation}
            </div>
          )}
          {c.completeness_status && (
            <div className="risk-row">
              <b>Completeness Check:</b> {c.completeness_status}
            </div>
          )}
          {c.ai_summary && (
            <div className="risk-row">
              <b>Summary:</b> {c.ai_summary}
            </div>
          )}
          {duplicates.length > 0 && (
            <div className="risk-row" style={{ color: "var(--danger)" }}>
              <b>Possible Duplicate:</b> {duplicates.length} earlier complaint(s) found for this
              product/batch.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
