import React from "react";

const RussellModel = ({ windowLabels, arousalData, valenceData, liveEmotion, currentVideoTime }) => {
  const emotionMap = {
    "happy": { valence: 0.8, arousal: 0.05, color: "#FFD700" },
    "sad": { valence: -0.6, arousal: -0.75, color: "#4169E1" },
    "angry": { valence: -0.7, arousal: 0.25, color: "#DC143C" },
    "fear": { valence: -0.8, arousal: 0.45, color: "#800080" },
    "surprise": { valence: 0.4, arousal: 0.45, color: "#FF8C00" },
    "disgust": { valence: -0.6, arousal: -0.15, color: "#228B22" },
    "neutral": { valence: 0.0, arousal: -0.95, color: "#808080" }
  };

  // Función para obtener la ventana actual basada en el tiempo del video
  const getCurrentWindow = () => {
    if (!currentVideoTime || !windowLabels.length) return null;
    
    const currentSec = Math.floor(currentVideoTime);
    const windowIndex = Math.floor(currentSec / 3); // cada ventana = 3 segundos
    
    if (windowIndex >= 0 && windowIndex < windowLabels.length) {
      return {
        index: windowIndex,
        window: windowLabels[windowIndex],
        timeInWindow: currentSec % 3
      };
    }
    return null;
  };

  const currentWindow = getCurrentWindow();

  // Función para convertir valencia/arousal a coordenadas del círculo
  const getCircleCoordinates = (valence, arousal, radius = 140) => {
    const centerX = 200;
    const centerY = 200;
    
    // Escalar los valores de [-1,1] a las coordenadas del círculo
    const x = centerX + (valence * radius);
    const y = centerY - (arousal * radius); // Invertir Y para que arousal positivo vaya arriba
    
    return { x, y };
  };

  // Función para obtener todos los puntos de sentimientos de la persona
  const getPersonEmotionPoints = () => {
    if (!windowLabels.length || !arousalData || !valenceData) return [];

    const points = [];
    
    windowLabels.forEach((window, index) => {
      let avgValence = 0;
      let avgArousal = 0;
      let valenceCount = 0;
      let arousalCount = 0;

      // Manejar el caso donde los datos vienen como arrays dentro de objetos
      Object.keys(valenceData).forEach(source => {
        const sourceValenceData = valenceData[source];
        if (Array.isArray(sourceValenceData) && sourceValenceData[index] !== undefined) {
          avgValence += sourceValenceData[index];
          valenceCount++;
        } else if (sourceValenceData && sourceValenceData[window] !== undefined) {
          // Formato original (objeto con keys de ventana)
          avgValence += sourceValenceData[window];
          valenceCount++;
        }
      });

      Object.keys(arousalData).forEach(source => {
        const sourceArousalData = arousalData[source];
        if (Array.isArray(sourceArousalData) && sourceArousalData[index] !== undefined) {
          avgArousal += sourceArousalData[index];
          arousalCount++;
        } else if (sourceArousalData && sourceArousalData[window] !== undefined) {
          // Formato original (objeto con keys de ventana)
          avgArousal += sourceArousalData[window];
          arousalCount++;
        }
      });

      if (valenceCount > 0 && arousalCount > 0) {
        avgValence /= valenceCount;
        avgArousal /= arousalCount;
        
        points.push({
          window,
          valence: avgValence,
          arousal: avgArousal,
          index,
          isLatest: index === windowLabels.length - 1,
          isCurrent: currentWindow && currentWindow.index === index
        });
      }
    });

    return points;
  };

  // Función para obtener el color del punto basado en su posición temporal
  const getPointColor = (index, total, isCurrent) => {
    if (isCurrent) return "#ff4757"; // Rojo para el punto actual
    
    // Gradiente de azul claro a azul oscuro para puntos históricos
    const opacity = 0.3 + (index / total) * 0.5;
    return `rgba(74, 144, 226, ${opacity})`;
  };

  const personPoints = getPersonEmotionPoints();
  const latestPoint = personPoints.find(p => p.isLatest);
  const currentPoint = personPoints.find(p => p.isCurrent);

  return (
    <div className="card mt-4">
      <div className="card-header">
        <h5 className="card-title mb-0">
          <i className="bx bx-target-lock me-2"></i>
          Modelo de Russell - Espacio Valencia-Arousal
        </h5>
        <div className="mt-2">
          <small className="text-muted">
            Puntos totales: <strong>{personPoints.length}</strong> | 
            {currentPoint ? (
              <span>
                {" "}Posición actual: V={currentPoint.valence.toFixed(2)}, A={currentPoint.arousal.toFixed(2)}
              </span>
            ) : latestPoint && (
              <span>
                {" "}Última posición: V={latestPoint.valence.toFixed(2)}, A={latestPoint.arousal.toFixed(2)}
              </span>
            )}
          </small>
        </div>
      </div>
      <div className="card-body d-flex justify-content-center">
        <svg width="400" height="400" viewBox="0 0 400 400">
          {/* Círculo principal */}
          <circle
            cx="200"
            cy="200"
            r="140"
            fill="none"
            stroke="#e0e0e0"
            strokeWidth="2"
          />

          {/* Círculos concéntricos para referencia */}
          <circle cx="200" cy="200" r="70" fill="none" stroke="#f0f0f0" strokeWidth="1" strokeDasharray="3,3" />
          <circle cx="200" cy="200" r="105" fill="none" stroke="#f0f0f0" strokeWidth="1" strokeDasharray="3,3" />

          {/* Ejes */}
          {/* Eje X (Valencia) */}
          <line x1="60" y1="200" x2="340" y2="200" stroke="#ccc" strokeWidth="1" />
          {/* Eje Y (Arousal) */}
          <line x1="200" y1="60" x2="200" y2="340" stroke="#ccc" strokeWidth="1" />

          {/* Etiquetas de ejes */}
          <text x="45" y="205" fill="#666" fontSize="12" textAnchor="middle">-1</text>
          <text x="355" y="205" fill="#666" fontSize="12" textAnchor="middle">+1</text>
          <text x="205" y="55" fill="#666" fontSize="12" textAnchor="middle">+1</text>
          <text x="205" y="355" fill="#666" fontSize="12" textAnchor="middle">-1</text>

          {/* Etiquetas de dimensiones */}
          <text x="200" y="35" fill="#333" fontSize="14" fontWeight="bold" textAnchor="middle">
            Arousal (Activación)
          </text>
          <text x="370" y="190" fill="#333" fontSize="14" fontWeight="bold" textAnchor="end">
            Valencia
          </text>

          {/* Cuadrantes */}
          <text x="270" y="130" fill="#888" fontSize="10" textAnchor="middle">
          </text>
          <text x="130" y="130" fill="#888" fontSize="10" textAnchor="middle">
          </text>
          <text x="270" y="280" fill="#888" fontSize="10" textAnchor="middle">
          </text>
          <text x="130" y="280" fill="#888" fontSize="10" textAnchor="middle">
          </text>

          {/* Emociones fijas como puntos de referencia */}
          {Object.entries(emotionMap).map(([emotion, data]) => {
            const { x, y } = getCircleCoordinates(data.valence, data.arousal);
            return (
              <g key={`ref-${emotion}`}>
                <circle
                  cx={x}
                  cy={y}
                  r="5"
                  fill={data.color}
                  stroke="#fff"
                  strokeWidth="1.5"
                  opacity="0.8"
                />
                <text
                  x={x}
                  y={y - 10}
                  fill="#333"
                  fontSize="9"
                  textAnchor="middle"
                  fontWeight="bold"
                >
                  {emotion}
                </text>
              </g>
            );
          })}

          {/* Trayectoria de conexión entre puntos de la persona */}
          {personPoints.length > 1 && (
            <g>
              {personPoints.map((point, index) => {
                if (index === 0) return null;
                
                const prevPoint = personPoints[index - 1];
                const prevCoords = getCircleCoordinates(prevPoint.valence, prevPoint.arousal);
                const currCoords = getCircleCoordinates(point.valence, point.arousal);

                return (
                  <line
                    key={`path-${index}`}
                    x1={prevCoords.x}
                    y1={prevCoords.y}
                    x2={currCoords.x}
                    y2={currCoords.y}
                    stroke="#4a90e2"
                    strokeWidth="1.5"
                    opacity="0.6"
                    strokeDasharray="2,2"
                  />
                );
              })}
            </g>
          )}

          {/* Puntos de sentimientos reales de la persona */}
          {personPoints.map((point, index) => {
            const { x, y } = getCircleCoordinates(point.valence, point.arousal);
            const color = getPointColor(index, personPoints.length, point.isCurrent);
            const radius = point.isCurrent ? 10 : 4;

            return (
              <g key={`person-${point.window}`}>
                {/* Círculo principal del punto */}
                <circle
                  cx={x}
                  cy={y}
                  r={radius}
                  fill={color}
                  stroke="#fff"
                  strokeWidth={point.isCurrent ? 3 : 1}
                  opacity="0.9"
                >
                  {/* Animación para el punto actual */}
                  {point.isCurrent && (
                    <>
                      <animate
                        attributeName="r"
                        values="10;15;10"
                        dur="2s"
                        repeatCount="indefinite"
                      />
                      <animate
                        attributeName="opacity"
                        values="0.9;0.5;0.9"
                        dur="2s"
                        repeatCount="indefinite"
                      />
                    </>
                  )}
                </circle>
                
                {/* Círculo exterior pulsante solo para el punto actual */}
                {point.isCurrent && (
                  <circle
                    cx={x}
                    cy={y}
                    r="20"
                    fill="none"
                    stroke="#ff4757"
                    strokeWidth="2"
                    opacity="0.6"
                  >
                    <animate
                      attributeName="r"
                      values="10;25;10"
                      dur="3s"
                      repeatCount="indefinite"
                    />
                    <animate
                      attributeName="opacity"
                      values="0.8;0.2;0.8"
                      dur="3s"
                      repeatCount="indefinite"
                    />
                  </circle>
                )}

                {/* Cruz indicadora para el punto actual */}
                {point.isCurrent && (
                  <g stroke="#ff4757" strokeWidth="2" opacity="0.8">
                    <line x1={x-15} y1={y} x2={x+15} y2={y} />
                    <line x1={x} y1={y-15} x2={x} y2={y+15} />
                  </g>
                )}

                {/* Etiqueta de ventana para puntos recientes */}
                {(point.isCurrent || index === personPoints.length - 2) && (
                  <text
                    x={x}
                    y={y + (point.isCurrent ? 30 : 20)}
                    fill="#333"
                    fontSize={point.isCurrent ? "10" : "8"}
                    textAnchor="middle"
                    fontWeight={point.isCurrent ? "bold" : "normal"}
                  >
                    {point.window}
                  </text>
                )}

                {/* Coordenadas exactas para el punto actual */}
                {point.isCurrent && (
                  <text
                    x={x}
                    y={y - 25}
                    fill="#ff4757"
                    fontSize="9"
                    textAnchor="middle"
                    fontWeight="bold"
                  >
                    V:{point.valence.toFixed(2)}, A:{point.arousal.toFixed(2)}
                  </text>
                )}
              </g>
            );
          })}
        </svg>

        {/* Leyenda */}
        <div className="ms-4" style={{ minWidth: '220px' }}>
          <h6 className="mb-3">Leyenda</h6>
          
          {/* Emociones de referencia */}
          <div className="mb-3">
            <h6 className="mb-2 text-muted" style={{ fontSize: '0.9rem' }}>Emociones Base</h6>
            <div className="d-flex flex-column gap-1">
              {Object.entries(emotionMap).slice(0, 4).map(([emotion, data]) => (
                <div key={emotion} className="d-flex align-items-center gap-2">
                  <div
                    style={{
                      width: '10px',
                      height: '10px',
                      borderRadius: '50%',
                      backgroundColor: data.color,
                      border: '1px solid #fff'
                    }}
                  />
                  <span style={{ fontSize: '10px', textTransform: 'capitalize', minWidth: '60px' }}>
                    {emotion}
                  </span>
                  <small className="text-muted" style={{ fontSize: '9px' }}>
                    ({data.valence.toFixed(1)}, {data.arousal.toFixed(1)})
                  </small>
                </div>
              ))}
            </div>
            <div className="d-flex flex-column gap-1 mt-2">
              {Object.entries(emotionMap).slice(4).map(([emotion, data]) => (
                <div key={emotion} className="d-flex align-items-center gap-2">
                  <div
                    style={{
                      width: '10px',
                      height: '10px',
                      borderRadius: '50%',
                      backgroundColor: data.color,
                      border: '1px solid #fff'
                    }}
                  />
                  <span style={{ fontSize: '10px', textTransform: 'capitalize', minWidth: '60px' }}>
                    {emotion}
                  </span>
                  <small className="text-muted" style={{ fontSize: '9px' }}>
                    ({data.valence.toFixed(1)}, {data.arousal.toFixed(1)})
                  </small>
                </div>
              ))}
            </div>
          </div>


        </div>
      </div>
    </div>
  );
};

export default RussellModel;