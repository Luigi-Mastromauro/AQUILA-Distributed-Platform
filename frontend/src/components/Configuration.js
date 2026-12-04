import React, { useState } from "react";
import { MdDelete, MdWarningAmber } from "react-icons/md";
import { TbCode, TbLoader2, TbUpload } from "react-icons/tb";
import { formatDate } from "../api";
import { IconButton, StatusBadge, SystemTypeIcon, SYSTEM_TYPES } from "./ui";

/** Card for one configuration (a named group of FPGAs). */
function Configuration({ config, onDelete, onDeploy, onCode, deployEnabled }) {
  const [showLog, setShowLog] = useState(false);
  const hybrid = config.system_type === "hybrid";
  const vivado = config.vivado || {};
  const needsBitstream = hybrid && !config.bitstream;
  const canDeploy =
    deployEnabled &&
    config.compute_file &&
    config.config_file &&
    !needsBitstream &&
    !vivado.gui_open &&
    vivado.status !== "building" &&
    config.deploy_status !== "deploying";

  return (
    <div className="text-app-white bg-app-dark p-5 rounded-md w-full sm:w-80 lg:w-96 shadow-sm flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm text-app-gray">
          {config.devices} FPGA{config.devices !== 1 ? "s" : ""} · {config.online} online
        </span>
        <div className="flex flex-row gap-1">
          <IconButton title={hybrid ? "Code: compute.c, Verilog, bitstream" : "Code: compute.c and config_apps.h"} onClick={() => onCode(config)}>
            <TbCode size={20} />
          </IconButton>
          <IconButton
            title={
              !deployEnabled
                ? "Deployment is disabled on the server"
                : needsBitstream
                ? "Generate or upload the bitstream first (Code)"
                : vivado.gui_open
                ? "Close Vivado first"
                : vivado.status === "building"
                ? "Bitstream build running"
                : "Build and program these FPGAs"
            }
            onClick={() => onDeploy(config)}
            disabled={!canDeploy}
          >
            <TbUpload size={20} />
          </IconButton>
          <IconButton
            title={config.queued || config.running ? "Has active tasks" : "Delete configuration"}
            onClick={() => onDelete(config)}
            disabled={config.queued > 0 || config.running > 0}
          >
            <MdDelete size={20} />
          </IconButton>
        </div>
      </div>

      <div className="flex gap-3 items-center">
        <SystemTypeIcon type={config.system_type} size={40} className="text-app-yellow" />
        <div className="min-w-0">
          <h3 className="text-lg font-semibold truncate">{config.name}</h3>
          <h6 className="text-sm font-light text-app-gray">{(SYSTEM_TYPES[config.system_type] || {}).label}</h6>
        </div>
      </div>

      <div className="text-sm">
        <span className="text-app-gray">FPGAs: </span>
        <span className="font-mono">{config.fpga_spec}</span>
      </div>

      <div className="flex flex-wrap gap-2 text-xs">
        <span className="bg-app-lighter-dark rounded px-2 py-1">{config.busy} busy</span>
        <span className="bg-app-lighter-dark rounded px-2 py-1">{config.queued} queued</span>
        <span className="bg-app-lighter-dark rounded px-2 py-1">{config.running} running</span>
      </div>

      <div className="flex flex-wrap gap-2 text-xs">
        {["compute.c", "config_apps.h"].map((name) => (
          <button
            type="button"
            key={name}
            onClick={() => onCode(config)}
            className="bg-app-lighter-dark rounded px-2 py-1 font-mono hover:text-app-yellow"
            title="Open in the editor"
          >
            {name}
            {config.sources && config.sources[name] && (
              <span className="text-app-gray font-sans"> · {config.sources[name]}</span>
            )}
          </button>
        ))}
        {hybrid && (
          <button
            type="button"
            onClick={() => onCode(config)}
            className={`rounded px-2 py-1 hover:text-app-yellow ${config.bitstream ? "bg-app-lighter-dark" : "border border-dashed border-status-quarantined text-status-quarantined"}`}
            title={config.bitstream ? "FPGA logic bitstream" : "Reconfigurable configurations need a bitstream before Deploy"}
          >
            {vivado.status === "building" ? (
              <span className="flex items-center gap-1">
                <TbLoader2 size={12} className="animate-spin" /> building bitstream · {vivado.phase}
              </span>
            ) : config.bitstream ? (
              <span className="font-mono">{config.bitstream.filename}</span>
            ) : (
              "no bitstream yet"
            )}
          </button>
        )}
        {vivado.gui_open && <span className="bg-app-lighter-dark rounded px-2 py-1 text-app-yellow">Vivado open</span>}
      </div>

      {config.warnings && config.warnings.length > 0 && (
        <div className="text-xs text-status-quarantined flex gap-1">
          <MdWarningAmber size={16} className="shrink-0" />
          <span>{config.warnings.join(" · ")}</span>
        </div>
      )}

      <div className="flex items-center justify-between mt-auto pt-1">
        <button
          type="button"
          className="disabled:cursor-default"
          onClick={() => setShowLog((v) => !v)}
          disabled={!config.deploy_log}
          title={config.deploy_log ? "Show deployment log" : undefined}
        >
          <StatusBadge status={config.deploy_status || "not_deployed"} />
        </button>
        <h6 className="text-xs font-light text-app-gray">{formatDate(config.created_at)}</h6>
      </div>
      {showLog && config.deploy_log && (
        <pre className="text-xs bg-app-black rounded p-2 max-h-48 overflow-auto whitespace-pre-wrap">{config.deploy_log}</pre>
      )}
    </div>
  );
}

export default Configuration;
