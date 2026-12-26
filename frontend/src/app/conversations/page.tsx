"use client";

import { useState } from "react";
import { MessageSquare, Plus, Search } from "lucide-react";

export default function ConversationsPage() {
  const [search, setSearch] = useState("");

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-medium text-blue-600">CUSTOMER SUPPORT</p>
        <h1 className="mt-1 text-3xl font-bold">Conversations</h1>
        <p className="mt-2 text-sm text-slate-500">
          Manage customer conversations and shipment recovery.
        </p>
      </div>

      <div className="rounded-2xl border bg-white p-6">
        <div className="flex items-center justify-between">
          <h2 className="font-bold">Conversation Management</h2>
          <MessageSquare className="text-blue-600" />
        </div>

        <div className="mt-5 flex gap-3">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search conversation ID or AWB"
            className="w-full rounded-lg border p-3 text-sm outline-none"
          />
          <button className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 text-sm text-white">
            <Plus size={17} /> New
          </button>
        </div>

        <p className="mt-6 text-sm text-slate-500">
          Conversation search: {search || "Enter an AWB or conversation ID"}.
          Live conversation records will be connected to the backend next.
        </p>
      </div>
    </div>
  );
}
