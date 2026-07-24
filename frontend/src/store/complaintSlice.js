import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../api/client";

const emptyComplaint = {
  id: null,
  customer_name: "",
  complaint_source: "",
  complaint_channel: "",
  product_name: "",
  product_strength: "",
  product_form: "",
  batch_number: "",
  manufacturing_date: "",
  expiry_date: "",
  affected_quantity: "",
  complaint_description: "",
  complaint_category: "",
  defect_type: "",
  severity: "",
  priority: "",
  risk_score: "",
  next_action: "",
  regulatory_reportable: "",
  ai_rationale: "",
  root_cause_suggestion: "",
  capa_recommendation: "",
  completeness_status: "",
  duplicate_flag: "",
  ai_summary: "",
  status: "Draft",
};

export const createBlankComplaint = createAsyncThunk("complaint/createBlank", async () => {
  const { data } = await api.post("/api/complaints", {});
  return data;
});

export const submitComplaint = createAsyncThunk("complaint/submit", async (id) => {
  const { data } = await api.post(`/api/complaints/${id}/submit`);
  return data;
});

export const manualUpdateField = createAsyncThunk(
  "complaint/manualUpdate",
  async ({ id, patch }) => {
    const { data } = await api.patch(`/api/complaints/${id}`, patch);
    return data;
  }
);

// Tracks which field keys were last touched by the AI, purely for the
// "AI filled this" visual highlight in the form.
const AI_FIELD_KEYS = [
  "customer_name", "complaint_source", "complaint_channel", "product_name",
  "product_strength", "product_form", "batch_number", "manufacturing_date",
  "expiry_date", "affected_quantity", "complaint_description",
  "complaint_category", "defect_type",
];

const complaintSlice = createSlice({
  name: "complaint",
  initialState: {
    data: emptyComplaint,
    aiTouchedFields: [],
    loading: false,
  },
  reducers: {
    setField(state, action) {
      const { field, value } = action.payload;
      state.data[field] = value;
      state.aiTouchedFields = state.aiTouchedFields.filter((f) => f !== field);
    },
    applyCopilotResult(state, action) {
      const { complaint, extractedFields } = action.payload;
      state.data = { ...state.data, ...complaint };
      state.aiTouchedFields = Object.keys(extractedFields || {}).filter((k) =>
        AI_FIELD_KEYS.includes(k)
      );
    },
    resetComplaint(state) {
      state.data = emptyComplaint;
      state.aiTouchedFields = [];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(createBlankComplaint.pending, (state) => {
        state.loading = true;
      })
      .addCase(createBlankComplaint.fulfilled, (state, action) => {
        state.data = { ...emptyComplaint, ...action.payload };
        state.loading = false;
      })
      .addCase(submitComplaint.fulfilled, (state, action) => {
        state.data = { ...state.data, ...action.payload };
      })
      .addCase(manualUpdateField.fulfilled, (state, action) => {
        state.data = { ...state.data, ...action.payload };
      });
  },
});

export const { setField, applyCopilotResult, resetComplaint } = complaintSlice.actions;
export default complaintSlice.reducer;
