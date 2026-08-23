import axios from "axios";

const EXTRACT_URL = "http://localhost:8003/extract";

export async function extractInfo(text) {
  const { data } = await axios.post(EXTRACT_URL, { text });
  return data;
}
