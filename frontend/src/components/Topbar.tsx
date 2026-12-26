
"use client";

import { Bell, Search } from "lucide-react";

export default function Topbar() {
  return (
    <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-8 backdrop-blur">
      <div>
        <p className="text-sm text-slate-500">Operations Workspace</p>
        <h2 className="text-lg font-semibold text-slate-900">
          NDR Management
        </h2>
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 md:flex">
          <Search size={16} className="text-slate-400" />
          <span className="text-sm text-slate-400">
            Delivery operations
          </span>
        </div>

        <button
          type="button"
          aria-label="Notifications"
          className="rounded-lg border border-slate-200 p-2.5 text-slate-600 hover:bg-slate-50"
        >
          <Bell size={18} />
        </button>

        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700">
          SR
        </div>
      </div>
    </header>
  );
}
