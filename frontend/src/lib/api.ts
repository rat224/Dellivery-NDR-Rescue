
import axios from "axios";
import type { ApiHealth, NdrResponse } from "./types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export const api = axios.create({
  baseURL: API_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

export async function getHealth(): Promise<ApiHealth> {
  const response = await api.get<ApiHealth>("/health");
  return response.data;
}

export async function getNdrShipments(
  page = 1,
  perPage = 50
): Promise<NdrResponse> {
  const response = await api.get<NdrResponse>("/api/shipments/ndr", {
    params: {
      page,
      per_page: perPage,
    },
  });

  return response.data;
}

export async function getShipment(awb: string) {
  const response = await api.get(`/api/shipments/${encodeURIComponent(awb)}`);
  return response.data;
}

export { API_URL };
