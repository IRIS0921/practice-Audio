import axios from "axios";

const ASR_URL = "http://localhost:8003/asr";

export async function recognizeAudio(blob) {
  const formData = new FormData();
  formData.append("file", blob, "recording.webm");

  const { data } = await axios.post(ASR_URL, formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return data;
}
