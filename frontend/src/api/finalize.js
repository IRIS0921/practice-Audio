import axios from "axios";

const FINALIZE_URL = "http://localhost:8003/finalize";

export async function finalizeResult(payload) {
  const { data } = await axios.post(FINALIZE_URL, payload);
  return data;
}
