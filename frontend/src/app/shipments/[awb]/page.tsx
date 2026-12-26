
"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  Package,
  RefreshCw,
  Loader2,
  AlertCircle,
  MapPin,
  CreditCard,
  Clock,
  ShieldCheck,
  Truck,
} from "lucide-react";

type TimelineEvent = {
  at: string;
  event: string;
  detail?: string;
};

type Shipment = {
  awb: string;
  brand?: string;
  status?: string;
  payment_mode?: string;
  cod_amount?: number;
  address?: {
    line1?: string;
    city?: string;
    pincode?: string;
  };
  next_attempt?: string | null;
  opted_out?: boolean;
  timeline?: TimelineEvent[];
};

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

function ShipmentDetailsContent() {
  const params = useParams<{ awb: string }>();
  const awb = decodeURIComponent(params.awb);

  const [shipment, setShipment] = useState<Shipment | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadShipment = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(
        `${API_URL}/api/shipments/${encodeURIComponent(awb)}`,
        { cache: "no-store" }
      );

      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(
          body?.detail || `Unable to load shipment (${response.status})`
        );
      }

      const data: Shipment = await response.json();
      setShipment(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load shipment."
      );
      setShipment(null);
    } finally {
      setLoading(false);
    }
  }, [awb]);

  useEffect(() => {
    loadShipment();
  }, [loadShipment]);

  const formatDate = (value?: string | null) => {
    if (!value) return "Not scheduled";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString("en-IN", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  };

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="flex items-center gap-3 text-slate-600">
          <Loader2 className="animate-spin" size={22} />
          Loading shipment details...
        </div>
      </main>
    );
  }

  if (error || !shipment) {
    return (
      <main className="min-h-screen bg-slate-50 p-6">
        <div className="mx-auto max-w-5xl">
          <Link
            href="/"
            className="mb-6 inline-flex items-center gap-2 text-sm text-blue-600 hover:underline"
          >
            <ArrowLeft size={16} />
            Back to NDR dashboard
          </Link>

          <div className="flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 p-5 text-red-700">
            <AlertCircle size={22} />
            {error || "Shipment not found."}
          </div>

          <button
            onClick={loadShipment}
            className="mt-4 rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700"
          >
            Try again
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-50 p-5 md:p-8">
      <div className="mx-auto max-w-6xl">
        {/* HEADER */}
        <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/"
              className="mb-3 inline-flex items-center gap-2 text-sm text-blue-600 hover:underline"
            >
              <ArrowLeft size={16} />
              Back to NDR Shipments
            </Link>

            <h1 className="text-2xl font-bold text-slate-900">
              Shipment Details
            </h1>

            <p className="mt-1 text-sm text-slate-500">
              AWB: {shipment.awb}
            </p>
          </div>

          <button
            onClick={loadShipment}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {/* SHIPMENT SUMMARY */}
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border bg-white p-5 shadow-sm">
            <Package className="mb-3 text-blue-600" size={22} />
            <p className="text-sm text-slate-500">Shipment Status</p>
            <h2 className="mt-2 text-xl font-bold text-red-600">
              {shipment.status || "Unknown"}
            </h2>
          </div>

          <div className="rounded-xl border bg-white p-5 shadow-sm">
            <Truck className="mb-3 text-blue-600" size={22} />
            <p className="text-sm text-slate-500">Brand</p>
            <h2 className="mt-2 text-xl font-bold text-slate-900">
              {shipment.brand || "Unknown"}
            </h2>
          </div>

          <div className="rounded-xl border bg-white p-5 shadow-sm">
            <CreditCard className="mb-3 text-blue-600" size={22} />
            <p className="text-sm text-slate-500">Payment Mode</p>
            <h2 className="mt-2 text-xl font-bold text-slate-900">
              {shipment.payment_mode || "Unknown"}
            </h2>
          </div>

          <div className="rounded-xl border bg-white p-5 shadow-sm">
            <Package className="mb-3 text-blue-600" size={22} />
            <p className="text-sm text-slate-500">COD Amount</p>
            <h2 className="mt-2 text-xl font-bold text-slate-900">
              {shipment.cod_amount != null
                ? `₹${shipment.cod_amount.toLocaleString("en-IN")}`
                : "N/A"}
            </h2>
          </div>
        </div>

        {/* DETAILS */}
        <div className="mb-6 grid gap-6 lg:grid-cols-2">
          {/* DELIVERY ADDRESS */}
          <section className="rounded-xl border bg-white p-6 shadow-sm">
            <div className="mb-5 flex items-center gap-3">
              <MapPin className="text-blue-600" size={22} />
              <h2 className="text-lg font-semibold text-slate-900">
                Delivery Information
              </h2>
            </div>

            <div className="space-y-4 text-sm">
              <div>
                <p className="text-slate-500">City</p>
                <p className="mt-1 font-medium text-slate-900">
                  {shipment.address?.city || "Not available"}
                </p>
              </div>

              <div>
                <p className="text-slate-500">Pincode</p>
                <p className="mt-1 font-medium text-slate-900">
                  {shipment.address?.pincode || "Not available"}
                </p>
              </div>

              <div>
                <p className="text-slate-500">Address</p>
                <p className="mt-1 font-medium text-slate-900">
                  Address details are hidden in this dashboard.
                </p>
              </div>
            </div>
          </section>

          {/* RESCUE STATUS */}
          <section className="rounded-xl border bg-white p-6 shadow-sm">
            <div className="mb-5 flex items-center gap-3">
              <ShieldCheck className="text-blue-600" size={22} />
              <h2 className="text-lg font-semibold text-slate-900">
                Rescue Status
              </h2>
            </div>

            <div className="space-y-5 text-sm">
              <div>
                <p className="text-slate-500">Next Delivery Attempt</p>
                <p className="mt-1 font-medium text-slate-900">
                  {formatDate(shipment.next_attempt)}
                </p>
              </div>

              <div>
                <p className="text-slate-500">Customer Opt-out</p>
                <span
                  className={`mt-2 inline-flex rounded-full px-3 py-1 text-xs font-semibold ${
                    shipment.opted_out
                      ? "bg-red-100 text-red-700"
                      : "bg-green-100 text-green-700"
                  }`}
                >
                  {shipment.opted_out ? "Opted out" : "Not opted out"}
                </span>
              </div>

              <div>
                <p className="text-slate-500">Shipment Reference</p>
                <p className="mt-1 break-all font-medium text-slate-900">
                  {shipment.awb}
                </p>
              </div>
            </div>
          </section>
        </div>

        {/* TIMELINE */}
        <section className="rounded-xl border bg-white p-6 shadow-sm">
          <div className="mb-6 flex items-center gap-3">
            <Clock className="text-blue-600" size={22} />
            <h2 className="text-lg font-semibold text-slate-900">
              Shipment Timeline
            </h2>
          </div>

          {!shipment.timeline?.length ? (
            <p className="text-sm text-slate-500">
              No timeline events available.
            </p>
          ) : (
            <div className="space-y-5">
              {shipment.timeline.map((event, index) => (
                <div key={`${event.at}-${index}`} className="flex gap-4">
                  <div className="mt-1 h-3 w-3 shrink-0 rounded-full bg-blue-600" />

                  <div className="min-w-0 flex-1 border-b border-slate-100 pb-5">
                    <p className="font-semibold text-slate-900">
                      {event.event.replaceAll("_", " ")}
                    </p>

                    <p className="mt-1 text-sm text-slate-600">
                      {event.detail || "No additional details"}
                    </p>

                    <p className="mt-2 text-xs text-slate-400">
                      {formatDate(event.at)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <p className="mt-5 text-xs text-slate-400">
          Shipment information is retrieved from the connected TMS API.
          Rescue actions are not enabled on this page yet.
        </p>
      </div>
    </main>
  );
}

export default function ShipmentDetailsPage() {
  return (
    <Suspense
      fallback={
        <main className="flex min-h-screen items-center justify-center bg-slate-50">
          <div className="flex items-center gap-3 text-slate-600">
            <Loader2 className="animate-spin" size={22} />
            Loading shipment page...
          </div>
        </main>
      }
    >
      <ShipmentDetailsContent />
    </Suspense>
  );
}
