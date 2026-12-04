import React, { useCallback, useEffect, useRef, useState } from "react";
import { IoClose } from "react-icons/io5";
import {
  TbAlertTriangle,
  TbBinary,
  TbCheck,
  TbCpu,
  TbDeviceFloppy,
  TbDownload,
  TbExternalLink,
  TbFileCode,
  TbFileImport,
  TbFileUpload,
  TbLoader2,
  TbPlayerPlay,
  TbPlayerStop,
  TbPlus,
  TbRestore,
  TbTrash,
} from "react-icons/tb";
import CodeEditor from "./CodeEditor";
import { api, formatDate, usePoll } from "../api";
import { ErrorBanner, IconButton, SYSTEM_TYPES } from "./ui";

const VERILOG_NAME = /^[A-Za-z_][A-Za-z0-9_]{0,63}\.v$/;
const BUILD_STEPS = [
  ["synthesis", "Synthesis"],
  ["implementation", "Implementation"],
  ["bitstream", "Bitstream"],
];
const SOURCE_LABELS = { template: "template", edited: "edited", uploaded: "uploaded" };
const BIT_SOURCES = { upload: "uploaded", build: "built by Aquila", vivado: "imported from Vivado" };

function SmallButton({ children, onClick, disabled, title, primary = false }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      title={title}
      className={`flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-semibold border ease-in-out duration-200 disabled:opacity-40 disabled:cursor-not-allowed ${
        primary
          ? "bg-app-red border-app-red text-white hover:enabled:bg-app-yellow hover:enabled:border-app-yellow hover:enabled:text-app-red"
          : "border-app-lighter-lighter-dark text-app-white hover:enabled:border-app-yellow hover:enabled:text-app-yellow"
      }`}
    >
      {children}
    </button>
  );
}

