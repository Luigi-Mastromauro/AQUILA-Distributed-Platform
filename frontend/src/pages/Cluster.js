import React, { useState } from "react";
import { MdRefresh, MdSettings } from "react-icons/md";
import FpgaCard, { GROUP_COLORS } from "../components/FpgaCard";
import PoolSettingsModal from "../components/PoolSettingsModal";
import { api, formatTime, timeAgo, usePoll } from "../api";
import { AppTitle, EmptyState, ErrorBanner, Panel, StatTile, StatusBadge, SystemTypeIcon } from "../components/ui";

/** Whole-cluster view: every FPGA, its group, the task queue and live status. */
function Cluster() {
  const { data, error, refresh } = usePoll("/cluster", 2000);
  const [filter, setFilter] = useState("all");
  const [showSettings, setShowSettings] = useState(false);
  const [actionError, setActionError] = useState(null);

  const colorOf = {};
  (data ? data.groups : []).forEach((g, i) => (colorOf[g.id] = GROUP_COLORS[i % GROUP_COLORS.length]));

  const visible = (board) => {
    if (filter === "all") return true;
    if (filter === "pool") return board.in_pool && !board.broken;
    if (filter === "unassigned") return board.in_pool && !board.broken && !board.group_id;
    return board.group_id === filter;
  };

  const pollNow = async () => {
    try {
      await api.post("/cluster/poll");
      setTimeout(refresh, 1200);
    } catch (err) {
      setActionError(err.message);
    }
  };

  const resetBoard = async (board) => {
    try {
      await api.post(`/devices/${board.id}/reset`);
      refresh();
    } catch (err) {
      setActionError(err.message);
    }
  };

  const s = data ? data.summary : null;

  const chip = (key, label, color) => (
    <button
      key={key}
      type="button"
      onClick={() => setFilter(key)}
      className={`px-3 py-1 rounded-2xl text-sm border-2 ease-in-out duration-200 flex items-center gap-2 ${
        filter === key ? "border-app-yellow text-app-yellow" : "border-app-lighter-lighter-dark text-app-gray hover:text-app-white"
      }`}
    >
      {color && <span className="w-2.5 h-2.5 rounded-full" style={{ background: color }} />}
      {label}
    </button>
  );

  return (
    <div className="w-full p-4 lg:p-8 flex flex-col gap-6 overflow-y-auto [&>*]:shrink-0">
      {/* Header: title, then the poll controls just below it on the right */}
      <div className="flex flex-col gap-3 mt-4">
        <AppTitle />
        <div className="flex justify-center lg:justify-end items-center gap-4 text-sm text-app-gray">
          <span>Last poll {data ? timeAgo(data.last_poll) : "—"}</span>
          <button type="button" onClick={pollNow} className="flex items-center gap-1 hover:text-app-yellow">
            <MdRefresh size={20} /> Poll now
          </button>
          <button type="button" onClick={() => setShowSettings(true)} className="flex items-center gap-1 hover:text-app-yellow">
            <MdSettings size={20} /> Aquila pool
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />
      <ErrorBanner message={actionError} />

      {/* Summary */}
      {s && (
        <div className="flex flex-wrap gap-3">
          <StatTile
            label="Answering PING"
            value={s.observe ? `${s.answering}/${s.total}` : `${s.answering}`}
            accent={s.answering ? "text-status-free" : "text-status-offline"}
            hint={s.observe ? "whole cluster, live" : "observation off: pool only"}
          />
          <StatTile
            label="JTAG cables"
            value={`${s.jtag_connected}/${s.total}`}
            hint={s.jtag_missing ? `${s.jtag_missing} not connected` : "all connected"}
          />
          <StatTile label="Aquila pool" value={s.pool} hint={`of ${s.total} boards`} />
          <StatTile label="Free" value={s.free} accent="text-status-free" />
          <StatTile label="Busy" value={s.busy} accent="text-status-busy" />
          <StatTile label="Offline" value={s.offline} accent="text-status-offline" />
          <StatTile label="Queued tasks" value={s.queued_tasks} accent="text-app-yellow" />
          <StatTile label="Other projects" value={s.external} hint={`${s.broken} broken`} />
        </div>
      )}

      {data && s.pool === 0 && (
        <EmptyState title="No boards are reserved for Aquila">
          The cluster is shared with other projects, so Aquila does not touch any board until you add it to the
          Aquila pool. Click “Aquila pool” to reserve boards.
        </EmptyState>
      )}

      <div className="flex flex-col 2xl:flex-row gap-6">
        {/* Boards */}
        <div className="flex-1 flex flex-col gap-4 min-w-0">
          <div className="flex flex-wrap gap-2">
            {chip("all", "All")}
            {chip("pool", "Aquila pool")}
            {chip("unassigned", "Unassigned")}
            {(data ? data.groups : []).map((g) => chip(g.id, g.name, colorOf[g.id]))}
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-5 gap-3">
            {(data ? data.boards : []).map((b) => (
              <FpgaCard
                key={b.id}
                board={b}
                groupColor={b.group_id ? colorOf[b.group_id] : null}
                dimmed={!visible(b)}
                onReset={resetBoard}
              />
            ))}
          </div>
        </div>

        {/* Groups, queue, activity */}
        <div className="2xl:w-96 flex flex-col gap-6 [&>*]:shrink-0">
          <Panel title="Groups" bodyClassName="px-5 pb-4">
            {data && data.groups.length === 0 && <div className="text-sm text-app-gray">No configurations.</div>}
            {(data ? data.groups : []).map((g) => (
              <div key={g.id} className="py-3 border-b border-app-lighter-lighter-dark last:border-0">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: colorOf[g.id] }} />
                    <SystemTypeIcon type={g.system_type} size={18} className="text-app-gray shrink-0" />
                    <span className="font-semibold truncate">{g.name}</span>
                  </div>
                  <StatusBadge status={g.deploy_status || "not_deployed"} />
                </div>
                <div className="text-xs text-app-gray mt-1">
                  FPGAs <span className="font-mono">{g.fpga_spec}</span>
                </div>
                <div className="text-xs text-app-gray">
                  {g.queued} queued · {g.running} running · {g.done} done · {g.failed} failed
                </div>
              </div>
            ))}
          </Panel>

          <Panel title="Task queue" right={<span className="text-sm text-app-gray">{s ? s.queued_tasks : 0}</span>} bodyClassName="px-5 pb-4 max-h-72 overflow-y-auto">
            {data && data.queue.length === 0 && <div className="text-sm text-app-gray">Empty.</div>}
            {(data ? data.queue : []).map((q) => (
              <div key={q.id} className="flex items-center gap-3 py-2 border-b border-app-lighter-lighter-dark last:border-0 text-sm">
                <span className="text-app-gray w-8 text-right">#{q.position}</span>
                <span className="w-2.5 h-2.5 rounded-full" style={{ background: colorOf[q.config_id] }} />
                <span className="truncate flex-1">{q.params_file}</span>
                <span className="text-xs text-app-gray truncate max-w-[8rem]">{q.job_name}</span>
              </div>
            ))}
          </Panel>

          <Panel title="Activity" bodyClassName="px-5 pb-4 max-h-72 overflow-y-auto">
            {(data ? data.events : []).map((e, i) => (
              <div key={i} className="text-xs py-1.5 flex gap-2">
                <span className="text-app-gray shrink-0">{formatTime(e.time)}</span>
                <span
                  className={
                    e.level === "error" ? "text-status-offline" : e.level === "warning" ? "text-status-quarantined" : "text-app-white"
                  }
                >
                  {e.message}
                </span>
              </div>
            ))}
          </Panel>
        </div>
      </div>

      <PoolSettingsModal
        visible={showSettings}
        onClose={() => setShowSettings(false)}
        settings={data ? data.settings : null}
        onSaved={refresh}
      />
    </div>
  );
}

export default Cluster;
