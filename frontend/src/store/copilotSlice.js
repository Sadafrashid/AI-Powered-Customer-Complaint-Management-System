import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../api/client";
import { applyCopilotResult } from "./complaintSlice";

export const sendChatMessage = createAsyncThunk(
  "copilot/sendMessage",
  async ({ complaintId, message }, { dispatch }) => {
    const { data } = await api.post("/api/copilot/chat", {
      complaint_id: complaintId,
      message,
    });
    dispatch(
      applyCopilotResult({
        complaint: data.complaint,
        extractedFields: data.tool_calls?.[0]?.extracted_fields || {},
      })
    );
    return data;
  }
);

export const uploadDocument = createAsyncThunk(
  "copilot/uploadDocument",
  async ({ complaintId, file }, { dispatch }) => {
    const form = new FormData();
    form.append("file", file);
    if (complaintId) form.append("complaint_id", complaintId);
    const { data } = await api.post("/api/documents/extract", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    dispatch(
      applyCopilotResult({
        complaint: data.complaint,
        extractedFields: data.tool_calls?.[0]?.extracted_fields || {},
      })
    );
    return data;
  }
);

const copilotSlice = createSlice({
  name: "copilot",
  initialState: {
    messages: [
      {
        role: "assistant",
        content:
          "Hi, I'm AIVOA Copilot. Describe a customer complaint (e.g. \"Apollo Pharmacy reported discolored capsules in Amoxicillin Capsules 500 mg\") or upload a complaint email/PDF, and I'll fill out the form and run a risk assessment for you.",
      },
    ],
    sending: false,
    error: null,
  },
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({ role: "user", content: action.payload });
    },
    addSystemNote(state, action) {
      state.messages.push({ role: "system", content: action.payload });
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state) => {
        state.sending = true;
        state.error = null;
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.sending = false;
        state.messages.push({ role: "assistant", content: action.payload.assistant_message });
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.sending = false;
        state.error = action.error.message;
        state.messages.push({
          role: "assistant",
          content: "Sorry, I ran into an error processing that. Please check the backend/API key configuration and try again.",
        });
      })
      .addCase(uploadDocument.pending, (state) => {
        state.sending = true;
      })
      .addCase(uploadDocument.fulfilled, (state, action) => {
        state.sending = false;
        state.messages.push({ role: "assistant", content: action.payload.assistant_message });
      })
      .addCase(uploadDocument.rejected, (state, action) => {
        state.sending = false;
        state.error = action.error.message;
        state.messages.push({
          role: "assistant",
          content: "I couldn't process that document. Please check the file and try again.",
        });
      });
  },
});

export const { addUserMessage, addSystemNote } = copilotSlice.actions;
export default copilotSlice.reducer;
