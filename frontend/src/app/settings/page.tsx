"use client";

import { Settings, Server, ShieldCheck } from "lucide-react";

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-medium text-blue-600">CONFIGURATION</p>
        <h1 className="mt-1 text-3xl font-bold">Settings</h1>
        <p className="mt-2 text-sm text-slate-500">
          Platform configuration and connection information.
        </p>
      </div>

      <div className="space-y-4">
        <div className="rounded-2xl border bg-white p-6">
          <div className="flex items-center gap-3">
            <Server className="text-blue-600" />
            <h2 className="font-bold">Backend Configuration</h2>
          </div>
          <p className="mt-3 text-sm text-slate-500">
            API URL configured through NEXT_PUBLIC_API_URL.
          </p>
        </div>

        <div className="rounded-2xl border bg-white p-6">
          <div className="flex items-center gap-3">
            <ShieldCheck className="text-emerald-600" />
            <h2 className="font-bold">Security</h2>
          </div>
          <p className="mt-3 text-sm text-slate-500">
            TMS credentials are managed by the backend environment.
            Sensitive API keys are not displayed in the frontend.
          </p>
        </div>
      </div>
    </div>
  );
}
