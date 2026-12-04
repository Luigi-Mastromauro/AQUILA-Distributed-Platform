import React, { Suspense, lazy, useState } from "react";
import { VscDiffAdded } from "react-icons/vsc";
import Configuration from "../components/Configuration";
import ConfigModal from "../components/ConfigModal";
import { api, usePoll } from "../api";
import { AppTitle, EmptyState, ErrorBanner } from "../components/ui";

// The code editor (CodeMirror) is loaded only when it is opened.
const CodeWorkspace = lazy(() => import("../components/CodeWorkspace"));

function Configurations() {
  const [showModal, setShowModal] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [codeFor, setCodeFor] = useState(null);
  const { data: configs, error, refresh } = usePoll("/configs", 3000);
  const { data: health } = usePoll("/health", 10000);

  const onDelete = async (config) => {
    if (!window.confirm(`Delete configuration "${config.name}"? Its FPGAs (${config.fpga_spec}) are released.`)) return;
    try {
      await api.del(`/configs/${config.id}`);
      setActionError(null);
      refresh();
    } catch (err) {
      setActionError(err.message);
    }
  };

  const onDeploy = async (config) => {
    if (
      !window.confirm(
        `Build the firmware and program FPGA(s) ${config.fpga_spec} over JTAG?\nAnything currently running on those boards will be overwritten.`
      )
    )
      return;
    try {
      await api.post(`/configs/${config.id}/deploy`);
      setActionError(null);
      refresh();
    } catch (err) {
      setActionError(err.message);
    }
  };

  return (
    <div className="p-4 lg:px-12 lg:py-16 w-full max-w-[1440px]">
      <AppTitle />
      <h2 className="text-center text-app-white font-semibold text-xl lg:text-2xl mt-8 lg:mt-10">Configurations</h2>
      <div className="flex mt-4 mb-4 lg:mb-8">
        <button
          type="button"
          onClick={() => setShowModal(true)}
          className="flex items-center gap-1 text-app-white hover:text-app-yellow ease-in-out duration-300"
        >
          <VscDiffAdded size={32} />
          <h3>Add Configuration</h3>
        </button>
      </div>

      <div className="max-w-3xl mx-auto mb-6 flex flex-col gap-3">
        <ErrorBanner message={error} />
        <ErrorBanner message={actionError} />
      </div>

      {configs && configs.length === 0 && (
        <EmptyState title="No configurations yet">
          A configuration is a named group of FPGAs from the Aquila pool, with the computing domain and the
          firmware they run. Create one to start submitting jobs.
        </EmptyState>
      )}

      <div className="flex flex-wrap gap-8 justify-center">
        {(configs || []).map((c) => (
          <Configuration
            key={c.id}
            config={c}
            onDelete={onDelete}
            onDeploy={onDeploy}
            onCode={(c) => setCodeFor(c.id)}
            deployEnabled={health ? health.deploy_enabled : false}
          />
        ))}
      </div>
      <ConfigModal
        visible={showModal}
        onClose={() => setShowModal(false)}
        onCreated={(config, openCode) => {
          refresh();
          if (openCode) setCodeFor(config.id);
        }}
      />
      {codeFor !== null && (
        <Suspense fallback={<div className="fixed inset-0 z-40 bg-black/60" />}>
          <CodeWorkspace
            configId={codeFor}
            onClose={() => {
              setCodeFor(null);
              refresh();
            }}
          />
        </Suspense>
      )}
    </div>
  );
}

export default Configurations;
