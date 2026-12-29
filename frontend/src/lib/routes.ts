export type NavGroup = "Workspace" | "Studios" | "Evidence" | "Oversight" | "System";

export interface AppRoute {
  /** Next.js path pattern. */
  path: string;
  title: string;
  /** What a person will be able to do here once it is built. */
  purpose: string;
  /** Product modules, M01-M12. */
  modules: readonly string[];
  /** Engines and agents the page depends on. */
  engines: readonly string[];
  /** Ids from docs/product/requirements.yaml. */
  requirements: readonly string[];
  /** Null keeps the route out of the navigation. */
  nav: NavGroup | null;
}

export const ROUTES = [
  {
    path: "/",
    title: "Vaidya AI",
    purpose: "Explain what the platform does, what it does not do, and how far it has been built.",
    modules: [],
    engines: [],
    requirements: ["FND-03"],
    nav: null,
  },
  {
    path: "/login",
    title: "Sign in",
    purpose: "Sign in through your organization's identity provider.",
    modules: ["M01"],
    engines: [],
    requirements: ["FR-0101", "SEC-01"],
    nav: null,
  },
  {
    path: "/onboarding",
    title: "Set up a workspace",
    purpose: "Create a workspace, choose its data policy and invite members with a role.",
    modules: ["M01"],
    engines: [],
    requirements: ["FR-0102", "FR-0103"],
    nav: null,
  },
  {
    path: "/dashboard",
    title: "Command center",
    purpose: "See recent cases, running jobs, pending reviews and which capabilities are available.",
    modules: ["M02"],
    engines: ["E13", "E24"],
    requirements: ["FR-0201"],
    nav: "Workspace",
  },
  {
    path: "/cases",
    title: "Cases",
    purpose: "Find, create and archive cases about synthetic or de-identified subjects.",
    modules: ["M03"],
    engines: ["E01", "E02"],
    requirements: ["FR-0301", "FR-0302"],
    nav: "Workspace",
  },
  {
    path: "/cases/[id]",
    title: "Case",
    purpose: "Work through one case: its files, analyses, findings, reviews and reports.",
    modules: ["M03"],
    engines: ["E01", "E02", "E17"],
    requirements: ["FR-0301", "FR-0302", "FR-0901"],
    nav: null,
  },
  {
    path: "/timeline",
    title: "Timeline",
    purpose: "Compare observations over time, only where units and codes are comparable.",
    modules: ["M09"],
    engines: ["E05", "E17"],
    requirements: ["FR-0901", "FR-0902"],
    nav: "Workspace",
  },
  {
    path: "/documents",
    title: "Document studio",
    purpose: "Read a medical document next to its extracted values, each linked to its exact source.",
    modules: ["M04"],
    engines: ["E01", "E02", "E03", "E04", "E05", "A02"],
    requirements: ["FR-0401", "FR-0402", "FR-0403", "FR-0404", "FR-0405"],
    nav: "Studios",
  },
  {
    path: "/imaging",
    title: "Imaging studio",
    purpose: "View medical images with model observations, explanation maps and stated limitations.",
    modules: ["M05"],
    engines: ["E01", "E02", "E06", "E21", "A03"],
    requirements: ["FR-0501", "FR-0502", "FR-0503", "FR-0504", "FR-0505", "FR-0506", "FR-0507"],
    nav: "Studios",
  },
  {
    path: "/claims",
    title: "Claim verification",
    purpose: "Break a medical claim into checkable parts and test each against published evidence.",
    modules: ["M06"],
    engines: ["E07", "E09", "E10", "E12", "E18", "E19", "A06", "A07"],
    requirements: ["FR-0601", "FR-0602", "FR-0603"],
    nav: "Studios",
  },
  {
    path: "/research",
    title: "Research copilot",
    purpose: "Ask a research question and get passages from approved sources with exact citations.",
    modules: ["M07"],
    engines: ["E07", "E08", "E09", "E10", "E12", "A04"],
    requirements: ["FR-0701", "FR-0702", "FR-0703"],
    nav: "Studios",
  },
  {
    path: "/multimodal",
    title: "Multimodal workspace",
    purpose: "Link document, imaging and literature observations into candidate findings.",
    modules: ["M08"],
    engines: ["E15", "E16", "E18", "E20", "A05"],
    requirements: ["FR-0801", "FR-0802"],
    nav: "Studios",
  },
  {
    path: "/evidence",
    title: "Evidence graph",
    purpose: "Trace a finding through observations, claims, citations and contradictions.",
    modules: ["M10"],
    engines: ["E11", "E12", "E18"],
    requirements: ["FR-1001", "FR-1002"],
    nav: "Evidence",
  },
  {
    path: "/workflows",
    title: "Execution observatory",
    purpose: "Inspect every workflow, agent, engine and model run with timing, cost and errors.",
    modules: ["M11"],
    engines: ["E13", "E14", "E24", "A01"],
    requirements: ["FR-1101", "FR-1102", "FR-1301"],
    nav: "Evidence",
  },
  {
    path: "/reviews",
    title: "Reviews",
    purpose: "Approve, reject or correct findings. Nothing counts as approved without a reviewer.",
    modules: ["M12"],
    engines: ["E20", "E22"],
    requirements: ["FR-1201", "SAFE-12"],
    nav: "Oversight",
  },
  {
    path: "/reports",
    title: "Reports",
    purpose: "Assemble reviewed findings into versioned reports and export them as PDF or JSON.",
    modules: ["M12"],
    engines: ["E12", "E22", "A08"],
    requirements: ["FR-1202"],
    nav: "Oversight",
  },
  {
    path: "/settings",
    title: "Settings",
    purpose: "Manage your profile, sessions and display preferences.",
    modules: ["M01"],
    engines: [],
    requirements: ["FR-0101", "NFR-03"],
    nav: "System",
  },
  {
    path: "/admin",
    title: "Administration",
    purpose: "Manage members, data policy, providers, models and the audit log.",
    modules: ["M01"],
    engines: ["E14", "E24"],
    requirements: ["FR-0104", "SEC-02", "SEC-09"],
    nav: "System",
  },
] as const satisfies readonly AppRoute[];

export type RoutePath = (typeof ROUTES)[number]["path"];

export const NAV_GROUPS: readonly NavGroup[] = [
  "Workspace",
  "Studios",
  "Evidence",
  "Oversight",
  "System",
];

export function getRoute(path: RoutePath): AppRoute {
  return ROUTES.find((r) => r.path === path)!;
}
