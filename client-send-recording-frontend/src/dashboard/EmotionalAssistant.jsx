import React, { useState } from "react";
const SESSIONS_URL = "http://localhost:8004/sessions";

const EmotionalAssistant = ({ arousalData, valenceData, feelingData, user, videoUid }) => {
  const [response, setResponse] = useState("");
  const [loading, setLoading] = useState(false);

  const filterNullValues = (data) => {
    if (!data || typeof data !== 'object') return data;
    
    const filtered = {};
    for (const [key, value] of Object.entries(data)) {
      if (value === null) {
        continue;
      } else if (Array.isArray(value)) {
        const filteredArray = value.filter(item => item !== null);
        if (filteredArray.length > 0) {
          filtered[key] = filteredArray;
        }
      } else if (typeof value === 'object') {
        // Recursively filter nested objects
        const filteredNested = filterNullValues(value);
        if (Object.keys(filteredNested).length > 0) {
          filtered[key] = filteredNested;
        }
      } else {
        filtered[key] = value;
      }
    }
    return filtered;
  };

  const askGemini = async () => {
    setLoading(true);
    setResponse("");

    // Get user email from Clerk
    const username = user?.primaryEmailAddress?.emailAddress || 
                    user?.email || 
                    user?.username || 
                    "unknown";

    // Validate we have required data
    if (!videoUid) {
      setResponse("Por favor selecciona un video primero.");
      setLoading(false);
      return;
    }

    const filteredArousalData = filterNullValues(arousalData);
    const filteredValenceData = filterNullValues(valenceData);
    const filteredFeelingData = feelingData ? feelingData.filter(feeling => feeling !== null) : [];

    const payload = {
      messages: [{ role: "user", content: "Analizá emocionalmente esta sesión." }],
      sessionData: { 
        arousal: filteredArousalData, 
        valence: filteredValenceData, 
        feelings: filteredFeelingData 
      },
      username: username,
      video_uid: videoUid,
      session_id: videoUid,
    };

    console.log("🔍 Payload filtrado:", JSON.stringify(payload, null, 2));

    try {
      const res = await fetch("http://localhost:8005/assistant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      setResponse(data.reply || "No se recibió respuesta del asistente.");
    } catch (err) {
      console.error(err);
      setResponse("Error al conectar con el asistente.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card mt-4">
      <div className="card-header header-elements">
        <div>
          <h5 className="card-title mb-0">🤖 Asistente Emocional Gemini</h5>
          <small className="text-muted">
            Genera una interpretación basada en los resultados detectados
          </small>
        </div>
      </div>
      <div className="card-body">
        <button 
          onClick={askGemini} 
          className="btn btn-primary" 
          disabled={loading || !videoUid || !user}
        >
          {loading 
            ? "Analizando..." 
            : !videoUid 
              ? "Selecciona un video primero"
              : !user
                ? "Iniciando sesión..."
                : "Analizar con Gemini"
          }
        </button>
        {response && (
          <div className="alert alert-info mt-3">
            <strong>Gemini dice:</strong> {response}
          </div>
        )}
      </div>
    </div>
  );
};

export default EmotionalAssistant;
