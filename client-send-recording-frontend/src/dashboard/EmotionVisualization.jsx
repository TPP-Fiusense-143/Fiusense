import React from "react";
import RussellModel from "./EmotionScatter";
import PlutchikWheel from "./PlutchikWheel";

function EmotionVisualization({ dominantEmotion, windowLabels, arousalData, valenceData, liveEmotion , currentVideoTime}) {
  return (
    <div
      className="card mt-4"
      style={{
        display: "flex",
        flexDirection: "row",
        alignItems: "stretch",
        justifyContent: "space-between",
        padding: "10px",
        height: "100%",
      }}
    >
      {/* Mitad izquierda → Modelo de Russell */}
      <div
        style={{
          flex: 1,
          borderRight: "1px solid #ddd",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          backgroundColor: "white",
        }}
      >
        <RussellModel
          windowLabels={windowLabels}
          arousalData={arousalData}
          valenceData={valenceData}
          liveEmotion={liveEmotion}
          currentVideoTime={currentVideoTime}
        />
      </div>

      {/* Mitad derecha → Rueda de Plutchik */}
      <div
        style={{
          flex: 1,
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          backgroundColor: "white",
        }}
      >
        <PlutchikWheel dominantEmotion={dominantEmotion} />
      </div>
    </div>
  );
}

export default EmotionVisualization;
