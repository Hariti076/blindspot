import { Command } from "cmdk";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { FLAW_LABEL, FLAW_ORDER } from "../types";

const SCREENS = [
  ["/", "Overview"],
  ["/pipeline", "Pipeline"],
  ["/explorer", "Explorer"],
  ["/play", "Play"],
  ["/results", "Results"],
  ["/run", "Run it"],
  ["/audit", "Audit"],
  ["/history", "History"],
  ["/login", "Log in"],
] as const;

export function CommandPalette({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!open) setQuery("");
  }, [open]);

  function go(path: string) {
    navigate(path);
    onOpenChange(false);
  }

  return (
    <Command.Dialog open={open} onOpenChange={onOpenChange} label="Command palette" shouldFilter>
      <Command.Input value={query} onValueChange={setQuery} placeholder="Jump to a screen or filter the explorer" />
      <Command.List>
        <Command.Empty>No matches.</Command.Empty>
        <Command.Group heading="Screens">
          {SCREENS.map(([path, label]) => (
            <Command.Item key={path} value={`screen ${label}`} onSelect={() => go(path)}>
              {label}
            </Command.Item>
          ))}
        </Command.Group>
        <Command.Group heading="Filter explorer by flaw">
          <Command.Item value="filter all flaws" onSelect={() => go("/explorer")}>
            All flaws
          </Command.Item>
          {FLAW_ORDER.map((flaw) => (
            <Command.Item key={flaw} value={`filter ${FLAW_LABEL[flaw]}`} onSelect={() => go(`/explorer?flaw=${flaw}`)}>
              {FLAW_LABEL[flaw]}
            </Command.Item>
          ))}
        </Command.Group>
      </Command.List>
    </Command.Dialog>
  );
}
