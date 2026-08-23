import axios from "axios";

const SEARCH_URL = "http://localhost:8003/search";

export async function searchPlaces({ address_a, address_b, category }) {
  const { data } = await axios.post(SEARCH_URL, {
    address_a,
    address_b,
    category,
  });
  return data;
}
