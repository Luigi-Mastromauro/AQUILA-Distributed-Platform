import React, { useEffect, useState } from "react";
import FileUpload from "./FileUpload";
import { api, usePoll } from "../api";
import { ErrorBanner, Field, inputClass, Modal, PrimaryButton, SecondaryButton, SYSTEM_TYPES } from "./ui";

/** Submit a job: pick a configuration and upload params files (or a zip of them). */
export default function JobModal({ visible, onClose, onCreated }) {
  const { data: configs } = usePoll(visible ? "/configs" : null, 5000);
  const [configId, setConfigId] = useState("");
  const [name, setName] = useState("");
  const [files, setFiles] = useState([]);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (visible) {
      setName("");
      setFiles([]);
      setError(null);
    }
  }, [visible]);

  useEffect(() => {
    if (configs && configs.length && !configs.find((c) => String(c.id) === String(configId))) {
      setConfigId(String(configs[0].id));
    }
  }, [configs, configId]);

  const selected = (configs || []).find((c) => String(c.id) === String(configId));
  const filled = selected && files.length > 0;

  const submit = async () => {
    if (!filled || saving) return;
    const form = new FormData();
    form.append("config_id", configId);
    if (name.trim()) form.append("name", name.trim());
    files.forEach((f) => form.append("files", f));
    setSaving(true);
    setError(null);
    try {
      const job = await api.postForm("/jobs", form);
      onCreated && onCreated(job);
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
      title="Create new Job"
      width="max-w-xl"
      footer={
        <>
          <SecondaryButton onClick={onClose}>Close</SecondaryButton>
          <PrimaryButton onClick={submit} disabled={!filled || saving}>
            {saving ? "Submitting…" : "Submit"}
          </PrimaryButton>
        </>
      }
    >
      {configs && configs.length === 0 ? (
        <ErrorBanner message="Create a configuration first (Config page)." />
      ) : (
        <>
          <Field label="Configuration">
            <select className={inputClass} value={configId} onChange={(e) => setConfigId(e.target.value)}>
              {(configs || []).map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} — {(SYSTEM_TYPES[c.system_type] || {}).short} · FPGAs {c.fpga_spec} ({c.online}/{c.devices} online)
                </option>
              ))}
            </select>
          </Field>
          {selected && selected.online === 0 && (
            <div className="text-xs text-status-quarantined -mt-3 mb-4">
              No FPGA of this configuration is online: tasks will wait in the queue.
            </div>
          )}
          <Field label="Job name (optional)">
            <input className={inputClass} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. regression run 3" />
          </Field>
          <FileUpload
            prompt="Params (*.txt files or a *.zip) — one task per file"
            accept=".txt,.zip"
            multiple
            files={files}
            setFiles={setFiles}
          />
          <ErrorBanner message={error} />
        </>
      )}
    </Modal>
  );
}
