import React, { useState, useRef, useEffect } from "react";
import axios from "axios";

function Chat({ session, setSession }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [awaitingConfirmation, setAwaitingConfirmation] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(scrollToBottom, [messages]);

  // Display employee details only once at start
  useEffect(() => {
    if (session && session.employee && messages.length === 0) {
      setMessages([
        {
          sender: "assistant",
          employeeDetails: {
            Employee_name: session.employee.employee_name,
            Employee_ID: session.employee.employee_id,
            Email: session.employee.user_email,
            Total_Leaves: session.employee.total_leaves,
            Taken_Leaves: session.employee.taken_leaves,
            Available_Leaves: session.employee.available_leaves,
          },
        },
      ]);
    }
  }, [session, messages.length]);

  const sendMessage = async (text) => {
    if (!text) return;

    setMessages((prev) => [...prev, { sender: "user", text }]);
    setInput("");

    try {
      const res = await axios.post("http://localhost:8000/leave/apply", {
        session_id: session.session_id,
        user_message: text,
      });

      const data = res.data;

      // Mid-conversation assistant message
      if (data.assistant_message) {
        setMessages((prev) => [
          ...prev,
          { sender: "assistant", text: data.assistant_message },
        ]);
      }

      // Show leave details if awaiting confirmation
      if (data.awaiting_confirmation && data.leave_details) {
        setMessages((prev) => [
          ...prev.filter((m) => !m.leaveDetails),
          {
            sender: "assistant",
            leaveDetails: data.leave_details,
            showFullDetails: true,
            text: "Please confirm your leave details before submission.",
          },
        ]);
      }

      setAwaitingConfirmation(data.awaiting_confirmation || false);
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        { sender: "assistant", text: "Error from server." },
      ]);
    }
  };

  const handleConfirm = async (confirm) => {
    try {
      const res = await axios.post("http://localhost:8000/leave/confirm", {
        session_id: session.session_id,
        confirm: confirm,
      });

      const data = res.data;

      // Always show backend message (success or failure)
      if (data.leave_details || data.message) {
        setMessages((prev) => [
          ...prev.filter((m) => !m.leaveDetails),
          {
            sender: "assistant",
            text: data.message,
            leaveDetails: data.leave_details || null,
            showFullDetails: !!data.leave_details,
          },
        ]);
      }

      // Reset input and awaiting confirmation
      setAwaitingConfirmation(false);
      setInput("");
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        { sender: "assistant", text: "Error confirming leave." },
      ]);
    }
  };

  const handleLogout = () => {
    // Clear session to go back to login
    setSession(null);
    setMessages([]);
    setInput("");
    setAwaitingConfirmation(false);
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter") sendMessage(input);
  };

  return (
    <div style={{ maxWidth: "600px", margin: "20px auto" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Leave Chat Assistant</h2>
        <button
          onClick={handleLogout}
          style={{
            background: "#007bff",
            color: "white",
            padding: "8px 16px",
            borderRadius: "5px",
            border: "none",
            cursor: "pointer",
          }}
        >
          Logout
        </button>
      </div>

      <div
        style={{
          border: "1px solid #ccc",
          padding: "10px",
          height: "400px",
          overflowY: "scroll",
          marginBottom: "10px",
          borderRadius: "5px",
          whiteSpace: "pre-line",
        }}
      >
        {messages.map((msg, idx) => (
          <div
            key={idx}
            style={{
              margin: "5px 0",
              textAlign: msg.sender === "user" ? "right" : "left",
            }}
          >
            {(msg.employeeDetails || (msg.leaveDetails && msg.showFullDetails)) ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
                {msg.text && (
                  <span
                    style={{
                      display: "inline-block",
                      padding: "5px 10px",
                      borderRadius: "10px",
                      background: "#e5e5e5",
                      color: "black",
                    }}
                  >
                    {msg.text}
                  </span>
                )}
                <div
                  style={{
                    display: "inline-block",
                    padding: "10px",
                    borderRadius: "10px",
                    background: msg.employeeDetails ? "#f0f8ff" : "#e0ffe0",
                    border: msg.employeeDetails ? "1px solid #007bff" : "1px solid #28a745",
                    color: msg.employeeDetails ? "#007bff" : "#28a745",
                    minWidth: "200px",
                    maxWidth: "100%",
                  }}
                >
                  {Object.entries(msg.employeeDetails || msg.leaveDetails).map(([key, value]) => (
                    <div key={key}>
                      <strong>{key.replace(/_/g, " ")}:</strong> {value}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <span
                style={{
                  display: "inline-block",
                  padding: "5px 10px",
                  borderRadius: "10px",
                  background: msg.sender === "user" ? "#007bff" : "#e5e5e5",
                  color: msg.sender === "user" ? "white" : "black",
                }}
              >
                {msg.text}
              </span>
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {awaitingConfirmation ? (
        <div style={{ display: "flex", gap: "10px" }}>
          <button
            onClick={() => handleConfirm(true)}
            style={{ flex: 1, background: "green", color: "white" }}
          >
            Confirm
          </button>
          <button
            onClick={() => handleConfirm(false)}
            style={{ flex: 1, background: "red", color: "white" }}
          >
            Cancel
          </button>
        </div>
      ) : (
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Type your message..."
          style={{ width: "100%", padding: "10px", borderRadius: "5px" }}
        />
      )}
    </div>
  );
}

export default Chat;
