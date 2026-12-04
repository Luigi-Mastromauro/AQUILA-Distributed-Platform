import React from "react";
import { StatusDot } from "./ui";

/** One pending task in the side queue (running tasks first, then queue order). */
function QueueItem({ task }) {
  const running = task.status === "running";
  return (
    <div className="flex items-center gap-4 mx-4 py-4 px-3 border-b border-app-lighter-lighter-dark">
      <span className="text-app-gray text-sm w-8 text-right">{running ? <StatusDot status="busy" /> : `#${task.queue_position}`}</span>
      <div className="min-w-0 flex-1">
        <div className="text-app-white text-sm font-semibold truncate">{task.params_file}</div>
        <div className="text-app-gray text-xs truncate">
          {task.job_name}
          {running ? ` · FPGA ${task.board_id}` : task.attempts > 0 ? ` · retry ${task.attempts}` : ""}
        </div>
      </div>
    </div>
  );
}

export default QueueItem;
