import React, { useEffect, useRef } from "react";
import Chart from "chart.js/auto";
import { MatrixController, MatrixElement } from "chartjs-chart-matrix";

Chart.register(MatrixController, MatrixElement);

const EmotionHeatmap = ({ valenceData, arousalData, windowLabels }) => {
  const ref = useRef(null);
  const chart = useRef(null);

  useEffect(() => {
    if (!valenceData || !arousalData || windowLabels.length === 0) return;

    const sources = Object.keys(valenceData);
    if (sources.length === 0) return;

    const matrix = [];
    sources.forEach((src, y) => {
      valenceData[src].forEach((v, x) => {
        const a = arousalData[src][x];

        if (v !== null && a !== null) {
          matrix.push({ x, y, val: v, aro: a });
        }
      });
    });

    if (chart.current) chart.current.destroy();

    chart.current = new Chart(ref.current, {
      type: "matrix",
      data: {
        datasets: [
          {
            label: "Emotional Heatmap (Valence × Arousal)",
            data: matrix,
            backgroundColor: (ctx) => {
              const { val, aro } = ctx.raw;

              // color: rojo(-) ↔ verde(+)
              const red = val < 0 ? 255 : Math.floor((1 - val) * 255);
              const green = val > 0 ? 255 : Math.floor((1 + val) * 255);

              // opacity = arousal (0 = bajo, 1 = alto)
              const alpha = Math.min(1, 0.2 + aro * 0.9);

              return `rgba(${red}, ${green}, 80, ${alpha})`;
            },
            width: ({ chart }) => {
            const area = chart.chartArea;
            if (!area) return 10; // valor default hasta que exista
            return area.width / windowLabels.length;
            },
            height: ({ chart }) => {
            const area = chart.chartArea;
            if (!area) return 10;
            return area.height / sources.length;
            },
            borderWidth: 1,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            min: 0,
            max: windowLabels.length,
            ticks: {
              callback: (v) => windowLabels[v] || "",
              maxRotation: 90,
              minRotation: 60,
            },
            title: { display: true, text: "Tiempo (ventanas)" },
          },
          y: {
            min: 0,
            max: sources.length,
            ticks: {
              callback: (v) => sources[v] || "",
            },
            title: { display: true, text: "Fuente emocional" },
          },
        },
        plugins: {
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const p = ctx.raw;
                return `${sources[p.y]} @ ${windowLabels[p.x]} → V=${p.val.toFixed(2)} / A=${p.aro.toFixed(2)}`;
              },
            },
          },
        },
      },
    });

    return () => chart.current?.destroy();
  }, [valenceData, arousalData, windowLabels]);

  return (
    <div className="card mt-4">
      <div className="card-header">
        <h5 className="card-title mb-0">Mapa Emocional Bicapa PRO (Valence × Arousal)</h5>
        <small className="text-muted">Rojo = negativo, Verde = positivo, Opacidad = intensidad</small>
      </div>
      <div className="card-body" style={{ height: "350px" }}>
        <canvas ref={ref}></canvas>
      </div>
    </div>
  );
};

export default EmotionHeatmap;
