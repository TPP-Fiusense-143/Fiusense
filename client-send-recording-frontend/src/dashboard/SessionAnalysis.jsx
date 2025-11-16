import React, { useEffect, useState, useRef } from "react";
import { useUser } from "@clerk/clerk-react";
import DashboardLayout from "./DashboardLayout";
import VideoSelector from "./VideoSelector";
import EmotionCharts from "./EmotionCharts";
import EmotionalAssistant from "./EmotionalAssistant";
import "../dashboard.css";
import EmotionScatter from "./EmotionScatter";
import EmotionHeatmap from "./EmotionHeatmap";
import EmotionalChat from "./EmotionalChat";
import PlutchikWheel from "./PlutchikWheel";
import EmotionVisualization from "./EmotionVisualization";

const API_BASE = "http://localhost:8004/get-emotion-data/";
const LAST_WINDOW_URL = "http://localhost:8004/get-last-window/";
const VIDEO_API = "http://localhost:8003/get_video/";
const LIST_VIDEOS_API = "http://localhost:8003/list_videos/";
const CONTEXT_FROM_SESSION_API = "http://localhost:8004/get-context-from-session/";

const SessionAnalysis = () => {
  const { user, isLoaded, isSignedIn } = useUser();

  const [videoUid, setVideoUid] = useState("");
  const [videoType, setVideoType] = useState("face");
  const [videoError, setVideoError] = useState("");
  const [userVideos, setUserVideos] = useState([]);
  const [loadingVideos, setLoadingVideos] = useState(true);

  // Context video states
  const [contextVideoUrl, setContextVideoUrl] = useState("");
  const [contextVideoError, setContextVideoError] = useState("");
  const [loadingContextVideo, setLoadingContextVideo] = useState(false);

  const [arousalData, setArousalData] = useState({});
  const [valenceData, setValenceData] = useState({});
  const [feelingData, setFeelingData] = useState([]);
  const [windowLabels, setWindowLabels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const videoRef = useRef(null);
  const contextVideoRef = useRef(null);
  const fullscreenContainerRef = useRef(null);
  const [currentVideoTime, setCurrentVideoTime] = useState(0);

  const [liveEmotion, setLiveEmotion] = useState("");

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
        const videos = data.videos || [];
        setUserVideos(videos);

        // ✅ Seleccionar automáticamente el primer video si existe
        if (videos.length > 0 && !videoUid) {
          setVideoUid(videos[0].uid); 
        }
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
      const username = user.username || user.email || "unknown";
      const videoUrl = `${VIDEO_API}${videoUid}?type=${videoType}&username=${encodeURIComponent(
        username
      )}`;

      try {
        const response = await fetch(videoUrl);
        if (response.ok && videoRef.current) {
          videoRef.current.src = videoUrl;
        } else {
          setVideoError("Video no encontrado.");
        }
      } catch {
        setVideoError("Error de conexión al cargar el video");
      }
    };
    fetchVideo();
  }, [videoUid, videoType, user]);

  // === Cargar video de contexto ===
  useEffect(() => {
    const fetchContextVideo = async () => {
      if (!videoUid) {
        setContextVideoUrl("");
        setContextVideoError("");
        return;
      }

      setLoadingContextVideo(true);
      setContextVideoError("");
      
      try {
        const response = await fetch(`${CONTEXT_FROM_SESSION_API}${videoUid}`);
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        if (data.url) {
          setContextVideoUrl(data.url);
          console.log("🎬 Context video loaded:", data.url);
        } else {
          setContextVideoError("No context video found for this session");
        }
      } catch (error) {
        console.error("Error fetching context video:", error);
        setContextVideoError(`Error loading context video: ${error.message}`);
      } finally {
        setLoadingContextVideo(false);
      }
    };
    
    fetchContextVideo();
  }, [videoUid]);

  // === Cargar datos de emociones ===
  useEffect(() => {
    const fetchCharts = async () => {
      if (!videoUid) {
        // Si no hay video seleccionado, limpiar los datos
        setWindowLabels([]);
        setArousalData({});
        setValenceData({});
        setFeelingData([]);
        setLoading(false);
        return;
      }

      setLoading(true);
      try {
        const lastRes = await fetch(LAST_WINDOW_URL + videoUid);
        if (!lastRes.ok) throw new Error("No se pudo obtener last_window");
        const lastJson = await lastRes.json();
        const match = lastJson.last_window?.match(/(\d+)s-(\d+)s/);
        if (!match) throw new Error("Formato inválido de ventana");
        const maxEnd = parseInt(match[2]);
        
        const windowSize = parseInt(match[2]) - parseInt(match[1]);

        let labels = [];
        let arousalDict = {};
        let valenceDict = {};
        let feelings = [];

        for (let t = 0; t < maxEnd; t += windowSize) {
          const label = `${t}s-${t + windowSize}s`;
          labels.push(label);
          try {
            const res = await fetch(`${API_BASE}${videoUid}/${label}`);
            if (!res.ok) continue;
            const json = await res.json();
            feelings.push(json.feeling || "");
            const sources = Object.keys(json.data || {});
            sources.forEach((src) => {
              arousalDict[src] = arousalDict[src] || [];
              valenceDict[src] = valenceDict[src] || [];
              arousalDict[src].push(json.data[src]?.arousal ?? null);
              valenceDict[src].push(json.data[src]?.valence ?? null);
            });
          } catch (err) {
            console.warn("Error en ventana", label, err);
          }
        }

        setWindowLabels(labels);
        setArousalData(arousalDict);
        setValenceData(valenceDict);

        console.log("Arousal Data:", arousalDict);
        console.log("valence Data:", valenceDict);
        setFeelingData(feelings);
        setLoading(false);
      } catch (err) {
        console.error(err);
        setLoading(false);
      }
    };
    fetchCharts();
  }, [videoUid]); // Agregar videoUid como dependencia

  // === Sincronización de videos ===
  const handleMainVideoPlay = () => {
    if (contextVideoRef.current) {
      contextVideoRef.current.play();
    }
  };

  const handleMainVideoPause = () => {
    if (contextVideoRef.current) {
      contextVideoRef.current.pause();
    }
  };

  const handleMainVideoSeeked = () => {
    if (contextVideoRef.current && videoRef.current) {
      contextVideoRef.current.currentTime = videoRef.current.currentTime;
    }
  };

  // Configurar event listeners cuando los videos se cargan
  useEffect(() => {
  const mainVideo = videoRef.current;

  if (mainVideo) {
    // --- Eventos ya existentes ---
    mainVideo.addEventListener('play', handleMainVideoPlay);
    mainVideo.addEventListener('pause', handleMainVideoPause);
    mainVideo.addEventListener('seeked', handleMainVideoSeeked);

    // --- ✅ Evento nuevo: sincronización emocional ---
    const handleTimeUpdate = () => {
      setCurrentVideoTime(mainVideo.currentTime);
      if (!feelingData || feelingData.length === 0) return;

      const currentSec = Math.floor(mainVideo.currentTime);
      const windowIndex = Math.floor(currentSec / 3); // cada ventana = 3 segundos

      if (windowIndex >= 0 && windowIndex < feelingData.length) {
        const emotion = feelingData[windowIndex];
        setLiveEmotion(emotion || "");
      }
    };

    mainVideo.addEventListener("timeupdate", handleTimeUpdate);

    // Cleanup
    return () => {
      mainVideo.removeEventListener('play', handleMainVideoPlay);
      mainVideo.removeEventListener('pause', handleMainVideoPause);
      mainVideo.removeEventListener('seeked', handleMainVideoSeeked);
      mainVideo.removeEventListener("timeupdate", handleTimeUpdate);
    };
  }
}, [videoUid, contextVideoUrl, feelingData]);

  // === Manejar fullscreen ===
  const handleFullscreen = () => {
    const container = fullscreenContainerRef.current;
    if (!container) return;

    if (!document.fullscreenElement) {
      container.requestFullscreen().then(() => {
        setIsFullscreen(true);
      }).catch(err => {
        console.error('Error entering fullscreen:', err);
      });
    } else {
      document.exitFullscreen().then(() => {
        setIsFullscreen(false);
      }).catch(err => {
        console.error('Error exiting fullscreen:', err);
      });
    }
  };

  // Escuchar cambios de fullscreen
  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };

    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => {
      document.removeEventListener('fullscreenchange', handleFullscreenChange);
    };
  }, []);

  return (
    <DashboardLayout>
      <h4 className="fw-bold py-3 mb-4">Análisis de Sesión</h4>

      {/* Selector de video */}
      <VideoSelector
        userVideos={userVideos}
        videoUid={videoUid}
        setVideoUid={setVideoUid}
        videoType={videoType}
        setVideoType={setVideoType}
        loadingVideos={loadingVideos}
        videoError={videoError}
      />

      {/* Gráficos */}
      <EmotionCharts
        windowLabels={windowLabels}
        arousalData={arousalData}
        valenceData={valenceData}
        feelingData={feelingData}
        loading={loading}
      />

      <EmotionScatter
        windowLabels={windowLabels}
        arousalData={arousalData}
        valenceData={valenceData}
      />

      {/* <EmotionHeatmap
        valenceData={valenceData}
        arousalData={arousalData}
        windowLabels={windowLabels}
      /> */}


      {/* Reproductor de video */}
      <div className="card mt-4">
        <div className="card-header d-flex justify-content-between align-items-center">
          <div>
            <h5 className="card-title mb-0">Reproducción de Video</h5>
            {loadingContextVideo && (
              <small className="text-muted">Cargando video de contexto...</small>
            )}
          </div>
          {videoUid && !videoError && (
            <button 
              className="btn btn-outline-primary btn-sm"
              onClick={handleFullscreen}
              title="Pantalla completa"
            >
              <i className={`bx ${isFullscreen ? 'bx-exit-fullscreen' : 'bx-fullscreen'}`}></i>
            </button>
          )}
        </div>
        <div className="card-body">
          {videoError ? (
            <div className="alert alert-danger">{videoError}</div>
          ) : !videoUid ? (
            <div className="alert alert-info">
              Selecciona un video arriba para analizarlo.
            </div>
          ) : (
            <div 
              ref={fullscreenContainerRef}
              style={{ 
                position: 'relative', 
                width: '100%',
                backgroundColor: isFullscreen ? '#000' : 'transparent'
              }}
            >
              {/* Video principal (face video) */}
              <video
                ref={videoRef}
                controls
                controlsList="nofullscreen"
                style={{
                  width: "100%",
                  borderRadius: isFullscreen ? "0" : "10px",
                  height: isFullscreen ? "100vh" : "auto",
                  objectFit: isFullscreen ? "contain" : "cover"
                }}
              ></video>
              
              {/* Video de contexto en la esquina */}
              {contextVideoUrl && !contextVideoError && (
                <video
                  ref={contextVideoRef}
                  muted
                  style={{
                    position: 'absolute',
                    top: isFullscreen ? '20px' : '15px',
                    right: isFullscreen ? '20px' : '15px',
                    width: isFullscreen ? '320px' : '280px',
                    height: isFullscreen ? '180px' : '157px',
                    borderRadius: '8px',
                    border: '2px solid #fff',
                    boxShadow: '0 4px 12px rgba(0,0,0,0.4)',
                    zIndex: 1000,
                    backgroundColor: '#000',
                    objectFit: 'cover'
                  }}
                  src={contextVideoUrl}
                ></video>
              )}
              
              {/* Indicador de error del video de contexto */}
              {contextVideoError && (
                <div 
                  style={{
                    position: 'absolute',
                    top: isFullscreen ? '20px' : '15px',
                    right: isFullscreen ? '20px' : '15px',
                    width: isFullscreen ? '320px' : '280px',
                    height: isFullscreen ? '180px' : '157px',
                    backgroundColor: 'rgba(220, 53, 69, 0.1)',
                    border: '2px solid #dc3545',
                    borderRadius: '8px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: isFullscreen ? '14px' : '12px',
                    color: '#dc3545',
                    textAlign: 'center',
                    padding: '10px',
                    zIndex: 1000
                  }}
                >
                  <small>Sin video de contexto</small>
                </div>
              )}
              
              {/* Etiqueta del video de contexto */}
              {contextVideoUrl && !contextVideoError && (
                <div 
                  style={{
                    position: 'absolute',
                    top: isFullscreen ? '20px' : '15px',
                    right: isFullscreen ? '20px' : '15px',
                    backgroundColor: 'rgba(0,0,0,0.8)',
                    color: '#fff',
                    fontSize: isFullscreen ? '12px' : '10px',
                    padding: isFullscreen ? '4px 8px' : '2px 6px',
                    borderRadius: '4px',
                    zIndex: 1001
                  }}
                >
                  Contexto
                </div>
              )}
              
              {/* Instrucciones de fullscreen */}
              {isFullscreen && (
                <div 
                  style={{
                    position: 'absolute',
                    top: '20px',
                    left: '20px',
                    backgroundColor: 'rgba(0,0,0,0.8)',
                    color: '#fff',
                    fontSize: '12px',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    zIndex: 1001
                  }}
                >
                  Presiona ESC para salir de pantalla completa
                </div>
              )}
            </div>
          )}
        </div>
      </div>


      {/* <div className="card mt-4">
        <div className="card-header">
          <h5 className="card-title mb-0">Mapa Emocional (Modelo de Plutchik)</h5>
        </div>
        <div className="card-body d-flex justify-content-center">
          <PlutchikWheel dominantEmotion={liveEmotion} />
        </div>
      </div> */}


      {/* Visualización combinada de Russell + Plutchik */}
      <div className="card mt-4">
        <div className="card-header">
          <h5 className="card-title mb-0">Mapa Multimodal de Emociones</h5>
        </div>
        <div className="card-body">
          <EmotionVisualization
            dominantEmotion={liveEmotion}
            windowLabels={windowLabels}
            arousalData={arousalData}
            valenceData={valenceData}
            liveEmotion={liveEmotion}
            currentVideoTime={currentVideoTime}
          />
        </div>
      </div>


      {/* Asistente emocional */}
      <EmotionalAssistant
        arousalData={arousalData}
        valenceData={valenceData}
        feelingData={feelingData}
        user={user}
        videoUid={videoUid}
      />

      <EmotionalChat
        arousalData={arousalData}
        valenceData={valenceData}
        feelingData={feelingData}
        windowLabels={windowLabels} 
        user={user}
        videoUid={videoUid}
      />
    </DashboardLayout>
  );
};

export default SessionAnalysis;

