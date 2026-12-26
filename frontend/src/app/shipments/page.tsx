
"use client";

import { useEffect, useState } from "react";
import { getNdrShipments } from "@/lib/api";
import type { NdrEvent } from "@/lib/types";
import Link from "next/link";
import { RefreshCw, Search, Package } from "lucide-react";

export default function ShipmentsPage() {
  const [data, setData] = useState<NdrEvent[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [nextPage, setNextPage] = useState<number | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadData(pageNumber: number) {
    setLoading(true);
    setError("");

    try {
      const result = await getNdrShipments(pageNumber, 50);

      setData(
        result.items ??
        result.events ??
        result.data ??
        []
      );

      setTotal(result.total ?? result.count ?? 0);
      setNextPage(result.next_page ?? null);
      setPage(pageNumber);
    } catch (error) {
      console.error(error);
      setError("Unable to connect to the shipment API.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData(1);
  }, []);

  const filtered = data.filter((item) =>
    `${item.awb} ${item.brand ?? ""} ${item.reason_code ?? ""}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">
            NDR Shipments
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Manage non-delivery reports and shipment exceptions.
          </p>
        </div>

        <button
          onClick={() => loadData(page)}
          disabled={loading}
          className="flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-3 text-white hover:bg-blue-700"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <Package className="text-blue-600" />
          <p className="mt-3 text-sm text-slate-500">Total NDR Shipments</p>
          <p className="mt-2 text-3xl font-bold">{total}</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <Package className="text-violet-600" />
          <p className="mt-3 text-sm text-slate-500">Current Page Records</p>
          <p className="mt-2 text-3xl font-bold">{data.length}</p>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="flex items-center gap-3 border-b p-5">
          <Search size={18} className="text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search AWB, brand or reason..."
            className="w-full text-sm outline-none"
          />
        </div>

        {error && (
          <p className="m-5 rounded-lg bg-red-50 p-4 text-sm text-red-600">
            {error}
          </p>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="p-4">AWB</th>
                <th className="p-4">Brand</th>
                <th className="p-4">Reason</th>
                <th className="p-4">Attempt</th>
                <th className="p-4">Payment</th>
                <th className="p-4">COD Amount</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center">
                    Loading shipments...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-slate-500">
                    No shipments found.
                  </td>
                </tr>
              ) : (
                filtered.map((item, index) => (
                  <tr key={item.ndr_id ?? `${item.awb}-${index}`}>
                    <td className="p-4 font-semibold text-blue-600">
                      <Link
                        href={`/shipments/${encodeURIComponent(item.awb)}`}
                      >
                        {item.awb}
                      </Link>
                    </td>
                    <td className="p-4">{item.brand || "—"}</td>
                    <td className="p-4">{item.reason_code || "—"}</td>
                    <td className="p-4">{item.attempt_no ?? "—"}</td>
                    <td className="p-4">{item.payment_mode || "—"}</td>
                    <td className="p-4">
                      {item.cod_amount != null
                        ? `₹${item.cod_amount}`
                        : "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between border-t p-4">
          <span className="text-sm text-slate-500">
            Page {page} · Total {total}
          </span>

          <div className="flex gap-2">
            <button
              disabled={page <= 1 || loading}
              onClick={() => loadData(page - 1)}
              className="rounded-lg border px-3 py-2 text-sm disabled:opacity-40"
            >
              Previous
            </button>

            <button
              disabled={!nextPage || loading}
              onClick={() => nextPage && loadData(nextPage)}
              className="rounded-lg border px-3 py-2 text-sm disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
