import React from "react";
import { formatMs, formatTime } from "../api";
import { EmptyState, StatusBadge } from "./ui";

/** Most recent task results across all jobs. */
function ResultsTable({ results }) {
  if (results && results.length === 0) {
    return <EmptyState title="No results yet">Results appear here as soon as the FPGAs answer.</EmptyState>;
  }
  return (
    <div className="h-full overflow-y-auto px-4 pb-4">
      <table className="table-auto text-app-white text-left w-full text-sm">
        <thead className="sticky top-0">
          <tr className="bg-app-lighter-dark">
            <th className="px-4 py-3">Task</th>
            <th>Job</th>
            <th>FPGA</th>
            <th>Result</th>
            <th>Duration</th>
            <th>Time</th>
          </tr>
        </thead>
        <tbody>
          {(results || []).map((t) => (
            <tr key={t.id} className="border-b border-app-lighter-lighter-dark">
              <td className="px-4 py-3" title={t.params_preview}>
                <div className="font-semibold">{t.params_file}</div>
              </td>
              <td className="text-app-gray">{t.job_name}</td>
              <td>{t.board_id || "—"}</td>
              <td className="font-mono max-w-[12rem] truncate" title={t.error || t.result}>
                {t.status === "done" ? t.result : <StatusBadge status="failed" />}
              </td>
              <td>{formatMs(t.duration_ms)}</td>
              <td className="text-app-gray">{formatTime(t.finished_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default ResultsTable;
