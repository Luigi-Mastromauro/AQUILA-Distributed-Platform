import React from "react";
import { MdDownload } from "react-icons/md";
import { api, formatDate, formatMs, usePoll } from "../api";
import { Modal, ProgressBar, StatTile, StatusBadge } from "./ui";

/** Per-task view of one job, refreshed live while the job runs. */
export default function JobDetailsModal({ jobId, onClose }) {
  const { data: job, error } = usePoll(jobId ? `/jobs/${jobId}` : null, 1500);

  return (
    <Modal visible={!!jobId} onClose={onClose} title={job ? `Job #${job.id} — ${job.name}` : "Job"} width="max-w-5xl">
      {error && <div className="text-status-offline text-sm">{error}</div>}
      {job && (
        <>
          <div className="flex items-center gap-4 mb-4">
            <StatusBadge status={job.status} />
            <div className="flex-1">
              <ProgressBar value={job.progress} status={job.status} />
            </div>
            <span className="text-sm text-app-gray">{job.progress}%</span>
            <a
              href={api.url(`/jobs/${job.id}/results.csv`)}
              className="flex items-center gap-1 text-sm text-app-gray hover:text-app-yellow"
            >
              <MdDownload size={18} /> CSV
            </a>
          </div>

          <div className="flex flex-wrap gap-3 mb-6">
            <StatTile label="Tasks" value={job.total} hint={`${job.counts.done} done · ${job.counts.failed} failed`} />
            <StatTile label="Makespan" value={formatMs(job.makespan_ms)} hint="first dispatch → last result" />
            <StatTile label="Avg task" value={formatMs(job.avg_task_ms)} />
            <StatTile label="FPGAs used" value={job.boards_used.length} hint={job.boards_used.join(", ") || "—"} />
            {job.numeric && (
              <StatTile
                label="Aggregate"
                value={Number(job.numeric.sum.toFixed(3)).toString()}
                hint={`mean ${Number(job.numeric.mean.toFixed(3))} · min ${job.numeric.min} · max ${job.numeric.max}`}
              />
            )}
          </div>

          <div className="text-xs text-app-gray mb-2">
            Configuration {job.config_name} · submitted {formatDate(job.created_at)}
          </div>
          <div className="max-h-[45vh] overflow-y-auto">
            <table className="table-auto text-left w-full text-sm">
              <thead className="sticky top-0">
                <tr className="bg-app-lighter-dark">
                  <th className="px-3 py-2">#</th>
                  <th>Params</th>
                  <th>FPGA</th>
                  <th>Status</th>
                  <th>Result</th>
                  <th>Attempts</th>
                  <th>Duration</th>
                </tr>
              </thead>
              <tbody>
                {job.tasks.map((t) => (
                  <tr key={t.id} className="border-b border-app-lighter-lighter-dark">
                    <td className="px-3 py-2 text-app-gray">{t.id}</td>
                    <td title={t.params_preview}>
                      <span className="font-semibold">{t.params_file}</span>
                      <span className="text-app-gray text-xs ml-2 font-mono">{t.params_preview}</span>
                    </td>
                    <td>{t.board_id ? `${t.board_id} (${t.ip})` : "—"}</td>
                    <td>
                      <StatusBadge status={t.status} />
                    </td>
                    <td className="font-mono max-w-[16rem] truncate" title={t.error || t.result || ""}>
                      {t.result || (t.error ? <span className="text-status-offline">{t.error}</span> : "—")}
                    </td>
                    <td>{t.attempts}</td>
                    <td>{formatMs(t.duration_ms)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Modal>
  );
}
