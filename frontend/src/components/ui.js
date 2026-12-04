import React, { useEffect } from "react";
import { HiChip } from "react-icons/hi";
import { MdOutlineDeveloperBoard } from "react-icons/md";
import { RiRouterFill } from "react-icons/ri";
import { IoClose } from "react-icons/io5";

// ---- status -------------------------------------------------------------------

export const STATUS_LABELS = {
  free: "Free",
  busy: "Busy",
  offline: "Offline",
  broken: "Broken",
  external: "Other project",
  quarantined: "Quarantined",
  queued: "Queued",
  running: "Running",
  done: "Done",
  failed: "Failed",
  cancelled: "Cancelled",
  completed: "Completed",
  partial: "Partial",
  deploying: "Deploying",
  deployed: "Deployed",
  not_deployed: "Not deployed",
  building: "Building",
  built: "Built",
};

// Tailwind needs full class names in the source to generate them.
const STATUS_CLASSES = {
  free: "bg-status-free",
  busy: "bg-status-busy",
  offline: "bg-status-offline",
  unknown: "bg-status-unknown",
  broken: "bg-status-broken",
  external: "bg-status-external",
  quarantined: "bg-status-quarantined",
  queued: "bg-status-unknown",
  running: "bg-status-busy",
  done: "bg-status-free",
  completed: "bg-status-free",
  failed: "bg-status-offline",
  partial: "bg-status-quarantined",
  cancelled: "bg-status-broken",
  deploying: "bg-status-busy",
  deployed: "bg-status-free",
  not_deployed: "bg-status-unknown",
  building: "bg-status-busy",
  built: "bg-status-free",
};

export function statusBg(status) {
  return STATUS_CLASSES[status] || "bg-status-unknown";
}

export function StatusBadge({ status, className = "" }) {
  return (
    <span
      className={`inline-block whitespace-nowrap shadow-sm px-3 py-1 text-white rounded-2xl text-xs font-semibold ${statusBg(
        status
      )} ${className}`}
    >
      {STATUS_LABELS[status] || status}
    </span>
  );
}

export function StatusDot({ status, className = "" }) {
  return (
    <span
      className={`inline-block w-2.5 h-2.5 rounded-full ${statusBg(status)} ${
        status === "busy" ? "pulse-busy" : ""
      } ${className}`}
    />
  );
}

// ---- system type ------------------------------------------------------------------

export const SYSTEM_TYPES = {
  pure: { label: "General Computing", short: "General", Icon: HiChip },
  hybrid: { label: "Reconfigurable Computing", short: "Reconfigurable", Icon: MdOutlineDeveloperBoard },
  edge: { label: "Edge Computing", short: "Edge", Icon: RiRouterFill },
};

export function SystemTypeIcon({ type, size = 24, className = "" }) {
  const entry = SYSTEM_TYPES[type] || SYSTEM_TYPES.pure;
  const Icon = entry.Icon;
  return <Icon size={size} className={className} />;
}

// ---- layout ------------------------------------------------------------------------

export function Panel({ title, right, children, className = "", bodyClassName = "" }) {
  return (
    <div className={`bg-app-dark rounded-md flex flex-col min-h-0 shadow-sm ${className}`}>
      {(title || right) && (
        <div className="flex items-center justify-between px-5 pt-4 pb-3">
          <h3 className="text-app-white font-semibold text-lg">{title}</h3>
          <div className="flex items-center gap-2">{right}</div>
        </div>
      )}
      <div className={`flex-1 min-h-0 ${bodyClassName}`}>{children}</div>
    </div>
  );
}

export function StatTile({ label, value, accent = "", hint }) {
  return (
    <div className="bg-app-dark rounded-md px-5 py-4 shadow-sm min-w-[8rem] flex-1">
      <div className="text-app-gray text-xs uppercase tracking-wide">{label}</div>
      <div className={`text-2xl font-semibold mt-1 ${accent || "text-app-white"}`}>{value}</div>
      {hint && <div className="text-app-gray text-xs mt-1">{hint}</div>}
    </div>
  );
}

