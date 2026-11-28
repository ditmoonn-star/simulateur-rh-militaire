import React, { createContext, useCallback, useContext, useState } from "react";
import { CheckCircle2, AlertTriangle, X } from "lucide-react";

interface ToastItem {
  id: number;
  kind: "success" | "error";
  message: string;
}

const ToastContext = createContext<{ notify: (message: string, kind?: "success" | "error") => void }>({
  notify: () => {},
});

export const useToast = () => useContext(ToastContext);

let nextId = 1;

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [items, setItems] = useState<ToastItem[]>([]);

  const notify = useCallback((message: string, kind: "success" | "error" = "success") => {
    const id = nextId++;
    setItems((prev) => [...prev, { id, kind, message }]);
    window.setTimeout(() => {
      setItems((prev) => prev.filter((i) => i.id !== id));
    }, 5000);
  }, []);

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 w-96">
        {items.map((item) => (
          <div
            key={item.id}
            className={`flex items-start gap-2 px-3 py-2.5 rounded-lg shadow-lg border text-[12.5px] ${
              item.kind === "success"
                ? "bg-white border-khaki-300"
                : "bg-white border-red-300"
            }`}
          >
            {item.kind === "success" ? (
              <CheckCircle2 className="w-4 h-4 text-khaki-600 shrink-0 mt-0.5" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
            )}
            <span className="flex-1 text-slate-700">{item.message}</span>
            <button
              onClick={() => setItems((prev) => prev.filter((i) => i.id !== item.id))}
              className="text-slate-400 hover:text-slate-600"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};
