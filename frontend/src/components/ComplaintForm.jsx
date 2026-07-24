import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { setField, manualUpdateField } from "../store/complaintSlice";

const FIELD_GROUPS = [
  {
    title: "Complaint Source",
    fields: [
      { key: "customer_name", label: "Customer / Reporter Name" },
      { key: "complaint_source", label: "Source (Phone / Email / Portal)" },
      { key: "complaint_channel", label: "Channel (Distributor / Pharmacy / Hospital)" },
    ],
  },
  {
    title: "Product Details",
    fields: [
      { key: "product_name", label: "Product Name" },
      { key: "product_strength", label: "Strength / Grade" },
      { key: "product_form", label: "Dosage Form" },
      { key: "batch_number", label: "Batch / Lot Number" },
      { key: "manufacturing_date", label: "Manufacturing Date" },
      { key: "expiry_date", label: "Expiry / Retest Date" },
      { key: "affected_quantity", label: "Affected Quantity" },
    ],
  },
  {
    title: "Complaint Details",
    fields: [
      { key: "complaint_category", label: "Complaint Category" },
      { key: "defect_type", label: "Defect Type" },
      { key: "complaint_description", label: "Complaint Description", full: true, textarea: true },
    ],
  },
];

export default function ComplaintForm() {
  const dispatch = useDispatch();
  const complaint = useSelector((s) => s.complaint.data);
  const aiTouchedFields = useSelector((s) => s.complaint.aiTouchedFields);

  const handleChange = (key, value) => {
    dispatch(setField({ field: key, value }));
  };

  const handleBlur = (key, value) => {
    if (!complaint.id) return;
    dispatch(manualUpdateField({ id: complaint.id, patch: { [key]: value } }));
  };

  return (
    <div>
      {FIELD_GROUPS.map((group) => (
        <div key={group.title}>
          <div className="form-section-title">{group.title}</div>
          <div className="form-grid">
            {group.fields.map((f) => {
              const isAiFilled = aiTouchedFields.includes(f.key);
              return (
                <div key={f.key} className={`form-field ${f.full ? "full" : ""}`}>
                  <label>
                    {f.label}
                    {isAiFilled && <span className="ai-tag">AI</span>}
                  </label>
                  {f.textarea ? (
                    <textarea
                      rows={3}
                      className={isAiFilled ? "ai-filled" : ""}
                      value={complaint[f.key] || ""}
                      onChange={(e) => handleChange(f.key, e.target.value)}
                      onBlur={(e) => handleBlur(f.key, e.target.value)}
                    />
                  ) : (
                    <input
                      type="text"
                      className={isAiFilled ? "ai-filled" : ""}
                      value={complaint[f.key] || ""}
                      onChange={(e) => handleChange(f.key, e.target.value)}
                      onBlur={(e) => handleBlur(f.key, e.target.value)}
                    />
                  )}
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
