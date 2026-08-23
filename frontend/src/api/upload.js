import axios from "axios";

const UPLOAD_URL = "http://localhost:8003/upload";

export async function uploadAudio(blob) {
  const formData = new FormData();
  formData.append("file", blob, "recording.webm");

  const { data } = await axios.post(UPLOAD_URL, formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return data;
}
