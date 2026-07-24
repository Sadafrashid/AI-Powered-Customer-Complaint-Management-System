import React, { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { createBlankComplaint, submitComplaint } from "./store/complaintSlice";
import ComplaintForm from "./components/ComplaintForm";
import RiskAssessmentPanel from "./components/RiskAssessmentPanel";
import CopilotChat from "./components/CopilotChat";

export default function App() {
  const dispatch = useDispatch();
  const complaint = useSelector((s) => s.complaint.data);

  useEffect(() => {
    if (!complaint.id) {
      dispatch(createBlankComplaint());
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="logo-dot" />
          AIVOA &middot; Customer Complaint Management
        </div>
        <span className="status-pill">{complaint.status || "Draft"}</span>
      </header>

      <div className="main-grid">
        <section className="panel">
          <div className="panel-header">
            Log Customer Complaint
            <button
              className="btn btn-primary"
              disabled={!complaint.id}
              onClick={() => dispatch(submitComplaint(complaint.id))}
            >
              Submit Complaint
            </button>
          </div>
          <div className="panel-body">
            <ComplaintForm />
            <RiskAssessmentPanel />
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">AIVOA Copilot</div>
          <CopilotChat />
        </section>
      </div>
    </div>
  );
}
