import { useCallback, useEffect, useRef, useState } from "react";

function pickMimeType() {
  const candidates = ["audio/webm;codecs=opus", "audio/webm"];
  return candidates.find((type) => MediaRecorder.isTypeSupported(type)) ?? "";
}

function formatDuration(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "--:--";
  const total = Math.round(seconds);
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function getBlobDuration(blob) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(blob);
    const audio = new Audio();
    audio.preload = "metadata";

    const cleanup = () => {
      audio.removeEventListener("loadedmetadata", onLoaded);
      audio.removeEventListener("error", onError);
      URL.revokeObjectURL(url);
    };

    const onLoaded = () => {
      cleanup();
      resolve(audio.duration);
    };

    const onError = () => {
      cleanup();
      resolve(NaN);
    };

    audio.addEventListener("loadedmetadata", onLoaded);
    audio.addEventListener("error", onError);
    audio.src = url;
  });
}

export function useRecorder() {
  const [isRecording, setIsRecording] = useState(false);
  const [audioBlob, setAudioBlob] = useState(null);
  const [audioUrl, setAudioUrl] = useState(null);
  const [duration, setDuration] = useState(null);
  const [fileSize, setFileSize] = useState(null);
  const [error, setError] = useState(null);

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const mimeTypeRef = useRef("");
  const wantsRecordingRef = useRef(false);
  const isStartingRef = useRef(false);

  const stopStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }, []);

  const revokeAudioUrl = useCallback((url) => {
    if (url) URL.revokeObjectURL(url);
  }, []);

  const finalizeRecording = useCallback(
    async (blob) => {
      const audioDuration = await getBlobDuration(blob);
      const nextUrl = URL.createObjectURL(blob);

      setAudioBlob(blob);
      setAudioUrl((prev) => {
        revokeAudioUrl(prev);
        return nextUrl;
      });
      setDuration(audioDuration);
      setFileSize(blob.size);
    },
    [revokeAudioUrl]
  );

  const stopRecording = useCallback(() => {
    wantsRecordingRef.current = false;

    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== "inactive") {
      recorder.stop();
      return;
    }

    stopStream();
    setIsRecording(false);
  }, [stopStream]);

  const startRecording = useCallback(async () => {
    if (isStartingRef.current || mediaRecorderRef.current?.state === "recording") {
      return;
    }

    isStartingRef.current = true;
    setError(null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      if (!wantsRecordingRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }

      const mimeType = pickMimeType();
      if (!mimeType) {
        stream.getTracks().forEach((track) => track.stop());
        throw new Error("当前浏览器不支持 webm 录音格式");
      }

      mimeTypeRef.current = mimeType;
      streamRef.current = stream;
      chunksRef.current = [];

      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: mimeTypeRef.current });
        mediaRecorderRef.current = null;
        chunksRef.current = [];
        stopStream();
        setIsRecording(false);

        if (blob.size > 0) {
          await finalizeRecording(blob);
        }
      };

      recorder.onerror = () => {
        setError("录音过程中发生错误，请重试");
        stopRecording();
      };

      recorder.start();
      setIsRecording(true);
    } catch (err) {
      stopStream();
      mediaRecorderRef.current = null;
      setIsRecording(false);

      if (err instanceof DOMException && err.name === "NotAllowedError") {
        setError("麦克风权限被拒绝，请在浏览器设置中允许访问麦克风");
      } else {
        setError(err instanceof Error ? err.message : "无法启动录音，请检查麦克风");
      }
    } finally {
      isStartingRef.current = false;
    }
  }, [finalizeRecording, stopRecording, stopStream]);

  const handlePressStart = useCallback(() => {
    wantsRecordingRef.current = true;
    startRecording();
  }, [startRecording]);

  const handlePressEnd = useCallback(() => {
    wantsRecordingRef.current = false;
    stopRecording();
  }, [stopRecording]);

  useEffect(() => {
    return () => {
      wantsRecordingRef.current = false;
      if (mediaRecorderRef.current?.state === "recording") {
        mediaRecorderRef.current.stop();
      }
      stopStream();
      revokeAudioUrl(audioUrl);
    };
  }, [audioUrl, revokeAudioUrl, stopStream]);

  return {
    isRecording,
    audioBlob,
    audioUrl,
    duration,
    fileSize,
    error,
    formattedDuration: formatDuration(duration),
    formattedSize: fileSize === null ? null : formatSize(fileSize),
    handlePressStart,
    handlePressEnd,
  };
}
