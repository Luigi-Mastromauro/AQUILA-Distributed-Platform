import React, { useEffect, useRef, useState } from "react";
import { formatFpgaSpec, parseFpgaSpec } from "../api";
import { StatusDot, STATUS_LABELS, inputClass } from "./ui";

/**
 * Select specific FPGAs, either by typing a range ("1-10, 15") or by clicking
 * boards on the grid (shift+click selects a range). Only boards of the Aquila
 * pool that are not broken and not owned by another configuration can be picked.
 */
function FpgaPicker({ boards, value, onChange, configId = null }) {
  const [text, setText] = useState(formatFpgaSpec(value));
  const [error, setError] = useState(null);
  const lastClicked = useRef(null);
  const typing = useRef(false);

  useEffect(() => {
    if (!typing.current) setText(formatFpgaSpec(value));
  }, [value]);

  const byId = {};
  (boards || []).forEach((b) => (byId[b.id] = b));

  const whyNot = (b) => {
    if (!b) return "Unknown FPGA";
    if (b.broken) return "Broken";
    if (!b.in_pool) return "Not in the Aquila pool (other projects)";
    if (b.group_id && b.group_id !== configId) return `Assigned to ${b.group_name}`;
    return null;
  };
  const selectable = (id) => !whyNot(byId[id]);

  // Live while typing (final=false): update the selection whenever the text
  // parses, but keep quiet about half-typed input such as "17-".
  // On blur/Enter (final=true): report parse errors too.
  const applyText = (raw, final = true) => {
    if (final) typing.current = false;
    if (!raw.trim()) {
      setError(null);
      onChange([]);
      return;
    }
    try {
      const ids = parseFpgaSpec(raw, boards ? boards.length : 40);
      const blocked = ids.filter((i) => !selectable(i));
      if (blocked.length) {
        setError(`Not available: ${formatFpgaSpec(blocked)} (${whyNot(byId[blocked[0]])}${blocked.length > 1 ? ", …" : ""})`);
      } else {
        setError(null);
      }
      onChange(ids.filter(selectable));
    } catch (err) {
      if (final) setError(err.message);
    }
  };

  const toggle = (id, event) => {
    if (!selectable(id)) return;
    const set = new Set(value);
    if (event.shiftKey && lastClicked.current !== null) {
      const [lo, hi] = [Math.min(lastClicked.current, id), Math.max(lastClicked.current, id)];
      const adding = !set.has(id);
      for (let i = lo; i <= hi; i++) {
        if (!selectable(i)) continue;
        if (adding) set.add(i);
        else set.delete(i);
      }
    } else if (set.has(id)) {
      set.delete(id);
    } else {
      set.add(id);
    }
    lastClicked.current = id;
    setError(null);
    onChange([...set].sort((a, b) => a - b));
  };

  const selectAllAvailable = () => {
    onChange((boards || []).filter((b) => selectable(b.id) && b.status === "free").map((b) => b.id));
    setError(null);
  };

  const legend = ["free", "busy", "offline", "broken", "external"];

  return (
    <div>
      <div className="flex gap-3 items-center">
        <input
          className={inputClass}
          placeholder="e.g. 1-10, 15, 20-22"
          value={text}
          onChange={(e) => {
            typing.current = true;
            setText(e.target.value);
            applyText(e.target.value, false);
          }}
          onBlur={(e) => applyText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              applyText(e.target.value);
            }
          }}
        />
        <span className="text-app-yellow font-semibold whitespace-nowrap">{value.length} selected</span>
      </div>
      {error && <div className="text-status-offline text-xs mt-1">{error}</div>}

      <div className="grid grid-cols-8 sm:grid-cols-10 gap-2 mt-4">
        {(boards || []).map((b) => {
          const selected = value.includes(b.id);
          const reason = whyNot(b);
          return (
            <button
              type="button"
              key={b.id}
              onClick={(e) => toggle(b.id, e)}
              title={`FPGA ${b.id} · ${b.ip} · ${STATUS_LABELS[b.status] || b.status}${reason ? " · " + reason : ""}`}
              className={`relative rounded-md py-2 text-sm font-semibold border-2 ease-in-out duration-150 ${
                reason
                  ? "border-transparent bg-app-lighter-dark/50 text-app-gray/60 cursor-not-allowed"
                  : selected
                  ? "border-app-yellow bg-app-yellow/20 text-app-yellow"
                  : "border-app-lighter-lighter-dark bg-app-lighter-dark text-app-white hover:border-app-yellow"
              }`}
            >
              {b.id}
              <StatusDot status={b.status} className="absolute top-1 right-1 !w-1.5 !h-1.5" />
            </button>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 mt-3">
        <div className="flex flex-wrap gap-3 text-xs text-app-gray">
          {legend.map((s) => (
            <span key={s} className="flex items-center gap-1">
              <StatusDot status={s} /> {STATUS_LABELS[s]}
            </span>
          ))}
        </div>
        <div className="flex gap-3 text-xs">
          <button type="button" className="text-app-gray hover:text-app-yellow underline" onClick={selectAllAvailable}>
            Select all free
          </button>
          <button type="button" className="text-app-gray hover:text-app-yellow underline" onClick={() => onChange([])}>
            Clear
          </button>
        </div>
      </div>
      <div className="text-xs text-app-gray mt-1">Tip: shift+click selects a range.</div>
    </div>
  );
}

export default FpgaPicker;
