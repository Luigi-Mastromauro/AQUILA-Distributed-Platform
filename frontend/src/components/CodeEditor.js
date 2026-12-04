import React, { useMemo } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { cpp } from "@codemirror/lang-cpp";
import { StreamLanguage } from "@codemirror/language";
import { verilog } from "@codemirror/legacy-modes/mode/verilog";
import { useTheme } from "../contexts/ThemeContext";

/** Syntax-highlighted editor for C/C headers and Verilog. Ctrl/Cmd+S calls onSave. */
export default function CodeEditor({ name, value, onChange, onSave, readOnly = false }) {
  const { theme } = useTheme();
  const extensions = useMemo(
    () => (name && name.endsWith(".v") ? [StreamLanguage.define(verilog)] : [cpp()]),
    [name]
  );

  return (
    <div
      className="h-full min-h-0 overflow-hidden rounded-md border border-app-lighter-lighter-dark text-[13px]"
      onKeyDownCapture={(e) => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
          e.preventDefault();
          onSave && onSave();
        }
      }}
    >
      <CodeMirror
        value={value}
        height="100%"
        style={{ height: "100%" }}
        theme={theme === "light" ? "light" : "dark"}
        extensions={extensions}
        readOnly={readOnly}
        onChange={onChange}
        basicSetup={{ tabSize: 4, foldGutter: true, highlightActiveLine: true }}
      />
    </div>
  );
}
