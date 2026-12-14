import { NavLink, Outlet } from "react-router-dom";
import { DataSourceBadge } from "./DataSourceBadge";
import { DatasetSwitch } from "./DatasetSwitch";
import { useAppData } from "../api/AppDataContext";

const NAV = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/radar", label: "Team Radar", end: false },
  { to: "/draft", label: "Draft Lab", end: false },
  { to: "/evidence", label: "Evidence", end: false },
];

export function Layout() {
  const { dataset, bundle, quality, health, status, datasetKind } = useAppData();
  const fp =
    status === "live" && dataset
      ? dataset.fingerprint
      : bundle?.meta.dataset_fingerprint ?? "";
  const version =
    status === "live" && health
      ? health.analytics_version
      : bundle?.meta.analytics_version ?? "";
  const qStatus =
    status === "live" ? quality?.status : undefined;

  return (
    <div className="flex min-h-full flex-col">
      <a href="#main" className="skip-link">
        Skip to main content
      </a>
      <header className="sticky top-0 z-40 border-b border-edge bg-bg/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan/50 bg-cyan/10 text-cyan"
            >
              {/* Original double-helix glyph, no third-party marks. */}
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M7 3c0 6 10 6 10 12M17 3c0 6-10 6-10 12" />
                <path d="M8 6h8M8 12h8M8 18h8" strokeWidth="1.4" />
              </svg>
            </span>
            <div>
              <p className="text-sm font-bold leading-tight tracking-wide">DraftDNA</p>
              <p className="text-[10px] leading-tight text-ink-faint">
                Read the opponent. Rewrite the game.
              </p>
            </div>
          </div>
          <nav aria-label="Primary" className="order-3 -mx-1 w-full sm:order-none sm:w-auto">
            <ul className="flex flex-nowrap gap-1 overflow-x-auto">
              {NAV.map((n) => (
                <li key={n.to}>
                  <NavLink
                    to={n.to}
                    end={n.end}
                    className={({ isActive }) =>
                      `tap-target whitespace-nowrap rounded-md px-2 py-1.5 text-sm font-medium transition-colors sm:px-3 ${
                        isActive
                          ? "bg-cyan/15 text-cyan-dim"
                          : "text-ink-mute hover:bg-panel hover:text-ink"
                      }`
                    }
                  >
                    {n.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <div className="ml-auto flex flex-wrap items-center gap-3 text-xs text-ink-mute">
            {qStatus && (
              <span
                className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-semibold uppercase tracking-wider ${
                  qStatus === "pass"
                    ? "border-ok/50 bg-ok/10 text-ok"
                    : "border-warn/50 bg-warn/10 text-warn"
                }`}
              >
                quality: {qStatus}
              </span>
            )}
            {fp && (
              <span className="font-mono" title="Dataset fingerprint (SHA-256)">
                fp {fp.slice(0, 8)}
              </span>
            )}
            {version && <span title="Analytics version">v{version}</span>}
            <DatasetSwitch />
            <DataSourceBadge />
          </div>
        </div>
      </header>
      <div className="border-b border-warn/40 bg-warn/10">
        <p className="mx-auto max-w-7xl px-4 py-2 text-xs leading-relaxed text-ink">
          <span className="font-semibold uppercase tracking-wider text-warn">
            Demo data: SYNTHETIC
          </span>{" "}
          - fictional teams, fictional players, champions named &quot;Champion NN&quot;. No
          third-party match data is bundled or served here. The backtest in the docs was run on
          Oracle&apos;s Elixir pro data, which you download yourself and import with one command; the
          measured figures are not published, the doc gives the method and the commands (
          <a
            className="underline decoration-dotted underline-offset-2 hover:text-cyan"
            href="https://github.com/ahmedalsharqwi2-gif/draftdna-submission/blob/main/docs/BACKTEST.md"
            target="_blank"
            rel="noreferrer"
          >
            docs/BACKTEST.md
          </a>
          ). GRID hackathon data was analysed locally under its hackathon licence; it is not in
          this build, and no number here is derived from it.
        </p>
      </div>
      <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <Outlet key={datasetKind} />
      </main>
      <footer className="border-t border-edge py-4">
        <p className="mx-auto max-w-7xl px-4 text-xs text-ink-faint">
          DraftDNA is an independent hackathon project. Not affiliated with or endorsed by
          Cloud9, JetBrains or Riot Games. Recommendations are heuristics, not probabilities.
        </p>
        <p className="mx-auto mt-1 max-w-7xl px-4 text-xs text-ink-faint">
          DraftDNA isn't endorsed by Riot Games and doesn't reflect the views or opinions of
          Riot Games or anyone officially involved in producing or managing Riot Games
          properties. Riot Games, and all associated properties are trademarks or registered
          trademarks of Riot Games, Inc.
        </p>
      </footer>
    </div>
  );
}
