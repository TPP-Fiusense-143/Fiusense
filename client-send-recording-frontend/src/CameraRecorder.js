import { useRef, useState, useEffect } from 'react';
import { fetchEmotionResultApi, fetchVideoStorageApi, fetchGatewayHeartRateApi, fetchGatewayImageApi } from "./http/apisConnector";
import { saveConfig } from './common';

function CameraRecorder({ username }) {
  const videoRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const frameIntervalRef = useRef(null);

  const [recording, setRecording] = useState(false);
  const [stream, setStream] = useState(null);
  const [chunks, setChunks] = useState([]);
  const [intervalSec, setIntervalSec] = useState(1);
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [relojConectado, setRelojConectado] = useState(false);
  const [contextVideos, setContextVideos] = useState([]);
  const [selectedContextId, setSelectedContextId] = useState(null);
  const [selectedContextUrl, setSelectedContextUrl] = useState(null);
  const [currentSessionId, setCurrentSessionId] = useState(null);

  const [showConfig, setShowConfig] = useState(false);

  // ✅ ESTADOS REALES
  const [windowSizeSec, setWindowSizeSec] = useState(3);
  const [fps, setFps] = useState(1);
  const [ponderaciones, setPonderaciones] = useState({
    HeartRateArousal: 1,
    DeepfaceArousal: 1,
    DeepfaceValence: 1,
    ArousalProcessor: 1,
    ValenceProcessor: 1,
  });

  // ✅ ESTADOS TEMPORALES (SOLO PARA EL MODAL)
  const [tempWindowSizeSec, setTempWindowSizeSec] = useState(windowSizeSec);
  const [tempFps, setTempFps] = useState(fps);
  const [tempPonderaciones, setTempPonderaciones] = useState({ ...ponderaciones });

  // ✅ RESET TOTAL (temporales)
  const handleResetConfig = () => {
    setTempWindowSizeSec(3);
    setTempFps(1);
    setTempPonderaciones({
      HeartRateArousal: 1,
      DeepfaceArousal: 1,
      DeepfaceValence: 1,
      ArousalProcessor: 1,
      ValenceProcessor: 1,
    });
  };

  // ✅ CÁMARA
  const startCamera = async () => {
    const s = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    if (videoRef.current) {
      videoRef.current.srcObject = s;
      videoRef.current.muted = true;
    }
    setStream(s);
  };

  // ✅ START RECORDING
  const startRecording = async () => {
    if (!stream) {
      alert('Camera not started!');
      return;
    }
    setChunks([]);
    setRecording(true);

    // Obtener sessionID
    const sessionId = await saveSession();
    if (sessionId) {
      setCurrentSessionId(sessionId);
    }

    if (relojConectado) {
      await fetchGatewayHeartRateApi("updateListoParaTransmitir/" + sessionId, "PUT", { listo: true });
    }

    // Play video contexto
    const ctxVid = document.getElementById("contextVideo");
    if (ctxVid) ctxVid.play();

    try {
      mediaRecorderRef.current = new window.MediaRecorder(stream, { mimeType: 'video/webm' });
    } catch (err) {
      alert('Error initializing MediaRecorder: ' + err);
      setRecording(false);
      return;
    }

    mediaRecorderRef.current.ondataavailable = (e) => {
      if (e.data.size > 0) setChunks(prev => [...prev, e.data]);
    };

    mediaRecorderRef.current.onerror = (e) => {
      alert('MediaRecorder error: ' + e.error.name);
      setRecording(false);
    };

    mediaRecorderRef.current.start(1000);
    frameIntervalRef.current = setInterval(() => sendFrame(sessionId), intervalSec * 1000);
  };

  // ✅ STOP RECORDING
  const stopRecording = async () => {
    if (relojConectado) {
      await fetchGatewayHeartRateApi("updateListoParaTransmitir/" + currentSessionId, "PUT", { listo: false });
    }

    setRecording(false);
    clearInterval(frameIntervalRef.current);

    mediaRecorderRef.current.onstop = async () => {
      const blob = new Blob(chunks, { type: 'video/webm' });
      const url = URL.createObjectURL(blob);
      setDownloadUrl(url);
      await sendVideo();
    };

    mediaRecorderRef.current.stop();
  };

  // ✅ FRAME CAPTURE
  const sendFrame = async (sessionId) => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;

    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0);

    canvas.toBlob(async (blob) => {
      const formData = new FormData();
      formData.append('file', blob, 'frame.jpg');
      formData.append('username', username);
      formData.append('timestamp', getTimestamp());
      formData.append('session_id', sessionId);

      await fetchGatewayImageApi("upload_image/", "POST", formData, false);
    }, 'image/jpeg');
  };

  // ✅ SEND VIDEO
  const sendVideo = async () => {
    const blob = new Blob(chunks, { type: 'video/webm' });
    const formData = new FormData();
    formData.append('file', blob, 'video.webm');
    formData.append('username', username);
    formData.append('session_id', currentSessionId);

    await fetchVideoStorageApi("upload_video/", "POST", formData, false);
  };

  // ✅ HEART RATE SYNC
  const syncHeartRate = async () => {
    const res = await fetchGatewayHeartRateApi("relojConectado", "GET");
    const data = await res.json();

    if (data.connected) {
      alert("✅ Reloj conectado.");
      setRelojConectado(true);
    } else {
      alert("⚠️ No conectado.");
      setRelojConectado(false);
    }
  };

  // ✅ LOAD CONTEXT VIDEOS
  const fetchContextVideos = async () => {
    try {
      const res = await fetchEmotionResultApi("get-contexts-videos", "GET");

      if (!res.ok) throw new Error("Error al cargar contextos");

      const data = await res.json();
      setContextVideos(data);
    } catch {
      setContextVideos([
        { id: "1", url: "https://www.w3schools.com/html/mov_bbb.mp4", description: "Video de prueba A" },
        { id: "2", url: "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4", description: "Video de prueba B" },
      ]);
    }
  };

  // ✅ SAVE SESSION
  const saveSession = async () => {
    try {
      const session = {
        context_video_id: selectedContextId,
        start_time: new Date().toISOString(),
        end_time: null
      };

      const res = await fetchEmotionResultApi("sessions", "POST", session);
      if (!res.ok) throw new Error();

      const data = await res.json();
      return data.id;
    } catch {
      alert("No se pudo guardar la sesión");
      return null;
    }
  };

  // ✅ TIMESTAMP
  function getTimestamp() {
    const now = new Date();
    const pad = (n, size) => String(n).padStart(size, '0');
    return `${now.getFullYear()}-${pad(now.getMonth()+1,2)}-${pad(now.getDate(),2)} `
      + `${pad(now.getHours(),2)}:${pad(now.getMinutes(),2)}:${pad(now.getSeconds(),2)}.`
      + `${pad(now.getMilliseconds(),3)}000`;
  }

  useEffect(() => {
    fetchContextVideos();
  }, []);

  return (
    <div className="container text-center my-4 position-relative">

      {/* VIDEO CONTEXT + CAMERA */}
      <div className="position-relative d-inline-block">
        <video
          id="contextVideo"
          className="border bg-black rounded"
          style={{ width: '1024px', height: '560px' }}
          playsInline
          muted
          src={selectedContextUrl || undefined}
        />
        <video
          ref={videoRef}
          autoPlay
          playsInline
          className="border bg-dark rounded position-absolute"
          style={{ width: '150px', height: '100px', top: '15px', right: '15px', zIndex: 10 }}
        />
      </div>

      {/* SELECTOR + BOTONES */}
      <div className="d-flex flex-column align-items-center gap-3 mt-4">

        {contextVideos.length > 0 && (
          <select
            onChange={(e) => {
              const vid = contextVideos.find((v) => String(v.id) === e.target.value);
              if (vid) {
                setSelectedContextId(vid.id);
                setSelectedContextUrl(vid.url);
              }
            }}
            defaultValue=""
            className="form-select w-auto"
          >
            <option value="" disabled>Elegir video...</option>
            {contextVideos.map((v) => (
              <option key={v.id} value={v.id}>{v.description}</option>
            ))}
          </select>
        )}

        <div className="btn-group" role="group">
          <button onClick={syncHeartRate} className="btn btn-primary">Sincronizar HeartRate</button>
          <button onClick={startCamera} className="btn btn-success" disabled={!!stream}>Start Camera</button>
          <button onClick={startRecording} className="btn btn-warning" disabled={!stream || recording}>Record</button>
          <button onClick={stopRecording} className="btn btn-danger" disabled={!recording}>Stop</button>

          <button
            className="btn btn-secondary"
            onClick={() => {
              // ✅ Cuando abrís config → se copian los valores
              setTempWindowSizeSec(windowSizeSec);
              setTempFps(fps);
              setTempPonderaciones({ ...ponderaciones });
              setShowConfig(true);
            }}
          >
            Configuración
          </button>
        </div>
      </div>

      {/* INTERVAL */}
      <div className="mt-4">
        <label className="form-label me-2">Frame Interval (seconds):</label>
        <input
          type="number"
          min="1"
          value={intervalSec}
          onChange={(e) => setIntervalSec(Number(e.target.value))}
          disabled={recording}
          className="form-control d-inline-block w-auto"
        />
      </div>

      {/* DESCARGA */}
      {downloadUrl && (
        <div className="mt-3">
          <a href={downloadUrl} download="video.webm" className="btn btn-outline-secondary">
            Download Video
          </a>
        </div>
      )}

      {/* ✅ MODAL COMPLETO */}
      {showConfig && (
        <div
          className="modal fade show"
          style={{
            display: "block",
            backgroundColor: "rgba(0, 0, 0, 0.6)",
            backdropFilter: "blur(3px)",
          }}
          tabIndex="-1"
        >
          <div className="modal-dialog modal-dialog-centered modal-lg">
            <div className="modal-content rounded-4 shadow-lg p-3" style={{ backgroundColor: "white" }}>

              {/* HEADER */}
              <div className="modal-header" style={{ backgroundColor: "white", borderBottom: "none" }}>
                <h5 className="modal-title">Configuración</h5>
                <button type="button" className="btn-close" onClick={() => setShowConfig(false)}></button>
              </div>

              {/* BODY */}
              <div className="modal-body" style={{ backgroundColor: "white" }}>

                {/* === PONDERACIONES === */}
                <h6 className="text-start mb-3">Ponderación de fuentes</h6>

                <div className="d-flex flex-column gap-3">
                  {[
                    "HeartRateArousal",
                    "DeepfaceArousal",
                    "DeepfaceValence",
                    "ArousalProcessor",
                    "ValenceProcessor",
                  ].map((key) => (
                    <div key={key} className="d-flex align-items-center justify-content-between">
                      <label className="me-3 w-25 text-start">{key}</label>
                      <input
                        type="range"
                        min="0"
                        max="1"
                        step="0.01"
                        value={tempPonderaciones[key]}
                        onChange={(e) =>
                          setTempPonderaciones({
                            ...tempPonderaciones,
                            [key]: parseFloat(e.target.value),
                          })
                        }
                        className="form-range flex-grow-1 mx-3"
                      />
                      <span className="text-end" style={{ width: "40px" }}>
                        {tempPonderaciones[key].toFixed(2)}
                      </span>
                    </div>
                  ))}
                </div>

                <hr className="my-4" />

                {/* === WINDOW SIZE === */}
                <h6 className="text-start mb-3">Tamaño de ventana</h6>

                <div className="d-flex align-items-center justify-content-start gap-2">
                  <input
                    type="number"
                    min="1"
                    value={tempWindowSizeSec}
                    onChange={(e) => setTempWindowSizeSec(Number(e.target.value))}
                    className="form-control w-auto"
                    style={{ width: "100px" }}
                  />
                  <span>segundos</span>
                </div>

                {/* === FPS === */}
                <h6 className="text-start mb-3">FPS</h6>

                <div className="d-flex align-items-center justify-content-start gap-2">
                  <input
                    type="number"
                    min="1"
                    value={tempFps}
                    onChange={(e) => setTempFps(Number(e.target.value))}
                    className="form-control w-auto"
                    style={{ width: "100px" }}
                  />
                  <span>FPS</span>
                </div>

              </div>

              {/* FOOTER */}
              <div className="modal-footer" style={{ backgroundColor: "white", borderTop: "none" }}>
                <button
                  className="btn btn-outline-secondary"
                  onClick={handleResetConfig}
                >
                  Restablecer valores
                </button>

                <button
                  className="btn btn-secondary"
                  onClick={async () => {
                    // ✅ GUARDAR EN FRONTEND
                    setWindowSizeSec(tempWindowSizeSec);
                    setFps(tempFps);
                    setPonderaciones(tempPonderaciones);

                    // ✅ GUARDAR EN BACKEND
                    await saveConfig(tempPonderaciones, tempWindowSizeSec, tempFps);

                    setShowConfig(false);
                  }}
                >
                  Confirmar
                </button>
              </div>

            </div>
          </div>
        </div>
      )}

    </div>
  );
}

export default CameraRecorder;
