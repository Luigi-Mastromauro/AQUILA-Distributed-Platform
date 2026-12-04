import React from "react";
import { MdDelete, MdDownload } from "react-icons/md";
import { TbPlayerStop } from "react-icons/tb";
import { api, formatMs } from "../api";
import { EmptyState, IconButton, ProgressBar, StatusBadge } from "./ui";

function formatNumber(n) {
  if (n === null || n === undefined) return "—";
  return Math.abs(n) >= 1e6 || (Math.abs(n) < 1e-2 && n !== 0) ? n.toExponential(3) : Number(n.toFixed(3)).toString();
}

/** All jobs with their progress and aggregated results. */
function JobsTable({ jobs, onOpen, onCancel, onDelete }) {
  if (jobs && jobs.length === 0) {
    return (
      <EmptyState title="No jobs yet">
        A job is a set of params files run on the FPGAs of a configuration: one task per file, dispatched to
        free boards in parallel.
      </EmptyState>
    );
  }
  return (
    <div className="h-full overflow-y-auto px-4 pb-4">
      <table className="table-auto text-app-white text-left w-full text-sm">
        <thead className="sticky top-0">
          <tr className="bg-app-lighter-dark">
            <th className="px-4 py-3">ID</th>
            <th>Job Name</th>
            <th>Configuration</th>
            <th className="w-48">Progress</th>
            <th>Status</th>
            <th>Duration</th>
            <th>Aggregate</th>
            <th className="text-right pr-4">Result</th>
          </tr>
        </thead>
        <tbody>
          {(jobs || []).map((j) => {
            const active = j.counts.queued > 0 || j.counts.running > 0;
            return (
              <tr
                key={j.id}
                className="border-b border-app-lighter-lighter-dark hover:bg-app-lighter-dark/60 cursor-pointer"
                onClick={() => onOpen(j)}
              >
                <td className="px-4 py-3">{j.id}</td>
                <td className="font-semibold">{j.name}</td>
                <td className="text-app-gray">{j.config_name}</td>
                <td className="pr-4">
                  <ProgressBar value={j.progress} status={j.status} />
                  <div className="text-xs text-app-gray mt-1">
                    {j.counts.done}/{j.total} done
                    {j.counts.failed ? ` · ${j.counts.failed} failed` : ""}
                    {j.counts.running ? ` · ${j.counts.running} running` : ""}
                  </div>
                </td>
                <td>
                  <StatusBadge status={j.status} />
                </td>
                <td title={j.avg_task_ms ? `avg task ${formatMs(j.avg_task_ms)}` : undefined}>{formatMs(j.makespan_ms)}</td>
                <td className="text-xs text-app-gray">
                  {j.numeric ? (
                    <span title={`min ${formatNumber(j.numeric.min)} · max ${formatNumber(j.numeric.max)}`}>
                      Σ {formatNumber(j.numeric.sum)} · μ {formatNumber(j.numeric.mean)}
                    </span>
                  ) : (
                    "—"
                  )}
                </td>
                <td className="text-right pr-2 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                  <a
                    href={api.url(`/jobs/${j.id}/results.csv`)}
                    className="inline-block p-1 text-app-gray hover:text-app-yellow"
                    title="Download results (CSV)"
                  >
                    <MdDownload size={20} />
                  </a>
                  {active ? (
                    <IconButton title="Cancel queued tasks" onClick={() => onCancel(j)}>
                      <TbPlayerStop size={20} />
                    </IconButton>
                  ) : (
                    <IconButton title="Delete job" onClick={() => onDelete(j)}>
                      <MdDelete size={20} />
                    </IconButton>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default JobsTable;
