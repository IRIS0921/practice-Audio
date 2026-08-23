import { useEffect, useState } from "react";
import { uploadAudio } from "./api/upload";
import { useRecorder } from "./hooks/useRecorder";
import "./App.css";

const MOCK_TRANSCRIPT =
  "我在杭州东站，朋友在西湖龙翔桥地铁站，帮我们找个中间的咖啡店";

const MOCK_RECOMMENDATION =
  "建议在星巴克（湖滨银泰店）碰面，距杭州东站约 4.2 公里，距龙翔桥地铁站约 0.8 公里，两人路程差不多。";

function App() {
  const {
    isRecording,
    audioBlob,
    audioUrl,
    formattedDuration,
    formattedSize,
    error,
    handlePressStart,
    handlePressEnd,
  } = useRecorder();

  const [uploadStatus, setUploadStatus] = useState("idle");
  const [uploadedFilename, setUploadedFilename] = useState(null);
  const [uploadError, setUploadError] = useState(null);

  useEffect(() => {
    if (!audioBlob) return;

    let cancelled = false;

    const runUpload = async () => {
      setUploadStatus("uploading");
      setUploadError(null);
      setUploadedFilename(null);

      try {
        const result = await uploadAudio(audioBlob);
        if (cancelled) return;

        if (result.success) {
          setUploadedFilename(result.filename);
          setUploadStatus("success");
        } else {
          setUploadStatus("error");
          setUploadError("上传失败，请重试");
        }
      } catch {
        if (cancelled) return;
        setUploadStatus("error");
        setUploadError("上传失败，请确认后端已启动在 8003 端口");
      }
    };

    runUpload();

    return () => {
      cancelled = true;
    };
  }, [audioBlob]);

  const handlePointerDown = (event) => {
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    handlePressStart();
  };

  const handlePointerUp = (event) => {
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    handlePressEnd();
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1 className="app-title">语音约碰面</h1>
        <p className="app-subtitle">按住说话，帮你找个中间的碰面地点</p>
      </header>

      <main className="app-main">
        <button
          type="button"
          className={`record-button${isRecording ? " record-button--active" : ""}`}
          aria-label={isRecording ? "正在录音，松开结束" : "按住录音"}
          aria-pressed={isRecording}
          onPointerDown={handlePointerDown}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          onContextMenu={(event) => event.preventDefault()}
        >
          <span className="record-icon" aria-hidden="true" />
          <span className="record-label">
            {isRecording ? "录制中…" : "按住说话"}
          </span>
        </button>

        {error && (
          <p className="record-error" role="alert">
            {error}
          </p>
        )}

        {audioUrl && (
          <section className="recording-preview" aria-label="录音预览">
            <h2 className="recording-preview-heading">录音预览</h2>
            <div className="recording-meta">
              <span>时长：{formattedDuration}</span>
              <span>大小：{formattedSize}</span>
              <span>格式：webm</span>
            </div>
            <audio className="recording-player" controls src={audioUrl}>
              您的浏览器不支持音频播放
            </audio>
          </section>
        )}

        <section className="result-panel" aria-label="识别与推荐结果">
          <h2 className="result-heading">识别与推荐</h2>

          <div className="result-block">
            <p className="result-label">上传结果</p>
            {uploadStatus === "uploading" && (
              <p className="result-text">正在上传音频…</p>
            )}
            {uploadStatus === "success" && uploadedFilename && (
              <p className="result-text result-text--highlight">
                已保存：{uploadedFilename}
              </p>
            )}
            {uploadStatus === "error" && uploadError && (
              <p className="result-text result-text--error">{uploadError}</p>
            )}
            {uploadStatus === "idle" && (
              <p className="result-text result-text--muted">录音后将自动上传</p>
            )}
          </div>

          <div className="result-block">
            <p className="result-label">识别文字</p>
            <p className="result-text">{MOCK_TRANSCRIPT}</p>
          </div>

          <div className="result-block">
            <p className="result-label">推荐结果</p>
            <p className="result-text result-text--highlight">
              {MOCK_RECOMMENDATION}
            </p>
          </div>
        </section>

        <button type="button" className="play-button" aria-label="播放推荐语音">
          <span className="play-icon" aria-hidden="true" />
          <span>播放语音</span>
        </button>
      </main>
    </div>
  );
}

export default App;
