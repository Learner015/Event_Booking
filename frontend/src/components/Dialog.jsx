import { useEffect } from "react";

export default function Dialog({
  icon = "⚠️", title, children, confirmText = "Confirm",
  danger = false, busy = false, onConfirm, onCancel,
}) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onCancel();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onCancel]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm" onClick={onCancel}>
      <div onClick={(e) => e.stopPropagation()} className="animate-pop w-full max-w-sm rounded-2xl bg-white p-6 shadow-2xl text-center">
        <div className={`mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-full text-2xl ${danger ? "bg-red-100" : "bg-indigo-100"}`}>
          {icon}
        </div>
        <h3 className="text-lg font-bold">{title}</h3>
        <div className="mt-2 text-sm text-gray-500">{children}</div>
        <div className="mt-5 flex gap-2">
          <button onClick={onCancel} className="flex-1 rounded-lg border py-2 font-medium hover:bg-gray-50">
            Cancel
          </button>
          <button
            onClick={onConfirm}
            disabled={busy}
            className={`flex-1 rounded-lg py-2 font-semibold text-white disabled:opacity-60 ${danger ? "bg-red-600 hover:bg-red-700" : "bg-indigo-600 hover:bg-indigo-700"}`}
          >
            {busy ? "Please wait..." : confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}
