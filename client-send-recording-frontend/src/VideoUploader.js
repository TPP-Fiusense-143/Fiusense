import React, { useRef, useState } from 'react';

const FRAME_UPLOAD_URL = "http://localhost:8001/upload_image/";
const VIDEO_UPLOAD_URL = "http://localhost:8003/upload_video/";

function VideoUploader({ username }) {
  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [intervalSec, setIntervalSec] = useState(1);

  const selectFile = () => {
    fileInputRef.current.click();
  };

  const handleFileChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      // Create local download URL for the selected file
      const url = URL.createObjectURL(file);
      setDownloadUrl(url);
    }
  };

  const uploadVideoAndFrames = async () => {
    if (!selectedFile) {
      alert('No file selected!');
      return;
    }

    setUploading(true);
    
    try {
      // First upload the video
      const formData = new FormData();
      formData.append('file', selectedFile, selectedFile.name);
      formData.append('username', username);
      await fetch(VIDEO_UPLOAD_URL, { method: 'POST', body: formData });
      
      // Then extract and upload frames
      await extractFrames();
      
    } catch (e) {
      console.error('Upload error:', e);
      alert('Error during upload process');
    } finally {
      setUploading(false);
    }
  };

  const extractFrames = async () => {
    if (!selectedFile) {
      return;
    }

    // Create a video element for frame extraction
    const extractVideo = document.createElement('video');
    extractVideo.src = URL.createObjectURL(selectedFile);
    extractVideo.muted = true;
    
    return new Promise((resolve) => {
      extractVideo.addEventListener('loadedmetadata', async () => {
        const duration = extractVideo.duration;
        const frameCount = Math.floor(duration / intervalSec);
        
        for (let i = 0; i < frameCount; i++) {
          const timePosition = i * intervalSec;
          extractVideo.currentTime = timePosition;
          
          await new Promise(frameResolve => {
            extractVideo.addEventListener('seeked', async () => {
              await sendFrame(extractVideo, timePosition);
              frameResolve();
            }, { once: true });
          });
        }
        
        // Clean up
        URL.revokeObjectURL(extractVideo.src);
        resolve();
      });
    });
  };

  const sendFrame = async (videoElement, timePosition) => {
    const canvas = document.createElement('canvas');
    canvas.width = videoElement.videoWidth;
    canvas.height = videoElement.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
    
    return new Promise(resolve => {
      canvas.toBlob(async (blob) => {
        const formData = new FormData();
        formData.append('file', blob, 'frame.jpg');
        formData.append('username', username);
        
        // Create timestamp based on video position
        const now = new Date();
        const offsetTime = new Date(now.getTime() + (timePosition * 1000));
        const pad = (num, size) => String(num).padStart(size, '0');
        const year = offsetTime.getFullYear();
        const month = pad(offsetTime.getMonth() + 1, 2);
        const day = pad(offsetTime.getDate(), 2);
        const hours = pad(offsetTime.getHours(), 2);
        const minutes = pad(offsetTime.getMinutes(), 2);
        const seconds = pad(offsetTime.getSeconds(), 2);
        const ms = pad(offsetTime.getMilliseconds(), 3) + '000'; // convert ms to microseconds
        const timestamp = `${year}-${month}-${day} ${hours}:${minutes}:${seconds}.${ms}`;
        
        formData.append('timestamp', timestamp);
        formData.append('uid', 'a1');
        try {
          await fetch(FRAME_UPLOAD_URL, { method: 'POST', body: formData });
        } catch (e) {}
        resolve();
      }, 'image/jpeg');
    });
  };

  const clearFile = () => {
    setSelectedFile(null);
    setDownloadUrl(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  return (
    <div style={{ textAlign: 'center' }}>
      <h2>Video Uploader</h2>
      <div style={{ width: '480px', height: '360px', background: '#222', margin: '0 auto', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white', flexDirection: 'column' }}>
        {selectedFile ? (
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '18px', marginBottom: '10px' }}>✓ Video Selected</div>
            <div style={{ marginBottom: '5px' }}>{selectedFile.name}</div>
            <div style={{ fontSize: '14px', opacity: '0.8' }}>Size: {(selectedFile.size / 1024 / 1024).toFixed(2)} MB</div>
            <div style={{ fontSize: '14px', opacity: '0.8' }}>Type: {selectedFile.type}</div>
          </div>
        ) : (
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '18px', marginBottom: '10px' }}>📁</div>
            <div>No file selected</div>
          </div>
        )}
      </div>
      <input 
        ref={fileInputRef}
        type="file" 
        accept="video/*" 
        onChange={handleFileChange} 
        style={{ display: 'none' }} 
      />
      <div style={{ margin: '10px' }}>
        <button onClick={selectFile} disabled={uploading}>Select File</button>
        <button onClick={uploadVideoAndFrames} disabled={!selectedFile || uploading}>
          {uploading ? 'Uploading...' : 'Upload'}
        </button>
        <button onClick={clearFile} disabled={uploading}>Clear</button>
      </div>
      <div>
        <label>Frame Interval (seconds): </label>
        <input type="number" min="1" value={intervalSec} onChange={e => setIntervalSec(Number(e.target.value))} disabled={uploading} />
      </div>
      {downloadUrl && (
        <div style={{ marginTop: '10px' }}>
          <a href={downloadUrl} download={selectedFile?.name || 'video'}>
            <button>Download Video</button>
          </a>
        </div>
      )}
    </div>
  );
}

export default VideoUploader;