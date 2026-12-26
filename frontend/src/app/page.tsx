
"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  BarChart3,
  CreditCard,
  Package,
  RefreshCw,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";

type NdrEvent = {
  ndr_id: string;
  awb: string;
  brand: string;
  reason_code: string;
  attempt_no: number;
  payment_mode: string;
  cod_amount: number;
};

type NdrResponse = {
  count: number;
  total: number;
  page: number;
  per_page: number;
  next_page: number | null;
  events: NdrEvent[];
};

const formatLabel = (value: string) =>
  value.replaceAll("_", " ");

function AnalyticsPage() {
  const [data, setData] = useState<NdrResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadAnalytics() {
    try {
      setLoading(true);
      setError("");

      const response = await api.get<NdrResponse>(
        "/api/shipments/ndr",
        {
          params: {
            status: "open",
            page: 1,
            per_page: 100,
          },
        }
      );

      setData(response.data);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to load analytics data."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAnalytics();
  }, []);

  const events = data?.events || [];
  const count = events.length;

  const reasons = Object.entries(
    events.reduce<Record<string, number>>((acc, event) => {
      acc[event.reason_code] =
        (acc[event.reason_code] || 0) + 1;
      return acc;
    }, {})
  ).sort((a, b) => b[1] - a[1]);

  const brands = Object.entries(
    events.reduce<Record<string, number>>((acc, event) => {
      acc[event.brand] = (acc[event.brand] || 0) + 1;
      return acc;
    }, {})
  ).sort((a, b) => b[1] - a[1]);

  const payments = Object.entries(
    events.reduce<Record<string, number>>((acc, event) => {
      acc[event.payment_mode] =
        (acc[event.payment_mode] || 0) + 1;
      return acc;
    }, {})
  ).sort((a, b) => b[1] - a[1]);

  const attempts = Object.entries(
    events.reduce<Record<string, number>>((acc, event) => {
      const key = `Attempt ${event.attempt_no}`;
      acc[key] = (acc[key] || 0) + 1;
      return acc;
    }, {})
  ).sort(
    (a, b) =>
      Number(a[0].replace("Attempt ", "")) -
      Number(b[0].replace("Attempt ", ""))
  );

  const codTotal = events
    .filter((event) => event.payment_mode === "COD")
    .reduce((sum, event) => sum + (event.cod_amount || 0), 0);

  return (
    <div className="space-y-7">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-blue-600">
            BUSINESS INSIGHTS
          </p>
          <h1 className="mt-1 text-3xl font-bold text-slate-900">
            Analytics
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Understand NDR trends and shipment characteristics.
          </p>
        </div>

        <button
          onClick={loadAnalytics}
          disabled={loading}
          className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      {loading && !data ? (
        <div className="rounded-2xl border bg-white p-10 text-center text-sm text-slate-500">
          Loading analytics...
        </div>
      ) : data ? (
        <>
          <div className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-800">
            Analytics are calculated from {count} records loaded
            from page {data.page}. The API reports {data.total.toLocaleString("en-IN")} total NDR records.
            These figures are not full-dataset aggregates.
          </div>

          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              title="Total NDR Records"
              value={data.total.toLocaleString("en-IN")}
              subtitle="Total reported by API"
              icon={<Package size={21} />}
              color="blue"
            />

            <MetricCard
              title="Records Analyzed"
              value={count.toString()}
              subtitle="Currently loaded records"
              icon={<BarChart3 size={21} />}
              color="violet"
            />

            <MetricCard
              title="Unique Brands"
              value={brands.length.toString()}
              subtitle="In analyzed records"
              icon={<TrendingUp size={21} />}
              color="emerald"
            />

            <MetricCard
              title="COD Amount"
              value={`₹${codTotal.toLocaleString("en-IN")}`}
              subtitle="Sum of loaded COD records"
              icon={<CreditCard size={21} />}
              color="amber"
            />
          </section>

          <section className="grid gap-6 xl:grid-cols-2">
            <AnalyticsPanel
              title="NDR Reason Distribution"
              subtitle="Most common delivery exception reasons"
            >
              {reasons.map(([label, value]) => (
                <BarRow
                  key={label}
                  label={formatLabel(label)}
                  value={value}
                  max={Math.max(...reasons.map((item) => item[1]), 1)}
                  color="blue"
                  total={count}
                />
              ))}
            </AnalyticsPanel>

            <AnalyticsPanel
              title="Brand-wise NDR Analysis"
              subtitle="NDR records grouped by brand"
            >
              {brands.slice(0, 10).map(([label, value]) => (
                <BarRow
                  key={label}
                  label={label}
                  value={value}
                  max={Math.max(...brands.map((item) => item[1]), 1)}
                  color="violet"
                  total={count}
                />
              ))}
            </AnalyticsPanel>

            <AnalyticsPanel
              title="Payment Mode Distribution"
              subtitle="Payment types among loaded NDR records"
            >
              {payments.map(([label, value]) => (
                <BarRow
                  key={label}
                  label={label}
                  value={value}
                  max={count || 1}
                  color="emerald"
                  total={count}
                />
              ))}
            </AnalyticsPanel>

            <AnalyticsPanel
              title="Delivery Attempt Analysis"
              subtitle="Number of delivery attempts per NDR record"
            >
              {attempts.map(([label, value]) => (
                <BarRow
                  key={label}
                  label={label}
                  value={value}
                  max={count || 1}
                  color="amber"
                  total={count}
                />
              ))}
            </AnalyticsPanel>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="font-bold text-slate-900">
              Recovery Performance
            </h2>
            <p className="mt-2 text-sm text-slate-500">
              Recovery success rate, successful reattempts and
              recovered shipment counts require verified operation
              outcomes or delivery status data.
            </p>
            <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
              Recovery KPIs are not available from the current NDR
              listing endpoint. They will be added after integrating
              verified TMS operation results.
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}

function MetricCard({
  title,
  value,
  subtitle,
  icon,
  color,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: React.ReactNode;
  color: "blue" | "violet" | "emerald" | "amber";
}) {
  const styles = {
    blue: "bg-blue-50 text-blue-600",
    violet: "bg-violet-50 text-violet-600",
    emerald: "bg-emerald-50 text-emerald-600",
    amber: "bg-amber-50 text-amber-600",
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-slate-500">
          {title}
        </p>
        <div className={`rounded-xl p-2.5 ${styles[color]}`}>
          {icon}
        </div>
      </div>
      <p className="mt-4 text-3xl font-bold text-slate-900">
        {value}
      </p>
      <p className="mt-2 text-xs text-slate-500">{subtitle}</p>
    </div>
  );
}

function AnalyticsPanel({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="font-bold text-slate-900">{title}</h2>
      <p className="mb-6 mt-1 text-xs text-slate-500">{subtitle}</p>
      <div className="space-y-5">
        {children}
        {ReactEmptyState(children)}
      </div>
    </div>
  );
}

function ReactEmptyState(children: React.ReactNode) {
  if (Array.isArray(children) && children.length === 0) {
    return (
      <p className="text-sm text-slate-500">
        No data available.
      </p>
    );
  }

  return null;
}

function BarRow({
  label,
  value,
  max,
  color,
  total,
}: {
  label: string;
  value: number;
  max: number;
  color: "blue" | "violet" | "emerald" | "amber";
  total: number;
}) {
  const colors = {
    blue: "bg-blue-600",
    violet: "bg-violet-500",
    emerald: "bg-emerald-500",
    amber: "bg-amber-500",
  };

  const width = (value / Math.max(max, 1)) * 100;
  const percentage = total
    ? ((value / total) * 100).toFixed(1)
    : "0.0";

  return (
    <div>
      <div className="mb-2 flex items-center justify-between gap-3 text-sm">
        <span className="font-medium text-slate-700">{label}</span>
        <span className="whitespace-nowrap text-slate-600">
          {value} ({percentage}%)
        </span>
      </div>
      <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full ${colors[color]}`}
          style={{ width: `${width}%` }}
        />
      </div>
    </div>
  );
}

export default AnalyticsPage;
