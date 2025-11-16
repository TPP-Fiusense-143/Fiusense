import React from "react";
import { Link } from "react-router-dom";

const VideoSelector = ({
  userVideos,
  videoUid,
  setVideoUid,
  videoType,
  setVideoType,
  loadingVideos,
  videoError,
}) => (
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
              <div className="spinner-border spinner-border-sm me-2" role="status"></div>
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
                  {video.uid.substring(0, 8)}...{video.uid.slice(-8)} (
                  {(video.size / 1024 / 1024).toFixed(1)}MB -{" "}
                  {new Date(video.created * 1000).toLocaleDateString()})
                </option>
              ))}
            </select>
          ) : (
            <div className="alert alert-info mb-0">
              <small>
                📹 No tienes videos subidos aún.{" "}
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
);

export default VideoSelector;
