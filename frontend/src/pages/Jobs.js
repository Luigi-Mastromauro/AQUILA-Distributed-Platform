import React, { useState } from "react";
import { VscDiffAdded } from "react-icons/vsc";
import QueueItem from "../components/QueueItem";
import DevicesTable from "../components/DevicesTable";
import ResultsTable from "../components/ResultsTable";
import JobsTable from "../components/JobsTable";
import JobModal from "../components/JobModal";
import JobDetailsModal from "../components/JobDetailsModal";
import { api, usePoll } from "../api";
import { AppTitle, EmptyState, ErrorBanner, Panel } from "../components/ui";

function Jobs() {
  const [showModal, setShowModal] = useState(false);
  const [openJob, setOpenJob] = useState(null);
  const [actionError, setActionError] = useState(null);

  const jobs = usePoll("/jobs", 2000);
  const pending = usePoll("/tasks?status=queued,running", 1500);
  const devices = usePoll("/devices?pool_only=true", 2000);
  const results = usePoll("/results?limit=100", 2000);

  const refreshAll = () => {
    jobs.refresh();
    pending.refresh();
    results.refresh();
  };

  const cancelJob = async (job) => {
    if (!window.confirm(`Cancel the queued tasks of "${job.name}"? Tasks already on an FPGA will finish.`)) return;
    try {
      await api.post(`/jobs/${job.id}/cancel`);
      setActionError(null);
      refreshAll();
    } catch (err) {
      setActionError(err.message);
    }
  };

  const deleteJob = async (job) => {
    if (!window.confirm(`Delete job "${job.name}" and its results?`)) return;
    try {
      await api.del(`/jobs/${job.id}`);
      setActionError(null);
      refreshAll();
    } catch (err) {
      setActionError(err.message);
    }
  };

  const pendingTasks = pending.data || [];
  const queuedCount = pendingTasks.filter((t) => t.status === "queued").length;
  const runningCount = pendingTasks.length - queuedCount;

  return (
    <div className="w-full h-full grid gap-2 grid-cols-9 xl:grid-cols-6">
      <div className="col-span-6 xl:col-span-5 p-4 lg:p-8 flex flex-col gap-6 min-h-0 overflow-y-auto">
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-4 mt-4">
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="justify-self-start flex items-center gap-1 text-app-white hover:text-app-yellow ease-in-out duration-300"
          >
            <VscDiffAdded size={32} />
            <h3>New Job</h3>
          </button>
          <AppTitle />
          <div />
        </div>

        <ErrorBanner message={jobs.error} />
        <ErrorBanner message={actionError} />

        {/* Jobs */}
        <Panel title="Jobs" className="max-h-[40vh] min-h-[12rem]">
          <JobsTable jobs={jobs.data} onOpen={(j) => setOpenJob(j.id)} onCancel={cancelJob} onDelete={deleteJob} />
        </Panel>

        {/* Device Status and Results */}
        <div className="flex flex-col xl:flex-row gap-6 flex-1 min-h-[24rem]">
          <Panel title="Device Status" className="flex-1 min-h-[20rem]">
            <DevicesTable devices={devices.data} />
          </Panel>
          <Panel title="Results" className="flex-1 min-h-[20rem]">
            <ResultsTable results={results.data} />
          </Panel>
        </div>
      </div>

      {/* Queue */}
      <div className="col-span-3 xl:col-span-1 flex flex-col bg-app-dark overflow-y-hidden">
        <div className="bg-app-lighter-dark px-4 py-4 m-4 flex items-center justify-between gap-2">
          <div className="min-w-0">
            <h3 className="text-app-white font-semibold whitespace-nowrap">Pending Tasks</h3>
            <p className="text-app-gray text-xs whitespace-nowrap">
              {queuedCount} queued · {runningCount} running
            </p>
          </div>
          <span className="text-app-black bg-app-yellow font-semibold text-sm rounded-full px-3 py-1 whitespace-nowrap">
            {pendingTasks.length}
          </span>
        </div>
        <div className="flex-1 overflow-y-auto">
          {pendingTasks.length === 0 ? (
            <EmptyState title="Queue is empty">Submitted tasks wait here for a free FPGA.</EmptyState>
          ) : (
            pendingTasks.map((t) => <QueueItem key={t.id} task={t} />)
          )}
        </div>
      </div>

      <JobModal visible={showModal} onClose={() => setShowModal(false)} onCreated={refreshAll} />
      <JobDetailsModal jobId={openJob} onClose={() => setOpenJob(null)} />
    </div>
  );
}

export default Jobs;
