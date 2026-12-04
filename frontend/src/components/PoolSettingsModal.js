import React, { useEffect, useState } from "react";
import { api, formatFpgaSpec, parseFpgaSpec } from "../api";
import { ErrorBanner, Field, inputClass, Modal, PrimaryButton, SecondaryButton } from "./ui";

/**
 * The cluster is shared with other projects: Aquila only polls and uses the
 * boards in its pool. This dialog edits the pool and the broken-boards list.
 */
export default function PoolSettingsModal({ visible, onClose, settings, onSaved }) {
  const [pool, setPool] = useState("");
  const [broken, setBroken] = useState("");
  const [observe, setObserve] = useState(true);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (visible && settings) {
      setPool(settings.pool_spec || "");
      setBroken(settings.broken_spec || "");
      setObserve(settings.observe !== false);
      setError(null);
    }
  }, [visible, settings]);

  const preview = (spec) => {
    if (!spec.trim()) return "none";
    try {
      const ids = parseFpgaSpec(spec);
      return `${ids.length} board${ids.length !== 1 ? "s" : ""}: ${formatFpgaSpec(ids)}`;
    } catch (err) {
      return err.message;
    }
  };

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      const result = await api.putJson("/cluster/settings", { pool, broken, observe });
      onSaved && onSaved(result);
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
      title="Aquila pool"
      width="max-w-xl"
      footer={
        <>
          <SecondaryButton onClick={onClose}>Close</SecondaryButton>
          <PrimaryButton onClick={save} disabled={saving}>
            {saving ? "Saving…" : "Save"}
          </PrimaryButton>
        </>
      }
    >
      <p className="text-sm text-app-gray mb-5">
        The cluster is shared with other projects. Aquila uploads to, runs tasks on and programs only the
        boards listed here; every other board is left alone. Remove boards from the pool before using them
        for another project.
      </p>
      <Field label="Boards reserved for Aquila" hint={preview(pool)}>
        <input className={inputClass} value={pool} onChange={(e) => setPool(e.target.value)} placeholder="e.g. 1-12" />
      </Field>
      <Field label="Broken boards (never used)" hint={preview(broken)}>
        <input className={inputClass} value={broken} onChange={(e) => setBroken(e.target.value)} placeholder="e.g. 4, 5" />
      </Field>
      <label className="flex items-start gap-3 mb-5 cursor-pointer">
        <input type="checkbox" className="mt-1 accent-app-yellow" checked={observe} onChange={(e) => setObserve(e.target.checked)} />
        <span className="text-sm">
          <span className="font-semibold">Show the real state of every board</span>
          <span className="block text-xs text-app-gray">
            Read-only: one PING every few seconds to all 40 boards (Aquila and FLAVIUM firmware just answer PONG) and the
            USB-JTAG cables seen by the head node. Turn it off if an experiment must not receive any extra packet.
          </span>
        </span>
      </label>
      <ErrorBanner message={error} />
    </Modal>
  );
}
