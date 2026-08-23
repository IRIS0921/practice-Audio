import { useEffect, useRef, useState } from "react";
import { recognizeAudio } from "./api/asr";
import { extractInfo } from "./api/extract";
import { finalizeResult } from "./api/finalize";
import { searchPlaces } from "./api/search";
import { uploadAudio } from "./api/upload";
import { useRecorder } from "./hooks/useRecorder";
import "./App.css";

function getErrorMessage(error, fallback) {
  return error?.response?.data?.detail || fallback;
}

function base64ToBlob(base64, mimeType) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return new Blob([bytes], { type: mimeType });
}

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

  const replyAudioRef = useRef(null);

  const [uploadStatus, setUploadStatus] = useState("idle");
  const [uploadedFilename, setUploadedFilename] = useState(null);
  const [uploadError, setUploadError] = useState(null);

  const [asrStatus, setAsrStatus] = useState("idle");
  const [recognizedText, setRecognizedText] = useState(null);
  const [asrError, setAsrError] = useState(null);

  const [extractStatus, setExtractStatus] = useState("idle");
  const [extractedInfo, setExtractedInfo] = useState(null);
  const [extractError, setExtractError] = useState(null);

  const [searchStatus, setSearchStatus] = useState("idle");
  const [searchResult, setSearchResult] = useState(null);
  const [searchError, setSearchError] = useState(null);

  const [finalizeStatus, setFinalizeStatus] = useState("idle");
  const [replyText, setReplyText] = useState(null);
  const [replyAudioUrl, setReplyAudioUrl] = useState(null);
  const [finalizeError, setFinalizeError] = useState(null);

  useEffect(() => {
    if (!audioBlob) return;

    let cancelled = false;

    const runPipeline = async () => {
      setUploadStatus("uploading");
      setUploadError(null);
      setUploadedFilename(null);
      setAsrStatus("idle");
      setRecognizedText(null);
      setAsrError(null);
      setExtractStatus("idle");
      setExtractedInfo(null);
      setExtractError(null);
      setSearchStatus("idle");
      setSearchResult(null);
      setSearchError(null);
      setFinalizeStatus("idle");
      setReplyText(null);
      setFinalizeError(null);
      setReplyAudioUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });

      let uploadSucceeded = false;
      let asrSucceeded = false;
      let extractSucceeded = false;
      let searchSucceeded = false;

      try {
        const uploadResult = await uploadAudio(audioBlob);
        if (cancelled) return;

        if (!uploadResult.success) {
          setUploadStatus("error");
          setUploadError("上传失败，请重试");
          return;
        }

        uploadSucceeded = true;
        setUploadedFilename(uploadResult.filename);
        setUploadStatus("success");

        setAsrStatus("recognizing");
        const asrResult = await recognizeAudio(audioBlob);
        if (cancelled) return;

        asrSucceeded = true;
        setRecognizedText(asrResult.text);
        setAsrStatus("success");

        setExtractStatus("extracting");
        const extractResult = await extractInfo(asrResult.text);
        if (cancelled) return;

        extractSucceeded = true;
        setExtractedInfo(extractResult);
        setExtractStatus("success");

        setSearchStatus("searching");
        const placesResult = await searchPlaces(extractResult);
        if (cancelled) return;

        searchSucceeded = true;
        setSearchResult(placesResult);
        setSearchStatus("success");

        setFinalizeStatus("finalizing");
        const finalizeResponse = await finalizeResult({
          address_a: extractResult.address_a,
          address_b: extractResult.address_b,
          category: extractResult.category,
          midpoint: placesResult.midpoint,
          places: placesResult.places,
        });
        if (cancelled) return;

        const audioBlobResult = base64ToBlob(
          finalizeResponse.audio_base64,
          finalizeResponse.audio_mime || "audio/wav"
        );
        const nextReplyUrl = URL.createObjectURL(audioBlobResult);

        setReplyText(finalizeResponse.reply_text);
        setReplyAudioUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return nextReplyUrl;
        });
        setFinalizeStatus("success");
      } catch (err) {
        if (cancelled) return;

        if (!uploadSucceeded) {
          setUploadStatus("error");
          setUploadError("上传失败，请确认后端已启动在 8003 端口");
          return;
        }

        if (!asrSucceeded) {
          setAsrStatus("error");
          setAsrError(
            getErrorMessage(err, "语音识别失败，请重新录音后再试")
          );
          return;
        }

        if (!extractSucceeded) {
          setExtractStatus("error");
          setExtractError(
            getErrorMessage(err, "信息提取失败，请重新说明两个地点")
          );
          return;
        }

        if (!searchSucceeded) {
          setSearchStatus("error");
          setSearchError(
            getErrorMessage(err, "地图搜索失败，请换个说法再试")
          );
          return;
        }

        setFinalizeStatus("error");
        setFinalizeError(
          getErrorMessage(err, "语音播报失败，请稍后再试")
        );
      }
    };

    runPipeline();

    return () => {
      cancelled = true;
    };
  }, [audioBlob]);

  useEffect(() => {
    if (!replyAudioUrl || !replyAudioRef.current) return;

    replyAudioRef.current.load();
    replyAudioRef.current.play().catch(() => {});
  }, [replyAudioUrl]);

  useEffect(() => {
    return () => {
      if (replyAudioUrl) URL.revokeObjectURL(replyAudioUrl);
    };
  }, [replyAudioUrl]);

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

  const handlePlayReply = () => {
    if (!replyAudioRef.current || !replyAudioUrl) return;
    replyAudioRef.current.currentTime = 0;
    replyAudioRef.current.play().catch(() => {});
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
            {asrStatus === "recognizing" && (
              <p className="result-text">正在识别语音…</p>
            )}
            {asrStatus === "success" && recognizedText && (
              <p className="result-text result-text--highlight">
                {recognizedText}
              </p>
            )}
            {asrStatus === "error" && asrError && (
              <p className="result-text result-text--error">{asrError}</p>
            )}
            {asrStatus === "idle" && (
              <p className="result-text result-text--muted">
                上传成功后将自动识别
              </p>
            )}
          </div>

          <div className="result-block">
            <p className="result-label">提取信息</p>
            {extractStatus === "extracting" && (
              <p className="result-text">正在提取地址信息…</p>
            )}
            {extractStatus === "success" && extractedInfo && (
              <div className="extract-grid">
                <p className="result-text">
                  <span className="extract-key">我的地址：</span>
                  {extractedInfo.address_a}
                </p>
                <p className="result-text">
                  <span className="extract-key">朋友地址：</span>
                  {extractedInfo.address_b}
                </p>
                <p className="result-text">
                  <span className="extract-key">碰面类型：</span>
                  {extractedInfo.category}
                </p>
              </div>
            )}
            {extractStatus === "error" && extractError && (
              <p className="result-text result-text--error">{extractError}</p>
            )}
            {extractStatus === "idle" && (
              <p className="result-text result-text--muted">
                识别成功后将自动提取
              </p>
            )}
          </div>

          <div className="result-block">
            <p className="result-label">附近地点</p>
            {searchStatus === "searching" && (
              <p className="result-text">正在搜索中点附近的地点…</p>
            )}
            {searchStatus === "success" && searchResult && (
              <ul className="place-list">
                {searchResult.places.map((place, index) => (
                  <li key={`${place.name}-${index}`} className="place-item">
                    <p className="place-name">{place.name}</p>
                    <p className="place-address">{place.address}</p>
                  </li>
                ))}
              </ul>
            )}
            {searchStatus === "error" && searchError && (
              <p className="result-text result-text--error">{searchError}</p>
            )}
            {searchStatus === "idle" && (
              <p className="result-text result-text--muted">
                提取成功后将自动搜索
              </p>
            )}
          </div>

          <div className="result-block">
            <p className="result-label">播报结果</p>
            {finalizeStatus === "finalizing" && (
              <p className="result-text">正在生成播报语音…</p>
            )}
            {finalizeStatus === "success" && replyText && (
              <p className="result-text result-text--highlight">{replyText}</p>
            )}
            {finalizeStatus === "error" && finalizeError && (
              <p className="result-text result-text--error">{finalizeError}</p>
            )}
            {finalizeStatus === "idle" && (
              <p className="result-text result-text--muted">
                搜索成功后将自动生成播报
              </p>
            )}
          </div>
        </section>

        <button
          type="button"
          className="play-button"
          aria-label="播放推荐语音"
          onClick={handlePlayReply}
          disabled={!replyAudioUrl}
        >
          <span className="play-icon" aria-hidden="true" />
          <span>{replyAudioUrl ? "播放语音" : "暂无播报"}</span>
        </button>

        <audio ref={replyAudioRef} src={replyAudioUrl || undefined} hidden>
          您的浏览器不支持音频播放
        </audio>
      </main>
    </div>
  );
}

export default App;
