import React from "react";
import { SystemTypeIcon, SYSTEM_TYPES } from "./ui";

/** One of the three computing-domain choices (General / Reconfigurable / Edge). */
function ClusterButton({ type, selected, onSelect }) {
  return (
    <button
      type="button"
      className="bg-app-lighter-dark p-2 rounded-md drop-shadow-sm w-full"
      onClick={() => onSelect(type)}
    >
      <div
        className={`flex flex-col items-center p-2 rounded-md border-2 ease-in-out duration-300 ${
          selected ? "border-app-yellow text-app-yellow" : "border-app-lighter-dark text-app-gray hover:border-app-yellow"
        }`}
      >
        <SystemTypeIcon type={type} size={40} />
        <span className="mt-1 text-sm text-center">{SYSTEM_TYPES[type].short}</span>
      </div>
    </button>
  );
}

export default ClusterButton;
