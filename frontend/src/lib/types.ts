
export interface NdrEvent {
  ndr_id?: string;
  awb: string;
  brand?: string;
  reason_code?: string;
  courier_remark?: string;
  attempt_no?: number;
  attempted_at?: string;
  payment_mode?: string;
  cod_amount?: number;
  status?: string;
}

export interface NdrResponse {
  items?: NdrEvent[];
  events?: NdrEvent[];
  data?: NdrEvent[];
  count: number;
  total: number;
  page: number;
  per_page?: number;
  next_page: number | null;
}

export interface ApiHealth {
  status: string;
}
