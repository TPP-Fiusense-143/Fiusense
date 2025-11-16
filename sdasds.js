//viejo


import React, { useEffect, useState, useRef } from "react";
import Chart from "chart.js/auto";
import { Link } from "react-router-dom";
import { useUser, UserButton } from "@clerk/clerk-react";
import "./dashboard.css";

const API_BASE = "http://localhost:8004/get-emotion-data/";
const LAST_WINDOW_URL = "http://localhost:8004/get-last-window";
const VIDEO_API = "http://localhost:8003/get_video/";
const LIST_VIDEOS_API = "http://localhost:8003/list_videos/";

function SessionAnalysis() {
  const { user, isLoaded, isSignedIn } = useUser();
  const [videoUid, setVideoUid] = useState("");
  const [videoType, setVideoType] = useState("face");
  const [videoError, setVideoError] = useState("");
  const [userVideos, setUserVideos] = useState([]);
  const [loadingVideos, setLoadingVideos] = useState(true);
  const [loading, setLoading] = useState(true);
  const videoRef = useRef(null);

  // Estados para los datos
  const [feelingData, setFeelingData] = useState([]);
  const [windowLabels, setWindowLabels] = useState([]);

  // Ahora son diccionarios { fuente: number[] } y permiten nulls
  const [arousalData, setArousalData] = useState({});
  const [valenceData, setValenceData] = useState({});

  // Refs de Chart.js
  const chartArousalRef = useRef(null);
  const chartValenceRef = useRef(null);
  const chartPolarRef = useRef(null);
  const chartArousalInstance = useRef(null);
  const chartValenceInstance = useRef(null);
  const chartPolarInstance = useRef(null);

  // === Cargar lista de videos del usuario ===
  useEffect(() => {
    const fetchVideos = async () => {
      if (!isLoaded) return;
      if (!isSignedIn || !user) {
        setLoadingVideos(false);
        setVideoError("Usuario no autenticado. Por favor inicia sesión.");
        return;
      }

      try {
        setLoadingVideos(true);
        const userIdentifier =
          user.primaryEmailAddress?.emailAddress ||
          user.email ||
          user.username ||
          "unknown";
        const url = `${LIST_VIDEOS_API}${encodeURIComponent(
          userIdentifier
        )}?type=${videoType}`;
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        const data = await response.json();
        setUserVideos(data.videos || []);
      } catch (error) {
        console.error("Error fetching videos:", error);
        setVideoError(`Error cargando videos: ${error.message}`);
        setUserVideos([]);
      } finally {
        setLoadingVideos(false);
      }
    };
    fetchVideos();
  }, [user, videoType, isLoaded, isSignedIn]);

  // === Cargar video seleccionado ===
  useEffect(() => {
    const fetchVideo = async () => {
      if (!videoUid || !user) return;
      setVideoError("");
      const username = user.username || user.email || "unknown";
      const videoUrl = `${VIDEO_API}${videoUid}?type=${videoType}&username=${encodeURIComponent(
        username
      )}`;

      try {
        const response = await fetch(videoUrl);
        if (response.ok && videoRef.current) {
          videoRef.current.src = videoUrl;
        } else {
          const errorData = await response.json();
          setVideoError(
            `Error ${response.status}: ${errorData.detail || "Video no encontrado"}`
          );
        }
      } catch {
        setVideoError("Error de conexión al cargar el video");
      }
    };
    fetchVideo();
  }, [videoUid, videoType, user]);

  // === Helpers para series con valores faltantes ===
  const ensureSeriesLength = (dict, source, lengthToHave) => {
    // Si no existe la serie, crearla con 'lengthToHave' nulls
    if (!dict[source]) {
      dict[source] = Array(lengthToHave).fill(null);
    } else if (dict[source].length < lengthToHave) {
      // Si existe pero es más corta, rellenar hasta lengthToHave con nulls
      const missing = lengthToHave - dict[source].length;
      dict[source].push(...Array(missing).fill(null));
    }
  };

  // === Cargar datos de emociones (todas las fuentes) con tolerancia a faltantes ===
  useEffect(() => {
    const fetchCharts = async () => {
      try {
        let lastEndTimeInSeconds = 0;
        let maxEndTimeInSeconds = null;
        const windowSize = 3;
        const labels = [];

        // trabajamos con copias mutables locales y luego seteamos estado al final
        const datasetsArousal = {};
        const datasetsValence = {};

        // Última ventana
        const lastWindowRes = await fetch(LAST_WINDOW_URL);
        if (!lastWindowRes.ok) throw new Error("No se pudo obtener last_window");
        const lastWindowJson = await lastWindowRes.json();
        const lastWindow = lastWindowJson.last_window; // ej "12s-15s"
        const timeMatch = lastWindow?.match(/(\d+)s-(\d+)s/);
        if (!timeMatch) throw new Error("Formato de last_window inválido");
        maxEndTimeInSeconds = parseInt(timeMatch[2], 10);

        let windowIndex = 0;
        while (lastEndTimeInSeconds < maxEndTimeInSeconds) {
          const start = lastEndTimeInSeconds;
          const end = start + windowSize;
          const windowLabel = `${start}s-${end}s`;
          labels.push(windowLabel);

          try {
            const res = await fetch(`${API_BASE}${windowLabel}`);
            if (!res.ok) throw new Error(`Error HTTP ${res.status}`);
            const json = await res.json();

            // Emotion dominante para el polar chart
            const feelingValue = json.feeling || "";
            setFeelingData((prev) => [...prev, feelingValue]);

            // Fuentes presentes en ESTA ventana
            const currentSources = Object.keys(json.data || {});

            // 1) Asegurar que TODAS las series conocidas hasta ahora tengan un slot
            const allKnownArousalSources = Object.keys(datasetsArousal);
            const allKnownValenceSources = Object.keys(datasetsValence);

            allKnownArousalSources.forEach((src) =>
              ensureSeriesLength(datasetsArousal, src, windowIndex)
            );
            allKnownValenceSources.forEach((src) =>
              ensureSeriesLength(datasetsValence, src, windowIndex)
            );

            // 2) Para cada fuente presente, asegurar backfill y pushear su valor o null según exista
            currentSources.forEach((source) => {
              const vals = json.data[source] || {};

              // AROUSAL
              if (typeof vals.arousal === "number") {
                ensureSeriesLength(datasetsArousal, source, windowIndex);
                datasetsArousal[source].push(vals.arousal);
              } else {
                // si la fuente no trae arousal en esta ventana:
                ensureSeriesLength(datasetsArousal, source, windowIndex);
                datasetsArousal[source].push(null);
              }

              // VALENCE
              if (typeof vals.valence === "number") {
                ensureSeriesLength(datasetsValence, source, windowIndex);
                datasetsValence[source].push(vals.valence);
              } else {
                ensureSeriesLength(datasetsValence, source, windowIndex);
                datasetsValence[source].push(null);
              }
            });

            // 3) Para las fuentes ya conocidas que NO aparecieron en esta ventana, pushear null
            // (ya las “equalizamos” al principio… pero si alguna serie aún quedó corta, la igualamos ahora)
            Object.keys(datasetsArousal).forEach((src) => {
              if (datasetsArousal[src].length === windowIndex) {
                datasetsArousal[src].push(null);
              }
            });
            Object.keys(datasetsValence).forEach((src) => {
              if (datasetsValence[src].length === windowIndex) {
                datasetsValence[src].push(null);
              }
            });
          } catch (err) {
            // Si falló esta ventana, empujar null a todo lo ya conocido para mantener alineación
            Object.keys(datasetsArousal).forEach((src) => {
              ensureSeriesLength(datasetsArousal, src, windowIndex);
              datasetsArousal[src].push(null);
            });
            Object.keys(datasetsValence).forEach((src) => {
              ensureSeriesLength(datasetsValence, src, windowIndex);
              datasetsValence[src].push(null);
            });
            console.warn(`Error en ventana ${windowLabel}:`, err);
          }

          lastEndTimeInSeconds = end;
          windowIndex += 1;
        }

        setWindowLabels(labels);
        setArousalData(datasetsArousal);
        setValenceData(datasetsValence);
        setLoading(false);
      } catch (err) {
        console.error("Error fetching chart data:", err);
        setLoading(false);
      }
    };

    fetchCharts();
  }, []);

  // === Dibujar gráficos de Arousal y Valence ===
  useEffect(() => {
    if (windowLabels.length === 0) return;

    if (chartArousalInstance.current) chartArousalInstance.current.destroy();
    if (chartValenceInstance.current) chartValenceInstance.current.destroy();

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

    // Filtrar fuentes que tengan al menos un número válido (no todo null)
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
      spanGaps: false,
      fill: false,
      tension: 0.35,
    }));

    const valenceDatasets = valenceSources.map((source, idx) => ({
      label: `Valence - ${source}`,
      data: valenceData[source],
      borderColor: colors[idx % colors.length],
      backgroundColor: colors[idx % colors.length] + "33",
      spanGaps: false,
      fill: false,
      tension: 0.35,
    }));

    chartArousalInstance.current = new Chart(chartArousalRef.current, {
      type: "line",
      data: { labels: windowLabels, datasets: arousalDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { y: { beginAtZero: true } },
        plugins: { legend: { position: "top" } },
      },
    });

    chartValenceInstance.current = new Chart(chartValenceRef.current, {
      type: "line",
      data: { labels: windowLabels, datasets: valenceDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { y: { beginAtZero: true } },
        plugins: { legend: { position: "top" } },
      },
    });

    return () => {
      if (chartArousalInstance.current) chartArousalInstance.current.destroy();
      if (chartValenceInstance.current) chartValenceInstance.current.destroy();
    };
  }, [windowLabels, arousalData, valenceData]);

  // === Gráfico polar de emociones ===
  useEffect(() => {
    const canvas = chartPolarRef.current;
    if (!canvas || feelingData.length === 0) return;

    if (chartPolarInstance.current) {
      try {
        chartPolarInstance.current.destroy();
      } catch {}
      chartPolarInstance.current = null;
    }

    const emotionCounts = feelingData.reduce((acc, emotion) => {
      if (!emotion || emotion === "") return acc;
      acc[emotion] = (acc[emotion] || 0) + 1;
      return acc;
    }, {});

    const labels = Object.keys(emotionCounts);
    const data = Object.values(emotionCounts);
    if (labels.length === 0) return;

    const ctx = canvas.getContext("2d");
    chartPolarInstance.current = new Chart(ctx, {
      type: "polarArea",
      data: {
        labels,
        datasets: [
          {
            label: "Cantidad de emociones",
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
        scales: {
          r: {
            ticks: { display: false },
            grid: { color: "rgba(0,0,0,0.05)" },
          },
        },
        plugins: {
          legend: { position: "right" },
          title: {
            display: true,
            text: "Distribución de Emociones Detectadas",
          },
        },
      },
    });

    return () => {
      if (chartPolarInstance.current) chartPolarInstance.current.destroy();
    };
  }, [feelingData]);

  // === Render ===
  return (
    <div className="layout-wrapper layout-content-navbar">
      <div className="layout-container">
        {/* Sidebar */}
        <aside
          id="layout-menu"
          className="layout-menu menu-vertical menu bg-menu-theme"
        >
          <div className="app-brand demo">
            <Link to="/" className="app-brand-link">
              <span className="app-brand-text demo menu-text fw-bold">
                Fiusense
              </span>
            </Link>
          </div>
          <ul className="menu-inner py-1">
            <li className="menu-item">
              <Link to="/" className="menu-link">
                <i className="menu-icon tf-icons ti ti-camera"></i>
                <div>Camera</div>
              </Link>
            </li>
            <li className="menu-item">
              <Link to="/upload" className="menu-link">
                <i className="menu-icon tf-icons ti ti-upload"></i>
                <div>Upload Video</div>
              </Link>
            </li>
            <li className="menu-item active">
              <Link to="/dashboard" className="menu-link">
                <i className="menu-icon tf-icons ti ti-home"></i>
                <div>Dashboard</div>
              </Link>
            </li>
          </ul>
        </aside>

        {/* Contenido principal */}
        <div className="layout-page">
          <nav className="layout-navbar container-xxl navbar navbar-expand-xl navbar-detached align-items-center bg-navbar-theme">
            <div className="navbar-nav-right d-flex align-items-center ms-auto">
              <UserButton />
            </div>
          </nav>

          <div className="content-wrapper">
            <div className="container-xxl flex-grow-1 container-p-y">
              <h4 className="fw-bold py-3 mb-4">Análisis de Sesión</h4>

              {/* Selección de video */}
              <div className="card mb-4">
                <div className="card-header">
                  <h5 className="card-title mb-0">🎬 Selección de Video</h5>
                </div>
                <div className="card-body">
                  <div className="row g-3">
                    <div className="col-md-6">
                      <label className="form-label">Mis Videos:</label>
                      {loadingVideos ? (
                        <div className="form-control d-flex align-items-center">
                          <div
                            className="spinner-border spinner-border-sm me-2"
                            role="status"
                          ></div>
                          Cargando videos...
                        </div>
                      ) : videoError ? (
                        <div className="alert alert-danger mb-0">
                          <strong>Error:</strong> {videoError}
                        </div>
                      ) : userVideos.length > 0 ? (
                        <select
                          className="form-select"
                          value={videoUid}
                          onChange={(e) => setVideoUid(e.target.value)}
                        >
                          <option value="">Selecciona un video...</option>
                          {userVideos.map((video) => (
                            <option key={video.uid} value={video.uid}>
                              {video.uid.substring(0, 8)}...
                              {video.uid.substring(video.uid.length - 8)} (
                              {(video.size / 1024 / 1024).toFixed(1)}MB -{" "}
                              {new Date(
                                video.created * 1000
                              ).toLocaleDateString()}
                              )
                            </option>
                          ))}
                        </select>
                      ) : (
                        <div className="alert alert-info mb-0">
                          <small>
                            📹 No tienes videos subidos aún.
                            <br />
                            <Link to="/" className="alert-link">
                              Ve a la cámara para grabar tu primer video
                            </Link>
                          </small>
                        </div>
                      )}
                    </div>
                    <div className="col-md-3">
                      <label className="form-label">Tipo:</label>
                      <select
                        className="form-select"
                        value={videoType}
                        onChange={(e) => {
                          setVideoType(e.target.value);
                          setVideoUid("");
                        }}
                      >
                        <option value="face">Face</option>
                        <option value="context">Context</option>
                      </select>
                    </div>
                  </div>
                </div>
              </div>

              {/* Gráficos */}
              <div className="card mb-4">
                <div className="card-header">
                  <h5 className="card-title mb-0">Arousal</h5>
                </div>
                <div className="card-body">
                  {loading ? (
                    <div className="text-center p-4">
                      <div
                        className="spinner-border text-primary"
                        role="status"
                      ></div>
                    </div>
                  ) : (
                    <canvas
                      ref={chartArousalRef}
                      className="chartjs"
                      style={{ height: "300px" }}
                    ></canvas>
                  )}
                </div>
              </div>

              <div className="card mb-4">
                <div className="card-header">
                  <h5 className="card-title mb-0">Valencia</h5>
                </div>
                <div className="card-body">
                  {loading ? (
                    <div className="text-center p-4">
                      <div
                        className="spinner-border text-info"
                        role="status"
                      ></div>
                    </div>
                  ) : (
                    <canvas
                      ref={chartValenceRef}
                      className="chartjs"
                      style={{ height: "300px" }}
                    ></canvas>
                  )}
                </div>
              </div>

              <div className="card mt-4">
                <div className="card-header header-elements">
                  <div>
                    <h5 className="card-title mb-0">Distribución de emociones</h5>
                    <small className="text-muted">
                      Emociones dominantes detectadas durante la sesión
                    </small>
                  </div>
                </div>
                <div
                  className="card-body pt-2 position-relative"
                  style={{ height: "300px" }}
                >
                  <canvas
                    ref={chartPolarRef}
                    className="chartjs"
                    style={{ height: "100%" }}
                  ></canvas>
                  {feelingData.length === 0 && (
                    <div className="position-absolute top-50 start-50 translate-middle text-center">
                      <div
                        className="spinner-border text-warning"
                        role="status"
                      ></div>
                      <p className="mt-2">Cargando emociones...</p>
                    </div>
                  )}
                </div>
              </div>

              {/* Video */}
              <div className="card mt-4">
                <div className="card-header">
                  <h5 className="card-title mb-0">Reproducción de Video</h5>
                </div>
                <div className="card-body">
                  {videoError ? (
                    <div className="alert alert-danger">{videoError}</div>
                  ) : !videoUid ? (
                    <div className="alert alert-info">
                      Selecciona un video arriba para analizarlo.
                    </div>
                  ) : (
                    <video
                      ref={videoRef}
                      controls
                      style={{
                        width: "100%",
                        borderRadius: "10px",
                      }}
                    ></video>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div> 
    </div>
  );
}

export default SessionAnalysis;
