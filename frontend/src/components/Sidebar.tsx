
"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Package,
  MessageSquare,
  Activity,
  BarChart3,
  Settings,
  Truck,
  ShieldCheck,
} from "lucide-react";

const navigation = [
  { name: "Overview", href: "/", icon: LayoutDashboard },
  { name: "NDR Shipments", href: "/shipments", icon: Package },
  { name: "Conversations", href: "/conversations", icon: MessageSquare },
  { name: "TMS Operations", href: "/operations", icon: Activity },
  { name: "Analytics", href: "/analytics", icon: BarChart3 },
  { name: "Settings", href: "/settings", icon: Settings },
];

function SidebarContent() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white">
      <div className="flex h-20 items-center gap-3 border-b border-slate-200 px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
          <Truck size={22} />
        </div>
        <div>
          <h1 className="text-lg font-bold text-slate-900">Dellivery</h1>
          <p className="text-xs text-slate-500">NDR Rescue Platform</p>
        </div>
      </div>

      <div className="px-4 pt-7">
        <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Workspace
        </p>

        <nav className="space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname === item.href ||
                  pathname.startsWith(item.href + "/");

            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition ${
                  active
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                }`}
              >
                <Icon size={19} />
                {item.name}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto p-4">
        <div className="rounded-xl border border-blue-100 bg-blue-50 p-4">
          <div className="mb-2 flex items-center gap-2 text-blue-700">
            <ShieldCheck size={18} />
            <span className="text-sm font-semibold">Rescue Engine</span>
          </div>
          <p className="text-xs leading-5 text-slate-600">
            Monitor delivery exceptions and manage shipment recovery.
          </p>
        </div>
        <p className="mt-4 text-center text-xs text-slate-400">
          Dellivery NDR Rescue
        </p>
      </div>
    </aside>
  );
}

export default function Sidebar() {
  return (
    <Suspense
      fallback={<aside className="fixed inset-y-0 left-0 w-64 bg-white" />}
    >
      <SidebarContent />
    </Suspense>
  );
}
