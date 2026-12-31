"use client";

import { useCallback, useEffect, useState } from "react";
import type { Investigation } from "@/lib/investigation";
import { CasePlayer } from "./CasePlayer";

type State = { kind: "loading" } | { kind: "error" } | { kind: "ready"; data: Investigation };

export function CaseLoader({ id }: { id: string }) {
  const [state, setState] = useState<State>({ kind: "loading" });

  const load = useCallback(async () => {
    try {
      const r = await fetch(`/case-files/${id}.json`);
      if (!r.ok) throw new Error(String(r.status));
      const data = (await r.json()) as Investigation;
      if (data.schema_version !== "1.1") throw new Error("schema version");
      setState({ kind: "ready", data });
    } catch {
      setState({ kind: "error" });
    }
  }, [id]);

  useEffect(() => {
    // State is only set after the request settles.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  if (state.kind === "ready") return <CasePlayer data={state.data} />;
  return (
    <main className="grid min-h-dvh place-items-center p-6 text-center">
      {state.kind === "loading" ? (
        <p role="status">Loading the case file…</p>
      ) : (
        <div role="alert">
          <p>The case file could not be loaded.</p>
          <button
            className="mt-4 cursor-pointer rounded border border-line px-4 py-2 hover:bg-ink-2"
            onClick={() => {
              setState({ kind: "loading" });
              void load();
            }}
          >
            Try again
          </button>
        </div>
      )}
    </main>
  );
}
