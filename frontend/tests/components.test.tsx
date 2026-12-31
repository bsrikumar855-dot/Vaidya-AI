import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import type { Provenance } from "@vaidya/shared-contracts";
import axe from "axe-core";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FindingProvenance } from "@/components/clinical/finding-provenance";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { TextField } from "@/components/ui/text-field";

afterEach(cleanup);

const sourceId = "00000000-0000-4000-8000-000000000001";
const provenance: Provenance = {
  produced_by: "test-producer",
  producer_version: "1.0.0",
  source_artifact_ids: [sourceId],
  parent_ids: [],
  notes: null,
};

describe("shared components", () => {
  it("associates the input with its label, instructions and errors", () => {
    render(
      <TextField
        id="workspace-name"
        label="Workspace name"
        hint="Use at least three characters."
        error="Enter a longer name."
        required
      />,
    );

    const field = screen.getByRole("textbox", { name: /workspace name/i });
    expect(field.getAttribute("aria-describedby")).toBe("workspace-name-error workspace-name-hint");
    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(field.hasAttribute("required")).toBe(true);
    expect(document.getElementById("workspace-name-error")?.textContent).toBe("Enter a longer name.");
    expect(document.getElementById("workspace-name-hint")?.textContent).toBe("Use at least three characters.");
  });

  it("defaults to a non-submitting button and leaves submission opt-in", () => {
    const onSubmit = vi.fn((event) => event.preventDefault());
    render(
      <form onSubmit={onSubmit}>
        <Button variant="secondary">Edit</Button>
        <Button type="submit">Save</Button>
      </form>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    expect(onSubmit).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(onSubmit).toHaveBeenCalledOnce();
  });

  it("announces an error without placing the recovery action in the alert", () => {
    const retry = vi.fn();
    render(
      <StatePanel state="error" title="Could not load cases" description="Try loading the list again.">
        <Button onClick={retry}>Try again</Button>
      </StatePanel>,
    );

    const alert = screen.getByRole("alert");
    expect(alert.textContent).toContain("Could not load cases");
    const action = screen.getByRole("button", { name: "Try again" });
    expect(alert.contains(action)).toBe(false);
    fireEvent.click(action);
    expect(retry).toHaveBeenCalledOnce();
  });

  it("always labels a fixture and never presents it as an approved finding", () => {
    render(
      <FindingProvenance
        executionMode="FIXTURE"
        reviewStatus="APPROVED"
        provenance={provenance}
        limitations={[{ code: "TEST_ONLY", message: "Test data only." }]}
        renderSource={(id) => <a href={`#${id}`}>Open test source</a>}
      />,
    );

    expect(screen.getByText("Test fixture, not medical inference")).toBeTruthy();
    expect(screen.getByText("Test data only.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Open test source" }).getAttribute("href")).toBe(`#${sourceId}`);
    expect(screen.queryByText("Approved by reviewer")).toBeNull();
  });

  it.each(["light", "dark"])("has no axe markup violations in the %s theme", async (theme) => {
    const { container } = render(
      <main data-theme={theme}>
        <h1>Component test</h1>
        <form>
          <TextField label="Workspace name" hint="Use at least three characters." />
          <Button type="submit">Save</Button>
        </form>
        <StatePanel state="empty" title="No workspaces" />
        <FindingProvenance
          executionMode="LIVE"
          reviewStatus="UNREVIEWED"
          provenance={provenance}
          limitations={[]}
          renderSource={(id) => <a href={`#${id}`}>Open test source</a>}
        />
      </main>,
    );

    const result = await axe.run(container, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
      // jsdom has no layout. The design-system contrast suite covers the token pairs.
      rules: { "color-contrast": { enabled: false } },
    });
    expect(result.violations.map(({ id }) => id)).toEqual([]);
  });
});
