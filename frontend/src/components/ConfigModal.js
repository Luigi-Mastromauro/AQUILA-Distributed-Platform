import React, { useEffect, useState } from "react";
import ClusterButton from "./ClusterButton";
import FileUpload from "./FileUpload";
import FpgaPicker from "./FpgaPicker";
import { api, usePoll } from "../api";
import { ErrorBanner, Field, inputClass, Modal, PrimaryButton, SecondaryButton } from "./ui";

/** Create a configuration: name, computing domain, specific FPGAs, firmware files. */
export default function ConfigModal({ visible, onClose, onCreated }) {
  const [name, setName] = useState("");
  const [systemType, setSystemType] = useState("pure");
  const [fpgas, setFpgas] = useState([]);
  const [computeFile, setComputeFile] = useState(null);
  const [configFile, setConfigFile] = useState(null);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  const { data: boards } = usePoll(visible ? "/devices" : null, 3000);

  useEffect(() => {
    if (visible) {
      setName("");
      setSystemType("pure");
      setFpgas([]);
      setComputeFile(null);
      setConfigFile(null);
      setError(null);
    }
  }, [visible]);

  const filled = name.trim() && systemType && fpgas.length > 0;

  const create = async () => {
    if (!filled || saving) return;
    const form = new FormData();
    form.append("name", name.trim());
    form.append("system_type", systemType);
    form.append("fpgas", fpgas.join(","));
    if (computeFile) form.append("compute_file", computeFile);
    if (configFile) form.append("config_file", configFile);
    setSaving(true);
    setError(null);
    try {
      const config = await api.postForm("/configs", form);
      // No files uploaded (or Reconfigurable): continue in the code editor.
      onCreated && onCreated(config, !(computeFile && configFile) || systemType === "hybrid");
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      visible={visible}
      onClose={onClose}
      title="New Configuration"
      footer={
        <>
          <SecondaryButton onClick={onClose}>Close</SecondaryButton>
          <PrimaryButton onClick={create} disabled={!filled || saving}>
            {saving ? "Creating…" : "Create"}
          </PrimaryButton>
        </>
      }
    >
      <Field label="Cluster name">
        <input className={inputClass} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. regression-16" />
      </Field>

      <Field label="Computing domain">
        <div className="grid grid-cols-3 gap-4">
          {["pure", "hybrid", "edge"].map((t) => (
            <ClusterButton key={t} type={t} selected={systemType === t} onSelect={setSystemType} />
          ))}
        </div>
        <p className="text-xs text-app-gray mt-2">
          {systemType === "hybrid"
            ? "Your own FPGA logic: write it in Verilog (in the editor or in Vivado), generate the bitstream, and compute.c on the ARM CPU feeds it the data."
            : "compute.c runs on the ARM CPU of each selected FPGA; the FPGA fabric keeps the standard cluster logic."}
        </p>
      </Field>

      <div className="mb-5">
        <span className="block text-sm font-semibold mb-2">FPGAs</span>
        {boards ? (
          <FpgaPicker boards={boards} value={fpgas} onChange={setFpgas} />
        ) : (
          <div className="text-app-gray text-sm">Loading devices…</div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
        <FileUpload prompt="Compute file (*.c)" accept=".c" file={computeFile} setFile={setComputeFile} />
        <FileUpload prompt="Configuration file (*.h)" accept=".h" file={configFile} setFile={setConfigFile} />
      </div>
      <p className="text-xs text-app-gray mb-3">
        Optional. No code yet? Leave them empty: the configuration starts from the standard compute.c and config_apps.h and
        the code editor opens right after Create{systemType === "hybrid" ? ", with the Vivado project for the FPGA logic" : ""}.
      </p>
      <ErrorBanner message={error} />
    </Modal>
  );
}
