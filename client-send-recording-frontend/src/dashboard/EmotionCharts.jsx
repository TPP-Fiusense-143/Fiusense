import React, { useEffect, useRef } from "react";
import Chart from "chart.js/auto";

const EmotionCharts = ({ windowLabels, arousalData, valenceData, feelingData, loading }) => {
  const chartArousalRef = useRef(null);
  const chartValenceRef = useRef(null);
  const chartPolarRef = useRef(null);
  const chartArousalInstance = useRef(null);
  const chartValenceInstance = useRef(null);
  const chartPolarInstance = useRef(null);

  const colors = [
    "#7367F0",
    "#00CFE8",
    "#28C76F",
    "#EA5455",
    "#FF9F43",
    "#4BC0C0",
    "#9C27B0",
    "#795548",
  ];

  // === AROUSAL & VALENCE ===
  useEffect(() => {
    if (windowLabels.length === 0) return;

    if (chartArousalInstance.current) chartArousalInstance.current.destroy();
    if (chartValenceInstance.current) chartValenceInstance.current.destroy();

    const arousalSources = Object.keys(arousalData).filter(
      (src) => arousalData[src].some((v) => typeof v === "number" && !isNaN(v))
    );
    const valenceSources = Object.keys(valenceData).filter(
      (src) => valenceData[src].some((v) => typeof v === "number" && !isNaN(v))
    );

    const arousalDatasets = arousalSources.map((source, idx) => ({
      label: `Arousal - ${source}`,
      data: arousalData[source],
      borderColor: colors[idx % colors.length],
      backgroundColor: colors[idx % colors.length] + "33",
      tension: 0.35,
      fill: false,
    }));

    const valenceDatasets = valenceSources.map((source, idx) => ({
      label: `Valence - ${source}`,
      data: valenceData[source],
      borderColor: colors[idx % colors.length],
      backgroundColor: colors[idx % colors.length] + "33",
      tension: 0.35,
      fill: false,
    }));

    chartArousalInstance.current = new Chart(chartArousalRef.current, {
      type: "line",
      data: { labels: windowLabels, datasets: arousalDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { 
          y: { 
            min: -1,
            max: 1,
            ticks: {
              stepSize: 0.2,
              callback: function(value) {
                return value.toFixed(1);
              }
            }
          }
        }
      },
    });

    chartValenceInstance.current = new Chart(chartValenceRef.current, {
      type: "line",
      data: { labels: windowLabels, datasets: valenceDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { 
          y: { 
            min: -1,
            max: 1,
            ticks: {
              stepSize: 0.2,
              callback: function(value) {
                return value.toFixed(1);
              }
            }
          }
        }
      },
    });

    return () => {
      chartArousalInstance.current?.destroy();
      chartValenceInstance.current?.destroy();
    };
  }, [windowLabels, arousalData, valenceData]);

  // === POLAR CHART ===
  useEffect(() => {
    if (!feelingData || feelingData.length === 0) return;

    const emotionCounts = feelingData.reduce((acc, emotion) => {
      if (!emotion) return acc;
      acc[emotion] = (acc[emotion] || 0) + 1;
      return acc;
    }, {});
    const labels = Object.keys(emotionCounts);
    const data = Object.values(emotionCounts);
    if (labels.length === 0) return;

    if (chartPolarInstance.current) chartPolarInstance.current.destroy();

    chartPolarInstance.current = new Chart(chartPolarRef.current, {
      type: "polarArea",
      data: {
        labels,
        datasets: [
          {
            data,
            backgroundColor: [
              "#FF6384",
              "#36A2EB",
              "#FFCE56",
              "#4BC0C0",
              "#9966FF",
              "#FF9F40",
            ],
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "right" } },
        scales: {
          r: {
            ticks: {
              display: false, // oculta los números radiales
            },
          
            grid: {
              display: false, // oculta las líneas de cuadrícula radiales
            },
            angleLines: {
              display: false, // oculta las líneas de ángulo
            },
          },
        },
        
        datalabels: { display: false }, // evita mostrar números flotantes
      },

    });

    return () => {
      chartPolarInstance.current?.destroy();
    };
  }, [feelingData]);

  return (
    <>
      {/* Arousal */}
      <div className="card mb-4">
        <div className="card-header">
          <h5 className="card-title mb-0">Arousal</h5>
        </div>
        <div className="card-body">
          {loading ? (
            <div className="text-center p-4">
              <div className="spinner-border text-primary" role="status"></div>
            </div>
          ) : (
            <canvas ref={chartArousalRef} style={{ height: "300px" }}></canvas>
          )}
        </div>
      </div>

      {/* Valence */}
      <div className="card mb-4">
        <div className="card-header">
          <h5 className="card-title mb-0">Valence</h5>
        </div>
        <div className="card-body">
          {loading ? (
            <div className="text-center p-4">
              <div className="spinner-border text-info" role="status"></div>
            </div>
          ) : (
            <canvas ref={chartValenceRef} style={{ height: "300px" }}></canvas>
          )}
        </div>
      </div>

      {/* Polar chart */}
      <div className="card mt-4">
        <div className="card-header header-elements">
          <div>
            <h5 className="card-title mb-0">Distribución de emociones</h5>
            <small className="text-muted">Emociones dominantes detectadas</small>
          </div>
        </div>
        <div className="card-body pt-2 position-relative" style={{ height: "300px" }}>
          <canvas ref={chartPolarRef} style={{ height: "100%" }}></canvas>
        </div>
      </div>
    </>
  );
};

export default EmotionCharts;