export function ProgressBar({ value, status }) {
  return (
    <div className="w-full h-2 rounded-full bg-app-lighter-lighter-dark overflow-hidden">
      <div
        className={`h-full rounded-full transition-all duration-500 ${statusBg(status === "running" || status === "queued" ? "busy" : status)}`}
        style={{ width: `${Math.max(0, Math.min(100, value))}%` }}
      />
    </div>
  );
}

export function EmptyState({ title, children }) {
  return (
    <div className="flex flex-col items-center justify-center text-center p-8 text-app-gray">
      <div className="font-semibold text-app-white mb-1">{title}</div>
      <div className="text-sm max-w-md">{children}</div>
    </div>
  );
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return (
    <div className="bg-status-offline/15 border border-status-offline/50 text-app-white rounded-md px-4 py-3 text-sm">
      {message}
    </div>
  );
}

// ---- page title ----------------------------------------------------------------------

export function AppTitle({ className = "" }) {
  return (
    <div className={`text-center select-none ${className}`}>
      <h1 className="text-app-yellow font-bold text-3xl lg:text-4xl tracking-[0.3em] pl-[0.3em]">AQUILA</h1>
      <p className="text-app-gray text-xs lg:text-sm tracking-wide mt-1">Distributed System Platform Development</p>
    </div>
  );
}

// ---- buttons ------------------------------------------------------------------------

export function PrimaryButton({ children, disabled, className = "", ...props }) {
  return (
    <button
      type="button"
      disabled={disabled}
      className={`py-2 px-4 rounded-lg font-bold border-2 ease-in-out duration-300 ${
        disabled
          ? "bg-app-lighter-dark border-app-lighter-dark text-app-gray cursor-not-allowed"
          : "bg-app-red border-app-red text-white hover:bg-app-yellow hover:border-app-yellow hover:text-app-red"
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function SecondaryButton({ children, className = "", ...props }) {
  return (
    <button
      type="button"
      className={`py-2 px-4 rounded-lg font-bold border-2 border-app-red text-app-white hover:border-app-yellow hover:text-app-yellow ease-in-out duration-300 ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function IconButton({ title, onClick, children, className = "", disabled }) {
  return (
    <button
      type="button"
      title={title}
      aria-label={title}
      disabled={disabled}
      onClick={onClick}
      className={`p-1 rounded text-app-gray hover:text-app-yellow ease-in-out duration-200 disabled:opacity-40 disabled:hover:text-app-gray ${className}`}
    >
      {children}
    </button>
  );
}

// ---- modal --------------------------------------------------------------------------

export function Modal({ visible, onClose, title, children, footer, width = "max-w-3xl" }) {
  useEffect(() => {
    if (!visible) return undefined;
    const onKey = (e) => e.key === "Escape" && onClose && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [visible, onClose]);

  if (!visible) return null;
  return (
    <div
      className="fixed inset-0 z-40 flex items-center justify-center bg-black/60 p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose && onClose()}
    >
      <div className={`bg-app-dark text-app-white rounded-xl shadow-2xl w-full ${width} max-h-[92vh] flex flex-col`}>
        <div className="flex items-center justify-between px-8 pt-6 pb-2">
          <h3 className="font-bold text-xl">{title}</h3>
          <IconButton title="Close" onClick={onClose}>
            <IoClose size={22} />
          </IconButton>
        </div>
        <div className="px-8 py-4 overflow-y-auto flex-1">{children}</div>
        {footer && <div className="px-8 pb-6 pt-2 flex justify-between gap-4">{footer}</div>}
      </div>
    </div>
  );
}

export function Field({ label, hint, children }) {
  return (
    <div className="block mb-5">
      <span className="block text-sm font-semibold mb-2">{label}</span>
      {children}
      {hint && <span className="block text-xs text-app-gray mt-1">{hint}</span>}
    </div>
  );
}

export const inputClass =
  "w-full bg-app-lighter-dark text-app-white rounded-md p-2 border border-app-lighter-lighter-dark focus:outline-none focus:border-app-yellow";
