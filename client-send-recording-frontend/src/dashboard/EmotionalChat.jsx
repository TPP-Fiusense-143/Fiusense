import React, { useState } from "react";
import { EventSourcePolyfill } from "event-source-polyfill";

const EmotionalChat = ({ arousalData, valenceData, feelingData,windowLabels, user, videoUid }) => {
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hola 👋 ¿Cómo puedo ayudarte respecto a tu sesión emocional?" }
  ]);

  const [input, setInput] = useState("");

  const sendMessage = async () => {
    if (!input.trim()) return;

    const newMessages = [...messages, { role: "user", content: input }];
    setMessages(newMessages);
    setInput("");

    let streamedMsg = { role: "assistant", content: "" };
    setMessages(m => [...m, streamedMsg]);

    const payload = {
      messages: newMessages,
      sessionData: { arousalData, valenceData, feelingData,windowLabels },
      username: user?.primaryEmailAddress?.emailAddress,
      video_uid: videoUid
    };

    const url = "http://localhost:8005/assistant/chat_stream";

    const es = new EventSourcePolyfill(
        `${url}?data=${encodeURIComponent(JSON.stringify(payload))}`
    );

    es.onmessage = (event) => {
      if (event.data === "[DONE]") {
        es.close();
        return;
      }

      const { token } = JSON.parse(event.data);
      streamedMsg.content += token;
      setMessages(m => [...m.slice(0, -1), { ...streamedMsg }]);
    };

    es.onerror = () => {
      es.close();
      setMessages(m => [...m, { role: "assistant", content: "⚠️ Error de conexión" }]);
    };
  };

  return (
    <div className="card mt-4">
      <div className="card-header">
        <h5>Chat emocional 🤖❤️</h5>
      </div>

      <div className="card-body" style={{ maxHeight: 300, overflowY: "auto" }}>
        {messages.map((m, i) => (
          <div key={i} className={`mb-2 ${m.role === "user" ? "text-end" : ""}`}>
            <b>{m.role === "user" ? "Vos" : "Asistente"}:</b> {m.content}
          </div>
        ))}
      </div>

      <div className="card-footer d-flex">
        <input
          className="form-control"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Preguntale algo sobre tus emociones..."
        />
        <button onClick={sendMessage} className="btn btn-primary ms-2">
          Enviar
        </button>
      </div>
    </div>
  );
};

export default EmotionalChat;
