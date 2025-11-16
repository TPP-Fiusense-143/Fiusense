let chartArousal = null;
let chartValence = null;
let lastEndTimeInSeconds = 0;

let windowLabels = [];
let arousalProcessorData = [];
let deepfaceArousalData = [];
let deepfacevalenceData = [];
let hearthrateData = [];

document.addEventListener('DOMContentLoaded', async () => {
  await setVideoSource();
  await consultarInformacionGraficos();

  setInterval(() => {
    consultarInformacionGraficos();
  }, 3000);
});

async function setVideoSource() {
  const params = new URLSearchParams(window.location.search);
  const videoUid = params.get('uid') || "c41a38f1-cb37-476c-ad36-0c2cf07c88de";
  const videoType = params.get('type') || 'face';
  const videoElement = document.getElementById('session-video');

  if (!videoUid || !videoElement) return;

  const videoUrl = `http://localhost:8003/get_video/${videoUid}?type=${videoType}`;

  try {
    const response = await fetch(videoUrl, {method:'GET'});
    if (response.ok) {
      videoElement.src = videoUrl;
    } else {
      console.warn("El video no fue encontrado en el servidor.");
      videoElement.outerHTML = `<div class="alert alert-warning">El video no está disponible.</div>`;
    }
  } catch (error) {
    console.error("Error al intentar cargar el video:", error);
    videoElement.outerHTML = `<div class="alert alert-danger">Hubo un error al cargar el video.</div>`;
  }
}
async function consultarInformacionGraficos() {
  const apiBaseUrl = 'http://localhost:8004/get-emotion-data/';
  const lastWindowUrl = 'http://localhost:8004/get-last-window';
  const windowSize = 3;

  // 1. Obtener la última ventana insertada
  let maxEndTimeInSeconds = null;
  try {
    const response = await fetch(lastWindowUrl);
    const result = await response.json();
    const lastWindow = result.last_window; // Ej: "27s-30s"

    const endStr = lastWindow.split('-')[1]; // "30s"
    maxEndTimeInSeconds = parseInt(endStr.replace('s', ''));

    if (isNaN(maxEndTimeInSeconds)) {
      console.warn("No se pudo interpretar la última ventana:", lastWindow);
      return;
    }
  } catch (error) {
    console.error("Error al obtener la última ventana:", error);
    return;
  }

  // 2. Obtener nuevas ventanas hasta el máximo conocido
  while (lastEndTimeInSeconds < maxEndTimeInSeconds) {
    const start = lastEndTimeInSeconds;
    const end = start + windowSize;
    const label = `${start}s-${end}s`;

    try {
      const response = await fetch(`${apiBaseUrl}${label}`);
      const result = await response.json();

      const hasData =
        result.data?.ArousalProcessorMessage ||
        result.data?.DeepfaceMessage ||
        result.data?.HeartrateMessage;

      if (!hasData) {
        console.warn(`Sin datos en la ventana ${label}, se omite.`);
        lastEndTimeInSeconds += windowSize; // seguir buscando las demás
        continue;
      }

      windowLabels.push(label);
      arousalProcessorData.push(result.data.ArousalProcessorMessage?.arousal ?? 0);
      deepfaceArousalData.push(result.data.DeepfaceMessage?.arousal ?? 0);
      deepfacevalenceData.push(result.data.DeepfaceMessage?.valence ?? 0);
      hearthrateData.push(result.data.HeartrateMessage?.heartrate ?? 0);

      lastEndTimeInSeconds += windowSize;
    } catch (error) {
      console.warn(`Error al consultar ${label}:`, error);
      break;
    }
  }

  if (windowLabels.length === 0) return;

  // === AROUSAL CHART ===
  const ctx = document.getElementById('chart-arousal-time')?.getContext('2d');
  if (!ctx) return;

  if (chartArousal) {
    chartArousal.data.labels = windowLabels;
    chartArousal.data.datasets[0].data = arousalProcessorData;
    chartArousal.data.datasets[1].data = deepfaceArousalData;
    chartArousal.data.datasets[2].data = hearthrateData;
    chartArousal.update();
  } else {
    chartArousal = new Chart(ctx, {
      type: 'line',
      data: {
        labels: windowLabels,
        datasets: [
          {
            label: 'ArousalProcessor',
            data: arousalProcessorData,
            borderColor: '#7367F0',
            backgroundColor: 'transparent',
            tension: 0.4,
            pointRadius: 3
          },
          {
            label: 'Deepface Arousal',
            data: deepfaceArousalData,
            borderColor: '#28D094',
            backgroundColor: 'transparent',
            tension: 0.4,
            pointRadius: 3
          },
          {
            label: 'Heartrate',
            data: hearthrateData,
            borderColor: '#FF6B6B',
            backgroundColor: 'transparent',
            tension: 0.4,
            pointRadius: 3
          }
        ]
      },
      options: {
        responsive: true,
        plugins: {
          title: {
            display: true,
            text: 'Emotion arousal por Ventana de Tiempo'
          },
          legend: {
            position: 'top',
            labels: {
              usePointStyle: true
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            suggestedMin: -1,
            suggestedMax: 1
          }
        }
      }
    });
  }

  // === VALENCE CHART ===
  const valenceCtx = document.getElementById('chart-valence-time')?.getContext('2d');
  if (!valenceCtx) return;

  if (chartValence) {
    chartValence.data.labels = windowLabels;
    chartValence.data.datasets[0].data = deepfacevalenceData;
    chartValence.update();
  } else {
    chartValence = new Chart(valenceCtx, {
      type: 'line',
      data: {
        labels: windowLabels,
        datasets: [
          {
            label: 'Deepface Valence',
            data: deepfacevalenceData,
            borderColor: '#FF9F43',
            backgroundColor: 'transparent',
            tension: 0.4,
            pointRadius: 3
          }
        ]
      },
      options: {
        responsive: true,
        plugins: {
          title: {
            display: true,
            text: 'Emotion valence por Ventana de Tiempo'
          },
          legend: {
            position: 'top',
            labels: {
              usePointStyle: true
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            suggestedMin: -1,
            suggestedMax: 1
          }
        }
      }
    });
  }
}