function FileItem({ file, active, dirty, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-center gap-2 px-3 py-1.5 rounded text-sm text-left ${
        active ? "bg-app-lighter-dark text-app-yellow" : "text-app-white hover:bg-app-lighter-dark/60"
      }`}
    >
      <TbFileCode size={16} className="shrink-0" />
      <span className="truncate font-mono flex-1">{file.name}</span>
      {dirty && <span className="w-2 h-2 rounded-full bg-app-yellow shrink-0" title="Unsaved changes" />}
      {file.top && <span className="text-[10px] text-app-gray">top</span>}
      {file.source && !dirty && <span className="text-[10px] text-app-gray">{SOURCE_LABELS[file.source] || file.source}</span>}
    </button>
  );
}

/** Bitstream panel of a Reconfigurable configuration: build with Vivado, open Vivado, import or upload a .bit. */
function FpgaPanel({ config, health, busy, act, onUploadClick }) {
  const v = config.vivado || {};
  const bit = config.bitstream;
  const building = v.status === "building";
  const vivadoOk = health ? health.vivado_available : true;
  const stepIndex = BUILD_STEPS.findIndex(([key]) => key === v.phase);

  return (
    <div className="flex flex-col gap-4 min-h-0">
      <div>
        <h4 className="font-semibold mb-2 flex items-center gap-2">
          <TbBinary size={18} /> Bitstream
        </h4>
        {bit ? (
          <div className="text-sm bg-app-lighter-dark rounded-md p-3">
            <div className="flex items-center gap-2 text-status-free font-semibold">
              <TbCheck size={16} /> Ready for Deploy
            </div>
            <div className="font-mono text-xs mt-1 truncate">{bit.filename}</div>
            <div className="text-xs text-app-gray">
              {BIT_SOURCES[bit.source] || bit.source} · {(bit.size / 1024).toFixed(0)} KB · {formatDate(bit.at)}
            </div>
          </div>
        ) : (
          <div className="text-sm bg-app-lighter-dark rounded-md p-3 text-app-gray">
            No bitstream yet. Write the Verilog, then generate it here or in Vivado.
          </div>
        )}
      </div>

      <div className="flex flex-col gap-2">
        {building ? (
          <SmallButton onClick={() => act("post", `/configs/${config.id}/vivado/cancel`)}>
            <TbPlayerStop size={16} /> Cancel build
          </SmallButton>
        ) : (
          <SmallButton
            primary
            disabled={busy || !vivadoOk || v.gui_open}
            title={
              !vivadoOk
                ? "Vivado is not installed on the server"
                : v.gui_open
                ? "Vivado is open on this project: generate the bitstream there, then Import"
                : "Save the Verilog files and run synthesis, implementation and bitstream generation"
            }
            onClick={() => act("build")}
          >
            <TbPlayerPlay size={16} /> Generate bitstream
          </SmallButton>
        )}
        <SmallButton
          disabled={busy || building || v.gui_open || !vivadoOk}
          title={`Opens this configuration's project in the Vivado GUI on the head node's screen (${
            health ? health.vivado_display : ":0"
          })`}
          onClick={() => act("post", `/configs/${config.id}/vivado/open`)}
        >
          <TbExternalLink size={16} /> {v.gui_open ? "Vivado is open" : "Open in Vivado"}
        </SmallButton>
        <SmallButton
          disabled={busy || building}
          title="Use the bitstream generated in Vivado (Generate Bitstream) for this project"
          onClick={() => act("post", `/configs/${config.id}/vivado/import`)}
        >
          <TbFileImport size={16} /> Import from Vivado
        </SmallButton>
        <SmallButton disabled={busy || building} onClick={onUploadClick} title="Upload a .bit built elsewhere">
          <TbFileUpload size={16} /> Upload .bit
        </SmallButton>
      </div>

      {v.gui_open && (
        <div className="text-xs bg-app-lighter-dark rounded-md p-3 text-app-gray">
          Vivado is open on this project. Edit the design there, run <b>Generate Bitstream</b>, then click{" "}
          <b>Import from Vivado</b>. Close Vivado before deleting or deploying the configuration.
        </div>
      )}

      {v.status && v.status !== "idle" && (
        <div className="flex flex-col gap-2 min-h-0">
          <div className="flex items-center justify-between text-sm">
            <span className="font-semibold">Last build</span>
            <span
              className={
                v.status === "built" ? "text-status-free" : v.status === "building" ? "text-status-busy" : "text-status-offline"
              }
            >
              {building && <TbLoader2 size={14} className="inline animate-spin mr-1" />}
              {v.status}
            </span>
          </div>
          {building && (
            <div className="flex gap-1">
              {BUILD_STEPS.map(([key, label], i) => (
                <div key={key} className="flex-1">
                  <div className={`h-1.5 rounded ${i <= stepIndex ? "bg-app-yellow" : "bg-app-lighter-lighter-dark"}`} />
                  <div className={`text-[10px] mt-1 ${i === stepIndex ? "text-app-yellow" : "text-app-gray"}`}>{label}</div>
                </div>
              ))}
            </div>
          )}
          {v.log && <BuildLog text={v.log} />}
        </div>
      )}
    </div>
  );
}

function BuildLog({ text }) {
  const ref = useRef(null);
  useEffect(() => {
    if (ref.current) ref.current.scrollTop = ref.current.scrollHeight;
  }, [text]);
  return (
    <pre ref={ref} className="text-[11px] leading-4 bg-app-black rounded p-2 h-48 overflow-auto whitespace-pre-wrap font-mono">
      {text}
    </pre>
  );
}

/**
 * Code page of a configuration: edit compute.c / config_apps.h (ARM CPU) for every domain and,
 * for Reconfigurable configurations, the Verilog FPGA logic and its bitstream.
 */
export default function CodeWorkspace({ configId, onClose }) {
  const { data: config, refresh: refreshConfig } = usePoll(configId ? `/configs/${configId}` : null, 2000);
  const { data: files, refresh: refreshFiles } = usePoll(configId ? `/configs/${configId}/files` : null, 15000);
  const { data: health } = usePoll(configId ? "/health" : null, 30000);
  const [active, setActive] = useState("compute.c");
  const [saved, setSaved] = useState({});
  const [drafts, setDrafts] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const bitInput = useRef(null);

  const dirty = (name) => drafts[name] !== undefined && saved[name] !== undefined && drafts[name] !== saved[name];
  const dirtyNames = Object.keys(drafts).filter(dirty);

  const load = useCallback(
    async (name) => {
      try {
        const { content, exists } = await api.get(`/configs/${configId}/files/${encodeURIComponent(name)}`);
        // A file never saved comes back as the template: show it as unsaved.
        setSaved((s) => ({ ...s, [name]: exists === false ? "" : content }));
        setDrafts((d) => (d[name] === undefined ? { ...d, [name]: content } : d));
      } catch (err) {
        setError(err.message);
      }
    },
    [configId]
  );

  useEffect(() => {
    if (configId && saved[active] === undefined) load(active);
  }, [configId, active, saved, load]);

  const save = async (name) => {
    if (!dirty(name)) return true;
    try {
      await api.putJson(`/configs/${configId}/files/${encodeURIComponent(name)}`, { content: drafts[name] });
      setSaved((s) => ({ ...s, [name]: drafts[name] }));
      setError(null);
      refreshConfig();
      refreshFiles();
      return true;
    } catch (err) {
      setError(`${name}: ${err.message}`);
      return false;
    }
  };

  const run = async (fn) => {
    setBusy(true);
    try {
      await fn();
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
      refreshConfig();
      refreshFiles();
    }
  };

  const act = (kind, path) =>
    run(async () => {
      if (kind === "build") {
        for (const name of dirtyNames.filter((n) => n.endsWith(".v"))) {
          if (!(await save(name))) throw new Error(`Could not save ${name}`);
        }
        await api.post(`/configs/${configId}/vivado/build`);
      } else {
        await api.post(path);
      }
    });

  const resetToTemplate = () =>
    run(async () => {
      if (!window.confirm(`Replace the editor content of ${active} with the standard template? (Not saved until you click Save.)`))
        return;
      const { content } = await api.get(`/templates/${active}`);
      setDrafts((d) => ({ ...d, [active]: content }));
    });

  const newVerilog = () => {
    const raw = window.prompt("Name of the new Verilog file (e.g. my_accelerator.v):", "my_logic.v");
    if (!raw) return;
    const name = raw.trim().endsWith(".v") ? raw.trim() : `${raw.trim()}.v`;
    if (!VERILOG_NAME.test(name)) {
      setError("Use letters, digits and _ only, ending with .v (e.g. my_logic.v)");
      return;
    }
    if ((files || []).some((f) => f.name === name)) {
      setActive(name);
      return;
    }
    const module = name.slice(0, -2);
    const skeleton = `\`timescale 1ns / 1ps\n\nmodule ${module} (\n  input clock,\n  input reset\n);\n\n// Your logic here. Instantiate it from template_top.v (or fifo_loopback.v)\n// to connect it to the ARM CPU.\n\nendmodule\n`;
    run(async () => {
      await api.putJson(`/configs/${configId}/files/${name}`, { content: skeleton });
      setSaved((s) => ({ ...s, [name]: skeleton }));
      setDrafts((d) => ({ ...d, [name]: skeleton }));
      setActive(name);
    });
  };

  const deleteActive = () =>
    run(async () => {
      if (!window.confirm(`Delete ${active}?`)) return;
      await api.del(`/configs/${configId}/files/${active}`);
      setDrafts(({ [active]: _, ...rest }) => rest);
      setSaved(({ [active]: _, ...rest }) => rest);
      setActive("compute.c");
    });

  const download = () => {
    const blob = new Blob([drafts[active] || ""], { type: "text/plain" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = active;
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const uploadBit = (event) => {
    const file = event.target.files && event.target.files[0];
    event.target.value = "";
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    run(() => api.postForm(`/configs/${configId}/bitstream`, form));
  };

  const close = () => {
    if (dirtyNames.length && !window.confirm(`Discard unsaved changes in ${dirtyNames.join(", ")}?`)) return;
    onClose();
  };

  useEffect(() => {
    // Escape inside the editor closes its popups (autocomplete, search), not the page.
    const onKey = (e) => e.key === "Escape" && !(e.target.closest && e.target.closest(".cm-editor")) && close();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!configId) return null;
  const hybrid = config && config.system_type === "hybrid";
  const cpuFiles = (files || []).filter((f) => f.group === "cpu");
  const fpgaFiles = (files || []).filter((f) => f.group === "fpga");
  const activeFile = (files || []).find((f) => f.name === active);
  const building = config && config.vivado && config.vivado.status === "building";

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/60 p-3 lg:p-6">
      <div className="bg-app-dark text-app-white rounded-xl shadow-2xl w-full max-w-[1500px] h-[94vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 pt-5 pb-3 gap-4">
          <div className="min-w-0">
            <h3 className="font-bold text-xl truncate">Code · {config ? config.name : "…"}</h3>
            {config && (
              <p className="text-xs text-app-gray">
                {(SYSTEM_TYPES[config.system_type] || {}).label} · FPGAs {config.fpga_spec} · changes reach the boards
                only when you Deploy
              </p>
            )}
          </div>
          <IconButton title="Close" onClick={close}>
            <IoClose size={22} />
          </IconButton>
        </div>

        {error && (
          <div className="px-6 pb-2">
            <ErrorBanner message={error} />
          </div>
        )}
        {config && config.warnings && config.warnings.length > 0 && (
          <div className="px-6 pb-2 text-xs text-status-quarantined flex gap-1">
            <TbAlertTriangle size={16} className="shrink-0" />
            <span>{config.warnings.join(" · ")}</span>
          </div>
        )}

        <div className="flex-1 min-h-0 flex gap-4 px-6 pb-5">
          {/* Files */}
          <aside className="w-56 shrink-0 flex flex-col gap-4 overflow-y-auto">
            <div>
              <div className="flex items-center gap-1.5 text-xs uppercase tracking-wide text-app-gray mb-1">
                <TbCpu size={14} /> ARM CPU
              </div>
              {cpuFiles.map((f) => (
                <FileItem key={f.name} file={f} active={f.name === active} dirty={dirty(f.name)} onClick={() => setActive(f.name)} />
              ))}
            </div>
            {hybrid && (
              <div>
                <div className="flex items-center gap-1.5 text-xs uppercase tracking-wide text-app-gray mb-1">
                  <TbBinary size={14} /> FPGA logic (Verilog)
                </div>
                {fpgaFiles.map((f) => (
                  <FileItem key={f.name} file={f} active={f.name === active} dirty={dirty(f.name)} onClick={() => setActive(f.name)} />
                ))}
                {config.vivado && !config.vivado.workspace && (
                  <SmallButton disabled={busy} onClick={() => act("post", `/configs/${configId}/vivado/workspace`)}>
                    Create Vivado project
                  </SmallButton>
                )}
                {config.vivado && config.vivado.workspace && (
                  <button
                    type="button"
                    onClick={newVerilog}
                    disabled={busy || building}
                    className="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-app-gray hover:text-app-yellow disabled:opacity-40"
                  >
                    <TbPlus size={16} /> New Verilog file
                  </button>
                )}
              </div>
            )}
            <div className="text-xs text-app-gray leading-5 mt-auto">
              {hybrid ? (
                <>
                  <b className="text-app-white">compute.c</b> runs on the ARM CPU: it receives each task and passes the data to
                  your logic. The <b className="text-app-white">Verilog</b> files are the FPGA logic: Vivado turns them into a
                  bitstream (.bit) that Deploy loads on the FPGAs.
                </>
              ) : (
                <>
                  <b className="text-app-white">compute.c</b> runs on the ARM CPU of every FPGA of this configuration: it reads
                  params.txt and sends one result back. The FPGA fabric keeps the standard cluster logic.
                </>
              )}
            </div>
          </aside>

          {/* Editor */}
          <section className="flex-1 min-w-0 flex flex-col gap-2">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono text-sm">{active}</span>
              {dirty(active) && <span className="text-xs text-app-yellow">unsaved</span>}
              <div className="ml-auto flex gap-2">
                <SmallButton primary disabled={!dirty(active) || busy} onClick={() => run(() => save(active))} title="Save (Ctrl+S)">
                  <TbDeviceFloppy size={16} /> Save
                </SmallButton>
                {activeFile && activeFile.has_template && (
                  <SmallButton disabled={busy} onClick={resetToTemplate} title="Load the standard template in the editor">
                    <TbRestore size={16} /> Template
                  </SmallButton>
                )}
                <SmallButton disabled={drafts[active] === undefined} onClick={download} title="Download this file">
                  <TbDownload size={16} />
                </SmallButton>
                {activeFile && activeFile.deletable && (
                  <SmallButton disabled={busy || building} onClick={deleteActive} title="Delete this file">
                    <TbTrash size={16} />
                  </SmallButton>
                )}
              </div>
            </div>
            <div className="flex-1 min-h-0">
              {drafts[active] === undefined ? (
                <div className="h-full flex items-center justify-center text-app-gray text-sm">Loading {active}…</div>
              ) : (
                <CodeEditor
                  name={active}
                  value={drafts[active]}
                  onChange={(text) => setDrafts((d) => ({ ...d, [active]: text }))}
                  onSave={() => save(active)}
                  readOnly={building && active.endsWith(".v")}
                />
              )}
            </div>
          </section>

          {/* FPGA logic */}
          {hybrid && (
            <aside className="w-80 shrink-0 overflow-y-auto">
              <FpgaPanel config={config} health={health} busy={busy} act={act} onUploadClick={() => bitInput.current.click()} />
              <input ref={bitInput} type="file" accept=".bit" className="hidden" onChange={uploadBit} />
            </aside>
          )}
        </div>
      </div>
    </div>
  );
}
