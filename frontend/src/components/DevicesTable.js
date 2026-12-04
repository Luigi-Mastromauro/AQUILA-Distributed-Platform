import React from "react";
import { formatMs, timeAgo } from "../api";
import { EmptyState, StatusBadge } from "./ui";

/** Live status of the Aquila FPGAs (from the device poller). */
function DevicesTable({ devices }) {
  if (devices && devices.length === 0) {
    return (
      <EmptyState title="No FPGAs in the Aquila pool">
        Add boards to the pool from the Cluster page.
      </EmptyState>
    );
  }
  return (
    <div className="h-full overflow-y-auto px-4 pb-4">
      <table className="table-auto text-app-white text-left w-full text-sm">
        <thead className="sticky top-0">
          <tr className="bg-app-lighter-dark">
            <th className="px-4 py-3">FPGA</th>
            <th>IP Address</th>
            <th>Group</th>
            <th>Last seen</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {(devices || []).map((d) => (
            <tr key={d.id} className="border-b border-app-lighter-lighter-dark">
              <td className="px-4 py-3 font-semibold">{d.id}</td>
              <td className="font-mono">{d.ip}</td>
              <td className="text-app-gray">{d.group_name || "—"}</td>
              <td className="text-app-gray" title={d.rtt_ms ? `RTT ${formatMs(d.rtt_ms)}` : undefined}>
                {timeAgo(d.last_seen)}
              </td>
              <td>
                <StatusBadge status={d.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default DevicesTable;
