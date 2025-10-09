import React, { useState, useEffect } from "react";
import Login from "./components/Login";
import Chat from "./components/Chat";

function App() {
  const [session, setSession] = useState(() => {
    // Try to load session from localStorage on initial render
    const stored = localStorage.getItem("session");
    return stored ? JSON.parse(stored) : null;
  });

  // Whenever session changes, save it to localStorage
  useEffect(() => {
    if (session) {
      localStorage.setItem("session", JSON.stringify(session));
    } else {
      localStorage.removeItem("session");
    }
  }, [session]);

  return (
    <div className="App">
      {!session ? (
        <Login setSession={setSession} />
      ) : (
        <Chat session={session} setSession={setSession} />
      )}
    </div>
  );
}

export default App;
