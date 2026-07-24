import React, { useRef, useState, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendChatMessage, uploadDocument, addUserMessage } from "../store/copilotSlice";

export default function CopilotChat() {
  const dispatch = useDispatch();
  const messages = useSelector((s) => s.copilot.messages);
  const sending = useSelector((s) => s.copilot.sending);
  const complaintId = useSelector((s) => s.complaint.data.id);
  const [input, setInput] = useState("");
  const fileInputRef = useRef(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, sending]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed || sending) return;
    dispatch(addUserMessage(trimmed));
    dispatch(sendChatMessage({ complaintId, message: trimmed }));
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    dispatch(addUserMessage(`📎 Uploaded document: ${file.name}`));
    dispatch(uploadDocument({ complaintId, file }));
    e.target.value = "";
  };

  return (
    <div className="chat-pane">
      <div className="chat-messages" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.content}
          </div>
        ))}
        {sending && (
          <div className="msg assistant">
            <span className="typing-dots">
              <span></span><span></span><span></span>
            </span>
          </div>
        )}
      </div>

      <div className="upload-row">
        <label htmlFor="doc-upload">📄 Upload complaint email / PDF</label>
        <input
          id="doc-upload"
          type="file"
          accept=".pdf,.txt,.eml"
          ref={fileInputRef}
          onChange={handleFileChange}
        />
      </div>

      <div className="chat-input-bar">
        <textarea
          placeholder='e.g. "Apollo Pharmacy reported discolored capsules in Amoxicillin Capsules 500 mg"'
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button className="btn btn-primary" onClick={handleSend} disabled={sending || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  );
}
