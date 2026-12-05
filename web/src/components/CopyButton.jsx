import { useState } from "react";

export default function CopyButton({ text, className = "" }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      window.prompt("Copy this link:", text);
    }
  };

  return (
    <button type="button" className={`btn btn-quiet ${className}`} onClick={copy}>
      {copied ? "Copied" : "Copy"}
    </button>
  );
}
