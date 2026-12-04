import React, { useRef, useState } from "react";
import "./FileUpload.css";
import { TbCloudUpload } from "react-icons/tb";

/**
 * Drag & drop / click file input.
 *   single mode:   file, setFile(File|null)
 *   multiple mode: files, setFiles(File[])   (pass multiple)
 * `accept` filters extensions, e.g. ".c" or ".txt,.zip".
 */
function FileUpload(props) {
  const { prompt, accept, multiple = false, width } = props;
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef(null);

  const allowed = (file) => {
    if (!accept) return true;
    const name = file.name.toLowerCase();
    return accept.split(",").some((ext) => name.endsWith(ext.trim().toLowerCase()));
  };

  const take = (fileList) => {
    const files = Array.from(fileList || []).filter(allowed);
    if (!files.length) return;
    if (multiple) props.setFiles([...(props.files || []), ...files]);
    else props.setFile(files[0]);
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") setDragActive(true);
    else if (e.type === "dragleave") setDragActive(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    take(e.dataTransfer.files);
  };

  const handleChange = (e) => {
    take(e.target.files);
    e.target.value = ""; // allow re-selecting the same file
  };

  const label = () => {
    if (multiple) {
      const n = (props.files || []).length;
      return n ? `${n} file${n > 1 ? "s" : ""} selected — add more` : "Drop files or click to upload";
    }
    if (!props.file) return "Drop a file or click to upload";
    return props.file.name.length > 35 ? props.file.name.slice(0, 35) + "..." : props.file.name;
  };

  return (
    <div className={`my-3 ${width || "w-full"}`}>
      <h3 className="text-app-white font-semibold mb-2 text-sm">{prompt}</h3>
      <div className="form-file-upload" onDragEnter={handleDrag}>
        <input
          ref={inputRef}
          type="file"
          className="input-file-upload"
          multiple={multiple}
          accept={accept}
          onChange={handleChange}
        />
        <div
          role="button"
          tabIndex={0}
          onClick={() => inputRef.current.click()}
          onKeyDown={(e) => e.key === "Enter" && inputRef.current.click()}
          className={`${dragActive ? "drag-active" : ""} label-file-upload cursor-pointer`}
        >
          <div className="flex flex-col items-center">
            <TbCloudUpload size={24} className={props.file || (props.files || []).length ? "text-app-yellow" : "text-app-gray"} />
            <span className="upload-button text-app-gray">{label()}</span>
          </div>
        </div>
        {dragActive && (
          <div
            className="drag-file-element"
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
          />
        )}
      </div>
      {multiple && (props.files || []).length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2 max-h-24 overflow-y-auto">
          {props.files.map((f, i) => (
            <span key={`${f.name}-${i}`} className="text-xs bg-app-lighter-dark rounded px-2 py-1 flex items-center gap-1">
              {f.name}
              <button
                type="button"
                className="text-app-gray hover:text-status-offline"
                onClick={() => props.setFiles(props.files.filter((_, j) => j !== i))}
                aria-label={`Remove ${f.name}`}
              >
                ×
              </button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default FileUpload;
