import React from "react";
import { TbPlugConnected, TbPlugConnectedX, TbWifi, TbWifiOff } from "react-icons/tb";
import { formatMs, timeAgo } from "../api";
import { StatusBadge, StatusDot } from "./ui";

export const GROUP_COLORS = ["#F8C542", "#4FA3D9", "#B575D8", "#4CC2A0", "#E0795B", "#9AA84A", "#D95B8F", "#7C8BE0"];

/** What the head node actually sees: PING answer and USB-JTAG cable. */
function RealState({ board }) {
  const ping =
    board.online === true
      ? { Icon: TbWifi, cls: "text-status-free", text: board.rtt_ms ? formatMs(board.rtt_ms) : "PING ok", title: "Answers PING" }
      : board.online === false
      ? { Icon: TbWifiOff, cls: "text-status-offline", text: "no PING", title: "Does not answer PING: off, or firmware without the UDP server" }
      : { Icon: TbWifiOff, cls: "text-app-gray", text: "not pinged", title: "Not observed (observation off)" };
  const jtag =
    board.jtag_connected === true
      ? { Icon: TbPlugConnected, cls: "text-status-free", text: "JTAG", title: `JTAG cable ${board.jtag} connected` }
      : board.jtag_connected === false
      ? { Icon: TbPlugConnectedX, cls: "text-status-offline", text: "no JTAG", title: `JTAG cable ${board.jtag} not connected to the head node` }
      : { Icon: TbPlugConnectedX, cls: "text-app-gray", text: "JTAG ?", title: "JTAG cable state unknown" };
  return (
    <div className="flex items-center gap-3 text-[11px]">
      {[ping, jtag].map(({ Icon, cls, text, title }) => (
        <span key={title} className={`flex items-center gap-1 ${cls}`} title={title}>
          <Icon size={13} /> {text}
        </span>
      ))}
    </div>
  );
}

/** One Zedboard in the Cluster dashboard. */
function FpgaCard({ board, groupColor, dimmed, onReset }) {
  const muted = board.status === "external" || board.status === "broken";
  return (
    <div
      className={`relative bg-app-dark rounded-md p-3 shadow-sm flex flex-col gap-2 border-l-4 transition-opacity duration-300 ${
        dimmed ? "opacity-25" : muted ? "opacity-75" : ""
      }`}
      style={{ borderLeftColor: groupColor || "transparent" }}
      title={board.jtag ? `JTAG ${board.jtag}` : undefined}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <StatusDot status={board.status} />
          <span className="font-semibold text-app-white">FPGA {board.id}</span>
        </div>
        <span className="text-xs text-app-gray font-mono">{board.ip}</span>
      </div>

      <div className="flex items-center justify-between gap-2">
        <StatusBadge status={board.status} />
        <span className={`flex items-center gap-1.5 text-xs min-w-0 ${board.group_name ? "text-app-white" : "text-app-gray"}`}>
          {groupColor && <span className="w-2 h-2 rounded-full shrink-0" style={{ background: groupColor }} />}
          <span className="truncate">{board.group_name || (board.in_pool && !board.broken ? "unassigned" : "")}</span>
        </span>
      </div>

      <div className="text-xs text-app-gray min-h-[2rem]">
        {board.status === "busy" && board.current_task_file ? (
          <>
            <div className="text-app-white truncate">▶ {board.current_task_file}</div>
            <div className="truncate">
              {board.current_job} · {timeAgo(board.task_started_at)}
            </div>
          </>
        ) : board.status === "external" ? (
          <div>Other projects · Aquila never sends tasks here</div>
        ) : board.status === "broken" ? (
          <div>Marked as broken · never used</div>
        ) : board.status === "quarantined" ? (
          <div>
            {board.timeouts} tasks lost in a row{" "}
            <button type="button" className="underline hover:text-app-yellow" onClick={() => onReset(board)}>
              reset
            </button>
          </div>
        ) : (
          <>
            <div>
              seen {timeAgo(board.last_seen)}
              {board.rtt_ms ? ` · ${formatMs(board.rtt_ms)}` : ""}
            </div>
            <div>
              {board.tasks_done} done · {board.tasks_failed} failed
            </div>
          </>
        )}
      </div>
      <RealState board={board} />
    </div>
  );
}

export default FpgaCard;
