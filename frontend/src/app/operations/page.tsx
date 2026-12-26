
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  CheckCircle2,
  XCircle,
  Clock3,
  AlertTriangle,
  RefreshCw,
  Search,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  Package,
  Loader2,
} from "lucide-react";
import { api } from "@/lib/api";

type OperationStatus = "pending" | "succeeded" | "failed" | "unknown";

type Operation = {
  id: number;
  awb: string;
  action: string;
  endpoint_action?: string | null;
  conversation_id?: string | null;
  status: OperationStatus;
  tms_http_status?: number | null;
  error_code?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  completed_at?: string | null;
};

type OperationsResponse = {
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
  summary: {
    pending: number;
    succeeded: number;
    failed: number;
    unknown: number;
  };
  operations: Operation[];
};

const PAGE_SIZE = 20;

const statusOptions = [
  { label: "All operations", value: "" },
  { label: "Pending", value: "pending" },
  { label: "Succeeded", value: "succeeded" },
  { label: "Failed", value: "failed" },
  { label: "Unknown", value: "unknown" },
];

function formatDate(value?: string | null) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatAction(value?: string | null) {
  if (!value) return "Unknown action";

  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function StatusBadge({ status }: { status: OperationStatus }) {
  const styles: Record<OperationStatus, string> = {
    pending: "bg-amber-50 text-amber-700 border-amber-200",
    succeeded: "bg-emerald-50 text-emerald-700 border-emerald-200",
    failed: "bg-red-50 text-red-700 border-red-200",
    unknown: "bg-slate-100 text-slate-700 border-slate-300",
  };

  const icons = {
    pending: Clock3,
    succeeded: CheckCircle2,
    failed: XCircle,
    unknown: AlertTriangle,
  };

  const Icon = icons[status] || AlertTriangle;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold capitalize ${styles[status]}`}
    >
      <Icon size={13} />
      {status}
    </span>
  );
}

function SummaryCard({
  title,
  value,
  description,
  icon: Icon,
  iconColor,
}: {
  title: string;
  value: number;
  description: string;
  icon: React.ElementType;
  iconColor: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
            {value.toLocaleString("en-IN")}
          </h2>
          <p className="mt-2 text-xs text-slate-500">{description}</p>
        </div>

        <div className={`rounded-xl bg-slate-50 p-3 ${iconColor}`}>
          <Icon size={23} />
        </div>
      </div>
    </div>
  );
}

export default function OperationsPage() {
  const [data, setData] = useState<OperationsResponse | null>(null);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadOperations = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get<OperationsResponse>(
        "/api/operations",
        {
          params: {
            page,
            per_page: PAGE_SIZE,
            ...(statusFilter ? { status: statusFilter } : {}),
          },
        }
      );

      setData(response.data);
    } catch (err: unknown) {
      const error = err as {
        response?: {
          data?: {
            detail?: string;
          };
        };
        message?: string;
      };

      setError(
        error.response?.data?.detail ||
          error.message ||
          "Unable to load TMS operations."
      );

      setData(null);
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter]);

  useEffect(() => {
    loadOperations();
  }, [loadOperations]);

  const filteredOperations = useMemo(() => {
    const operations = data?.operations || [];
    const query = search.trim().toLowerCase();

    if (!query) return operations;

    return operations.filter((operation) => {
      return (
        operation.awb?.toLowerCase().includes(query) ||
        operation.action?.toLowerCase().includes(query) ||
        operation.endpoint_action?.toLowerCase().includes(query) ||
        operation.conversation_id?.toLowerCase().includes(query) ||
        operation.status?.toLowerCase().includes(query)
      );
    });
  }, [data, search]);

  const summary = data?.summary || {
    pending: 0,
    succeeded: 0,
    failed: 0,
    unknown: 0,
  };

  const totalOperations =
    summary.pending +
    summary.succeeded +
    summary.failed +
    summary.unknown;

  function changeFilter(value: string) {
    setStatusFilter(value);
    setPage(1);
    setSearch("");
  }

  function previousPage() {
    setPage((current) => Math.max(1, current - 1));
  }

  function nextPage() {
    setPage((current) =>
      Math.min(data?.total_pages || current, current + 1)
    );
  }

  return (
    <div className="min-h-full space-y-6 bg-slate-50/60 p-1">
      {/* PAGE HEADER */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 text-sm font-semibold text-blue-600">
            <Activity size={16} />
            SYSTEM MONITORING
          </div>

          <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
            TMS Operations
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Monitor delivery actions, execution history and operation safety.
          </p>
        </div>

        <button
          onClick={loadOperations}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            size={16}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </div>

      {/* SUMMARY CARDS */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Total Operations"
          value={totalOperations}
          description="All recorded operation statuses"
          icon={Package}
          iconColor="text-blue-600"
        />

        <SummaryCard
          title="Succeeded"
          value={summary.succeeded}
          description="Successfully completed operations"
          icon={CheckCircle2}
          iconColor="text-emerald-600"
        />

        <SummaryCard
          title="Pending"
          value={summary.pending}
          description="Awaiting execution resolution"
          icon={Clock3}
          iconColor="text-amber-600"
        />

        <SummaryCard
          title="Failed / Unknown"
          value={summary.failed + summary.unknown}
          description={`${summary.failed} failed · ${summary.unknown} unknown`}
          icon={AlertTriangle}
          iconColor="text-red-600"
        />
      </div>

      {/* EXECUTION SAFETY */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-emerald-50 p-2.5 text-emerald-600">
            <ShieldCheck size={22} />
          </div>

          <div className="flex-1">
            <h2 className="font-bold text-slate-900">
              Execution Safety
            </h2>

            <p className="mt-1 text-sm leading-6 text-slate-500">
              Operations are tracked through the backend journal. Pending
              and unknown outcomes require review before another attempt.
              This dashboard is read-only and does not execute TMS actions.
            </p>
          </div>

          <span className="hidden rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 sm:inline-flex">
            Journal connected
          </span>
        </div>
      </div>

      {/* OPERATION JOURNAL */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 p-5">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                Operation Journal
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Recorded reattempt, prepaid, RTO and opt-out operations.
              </p>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row">
              <div className="relative">
                <Search
                  size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />

                <input
                  type="text"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search AWB or action..."
                  className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 sm:w-56"
                />
              </div>

              <select
                value={statusFilter}
                onChange={(event) => changeFilter(event.target.value)}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 outline-none focus:border-blue-500"
              >
                {statusOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* ERROR */}
        {error && (
          <div className="m-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <AlertTriangle size={18} className="mt-0.5 shrink-0" />
            <div>
              <p className="font-semibold">Could not load operations</p>
              <p className="mt-1">{error}</p>
              <button
                onClick={loadOperations}
                className="mt-2 font-semibold underline"
              >
                Try again
              </button>
            </div>
          </div>
        )}

        {/* LOADING */}
        {loading && (
          <div className="flex min-h-64 flex-col items-center justify-center gap-3 text-slate-500">
            <Loader2 size={28} className="animate-spin text-blue-600" />
            <p className="text-sm">Loading operation journal...</p>
          </div>
        )}

        {/* TABLE */}
        {!loading && !error && (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[900px] text-left">
                <thead className="bg-slate-50">
                  <tr className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    <th className="px-5 py-4">Operation</th>
                    <th className="px-5 py-4">AWB</th>
                    <th className="px-5 py-4">Action</th>
                    <th className="px-5 py-4">Status</th>
                    <th className="px-5 py-4">TMS HTTP</th>
                    <th className="px-5 py-4">Created</th>
                    <th className="px-5 py-4">Completed</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {filteredOperations.map((operation) => (
                    <tr
                      key={operation.id}
                      className="transition hover:bg-slate-50"
                    >
                      <td className="px-5 py-4">
                        <span className="font-semibold text-slate-800">
                          #{operation.id}
                        </span>

                        {operation.conversation_id && (
                          <p className="mt-1 max-w-32 truncate text-xs text-slate-400">
                            {operation.conversation_id}
                          </p>
                        )}
                      </td>

                      <td className="px-5 py-4">
                        <span className="font-mono text-sm font-semibold text-slate-700">
                          {operation.awb}
                        </span>
                      </td>

                      <td className="px-5 py-4">
                        <span className="text-sm font-medium text-slate-700">
                          {formatAction(operation.action)}
                        </span>

                        {operation.endpoint_action && (
                          <p className="mt-1 text-xs text-slate-400">
                            {formatAction(operation.endpoint_action)}
                          </p>
                        )}

                        {operation.error_code && (
                          <p className="mt-1 text-xs text-red-600">
                            Error: {operation.error_code}
                          </p>
                        )}
                      </td>

                      <td className="px-5 py-4">
                        <StatusBadge status={operation.status} />
                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {operation.tms_http_status ?? "—"}
                      </td>

                      <td className="px-5 py-4 text-xs text-slate-500">
                        {formatDate(operation.created_at)}
                      </td>

                      <td className="px-5 py-4 text-xs text-slate-500">
                        {formatDate(operation.completed_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {filteredOperations.length === 0 && (
                <div className="flex flex-col items-center justify-center px-5 py-16 text-center">
                  <Package size={32} className="text-slate-300" />

                  <h3 className="mt-3 font-semibold text-slate-700">
                    No operations found
                  </h3>

                  <p className="mt-1 text-sm text-slate-500">
                    No records match your current search or filter.
                  </p>
                </div>
              )}
            </div>

            {/* PAGINATION */}
            <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-200 px-5 py-4 sm:flex-row">
              <p className="text-sm text-slate-500">
                Showing {filteredOperations.length} of {data?.total ?? 0} records
              </p>

              <div className="flex items-center gap-3">
                <span className="text-sm text-slate-500">
                  Page {data?.page ?? page} of {Math.max(data?.total_pages ?? 0, 1)}
                </span>

                <button
                  onClick={previousPage}
                  disabled={page <= 1 || loading}
                  className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                  aria-label="Previous page"
                >
                  <ChevronLeft size={18} />
                </button>

                <button
                  onClick={nextPage}
                  disabled={
                    page >= (data?.total_pages ?? 1) || loading
                  }
                  className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                  aria-label="Next page"
                >
                  <ChevronRight size={18} />
                </button>
              </div>
            </div>
          </>
        )}
      </div>

      {/* FOOTER */}
      <div className="flex items-center gap-2 px-1 pb-3 text-xs text-slate-400">
        <Activity size={14} />
        Dellivery NDR Rescue · TMS Operations Monitoring
      </div>
    </div>
  );
}
