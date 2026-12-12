import { engineCheckPick, enginePrep, engineRecommend, precomputedRecommend, type PickCheck } from "../api/engine";
import { precomputedRealRecs } from "../api/precomputedReal";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useAppData } from "../api/AppDataContext";
import { ApiError, endpoints } from "../api/client";
import type { CoachDecision, DraftRecommendation, DraftSession } from "@draftdna/contracts";
import { commit, emptyHistory, redo as redoH, undo as undoH, type History } from "../lib/history";
import { DataTag, Empty, Notice, Panel, btnGhost, btnPrimary } from "../components/ui";
import { WinprobPanel } from "../components/WinprobPanel";

const DECISION_LABELS = { accepted: "Accept", rejected: "Reject", modified: "Modify" } as const;

/** The prep payload the Python engine returns: the opponent's own record, their picks and bans,
 *  and a prep index per champion with the shipped champion score carried as a tie-break. */
type PrepSignal = {
  champion_id: string;
  score: number;
  components: Record<string, number>;
  notes: string[];
  evidence_ids: string[];
  tie_break_score: number | null;
};
type PrepPayload = {
  opponent_team_id: string;
  opponent_name: string | null;
  opponent: { games: number; wins: number; win_rate: number | null; state: string };
  pick_counts: Record<string, number>;
  ban_counts: Record<string, number>;
  signals: PrepSignal[];
  tie_break: Record<string, number | null>;
  caveats: string[];
};

function scorePct(score: number): number {
  return Math.min(100, Math.max(0, score > 1 ? score : score * 100));
}

/**
 * Draft Lab. Uses the live draft API (POST/PUT /draft/sessions, GET
 * recommendations, POST/GET decisions). When the API is offline the session
 * is local and recommendations come from a client-side mock that mirrors the
 * API's labelled mock adapter - always flagged as MOCK, never as analysis.
 */
function EngineWarming({ startedAt, onRetry }: { startedAt: number; onRetry: () => void }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);
  const secs = Math.max(0, Math.round((now - startedAt) / 1000));
  return (
    <div role="status" aria-live="polite" className="space-y-2">
      <p className="text-sm text-ink">
        Starting the in-browser engine: the Python runtime plus the real dataset are built on your
        machine the first time. That takes about a minute on a cold visit; later visits are quick.
      </p>
      <p className="text-xs text-ink-faint">
        Working for {secs}s. Nothing here is a placeholder value: recommendations appear when the
        engine finishes.
      </p>
      <div className="h-2 w-full max-w-xs overflow-hidden rounded bg-edge/50">
        <div className="h-full w-1/3 animate-pulse rounded bg-cyan/70" />
      </div>
      {secs > 45 && (
        <button onClick={onRetry} className={`${btnGhost} tap-target px-3 py-1 text-xs`}>
          Restart the engine
        </button>
      )}
    </div>
  );
}

export function DraftLab() {
  const { status, bundle, datasetKind } = useAppData();
  const live = status === "live";
  const label = (bundle?.meta.label ?? "LOADING").toUpperCase();

  const series = bundle?.series ?? [];
  const champions = useMemo(
    () =>
      [...(bundle?.champions ?? [])].sort((a, b) =>
        a.name.localeCompare(b.name, undefined, { numeric: true }),
      ),
    [bundle],
  );
  const teamName = useCallback(
    (id: string) => bundle?.teams.find((t) => t.team_id === id)?.name ?? id,
    [bundle],
  );

  /** One series label, shared by the option list and the closed control's title.
   *  Neither GRID nor Oracle's Elixir publishes a series format: there best_of is
   *  the number of recorded games (a lower bound), so never print "Bo" for those
   *  datasets. Only the synthetic generator knows a real format. */
  /** Caveat text split so the counter-pick component can be shown on its own line. */
  const counterLines = (caveats: string[] | undefined) =>
    (caveats ?? []).filter((c) => c.startsWith("Counter:")).map((c) => c.replace(/^Counter:\s*/, ""));
  // The pre-match window sentence is the same for every row, so it is shown once above the list
  // instead of repeated under each champion.
  const historyLine = (caveats: string[] | undefined) =>
    (caveats ?? []).find((c) => c.startsWith("History window:"));
  const otherCaveats = (caveats: string[] | undefined) =>
    (caveats ?? []).filter((c) => !c.startsWith("Counter:") && !c.startsWith("History window:"));

  const seriesLabel = (s: { series_id: string; team_a_id: string; team_b_id: string; best_of: number; fearless?: boolean }) =>
    `${s.series_id}: ${teamName(s.team_a_id)} vs ${teamName(s.team_b_id)} ` +
    (datasetKind === "synthetic"
      ? `(Bo${s.best_of}${s.fearless ? ", fearless" : ""})`
      : `(${s.best_of} game${s.best_of === 1 ? "" : "s"} recorded${s.fearless ? ", fearless" : ""})`);

  const [seriesId, setSeriesId] = useState("");
  const [seriesQuery, setSeriesQuery] = useState("");
  const [recsStartedAt, setRecsStartedAt] = useState(0);
  const [fearless, setFearless] = useState(true);
  const [session, setSession] = useState<DraftSession | null>(null);
  const [localOnly, setLocalOnly] = useState(false);
  const [hist, setHist] = useState<History>(emptyHistory());
  const used = hist.present;
  const setUsed = (f: (u: string[]) => string[]) => setHist((h) => commit(h, f(h.present)));
  const [action, setAction] = useState<"pick" | "ban">("pick");
  const [k, setK] = useState(5);
  const [recs, setRecs] = useState<DraftRecommendation[] | null>(null);
  const [decisions, setDecisions] = useState<CoachDecision[]>([]);
  const [rationale, setRationale] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [tryId, setTryId] = useState("");
  const [check, setCheck] = useState<PickCheck | null>(null);
  const [checkErr, setCheckErr] = useState<string | null>(null);
  const [engineState, setEngineState] = useState<"idle" | "loading" | "in-browser" | "precomputed" | "precomputed-real" | "mock">("idle");
  const [engineNote, setEngineNote] = useState<"starting" | "failed" | null>(null);

  const selectedSeries = series.find((s) => s.series_id === (seriesId || series[0]?.series_id));

  async function createSession() {
    if (!selectedSeries) return;
    setBusy(true);
    setError(null);
    setRecs(null);
    setDecisions([]);
    setHist(emptyHistory());
    try {
      if (live) {
        const s = await endpoints.createSession(selectedSeries.series_id, fearless);
        setSession(s);
        setLocalOnly(false);
      } else {
        throw new ApiError("offline");
      }
    } catch {
      // Labelled offline fallback: local session, mock recommender below.
      const localId = `local-${Math.random().toString(36).slice(2, 10)}`;
      setSession({ session_id: localId, series_id: selectedSeries.series_id, fearless, used_champions: [] });
      setLocalOnly(true);
      loadRecs(localId, true, [], selectedSeries.series_id).catch((e) =>
        setError(e instanceof Error ? e.message : String(e)),
      );
    } finally {
      setBusy(false);
    }
  }

  function toggleChampion(cid: string) {
    setUsed((u) => (u.includes(cid) ? u.filter((c) => c !== cid) : [...u, cid]));
  }

  async function tryPick() {
    if (!session || !tryId) return;
    setCheck(null);
    setCheckErr(null);
    try {
      const r = localOnly
        ? await engineCheckPick({ sessionId: session.session_id, seriesId: session.series_id, fearless, used, championId: tryId, kind: datasetKind })
        : await endpoints.checkPick(session.session_id, tryId, used);
      setCheck(r);
    } catch (e) {
      setCheckErr(e instanceof Error ? e.message : String(e));
    }
  }

  async function stepHistory(dir: "undo" | "redo") {
    const nh = dir === "undo" ? undoH(hist) : redoH(hist);
    if (nh === hist) return;
    setHist(nh);
    await saveUsed(nh.present);
  }

  async function saveUsed(list: string[] = used) {
    if (!session) return;
    setBusy(true);
    setError(null);
    try {
      if (!localOnly) {
        const s = await endpoints.updateSession(session.session_id, list);
        setSession(s);
      } else {
        setSession({ ...session, used_champions: list });
      }
      await loadRecs(session.session_id, localOnly, list, session.series_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  const loadRecs = useCallback(
    async (sid: string, isLocal: boolean, usedList: string[], seriesIdArg: string) => {
      if (isLocal) {
        // First paint: a precomputed snapshot of the REAL slice renders immediately, so a
        // cold visitor never waits on the Python runtime. The engine then takes over.
        const snapshot = await precomputedRealRecs({
          kind: datasetKind, seriesId: seriesIdArg, fearless, used: usedList, action, k,
        }).catch(() => null);
        const snapshotShown = !!(snapshot && snapshot.length);
        if (snapshotShown) {
          setEngineState("precomputed-real");
          setEngineNote("starting");
          setRecs(snapshot!);
        } else {
          setEngineState("loading");
          setRecsStartedAt(Date.now());
        }
        // Preferred offline path: the real Python engine in the browser (Pyodide).
        try {
          const r = await engineRecommend({
            sessionId: sid, seriesId: seriesIdArg,
            fearless, used: usedList, action, k, kind: datasetKind,
          });
          setEngineState("in-browser");
          setEngineNote(null);
          setRecs(r);
          return;
        } catch {
          if (snapshotShown) {
            // The snapshot stays on screen; it is labelled, and the panel says the engine failed.
            setEngineNote("failed");
            return;
          }
          try {
            if (datasetKind === "real") throw new Error("precomputed states cover the synthetic dataset only");
            const r = await precomputedRecommend(seriesIdArg, fearless, usedList, k);
            setEngineState("precomputed");
            setRecs(r as DraftRecommendation[]);
            return;
          } catch {
            setEngineState("mock");
          }
        }
        // Last resort: labelled MOCK, mirror of apps/api/adapters.py::_mock_recommend.
        const out: DraftRecommendation[] = [];
        for (const c of champions) {
          if (fearless && usedList.includes(c.champion_id)) continue;
          out.push({
            session_id: sid,
            champion_id: c.champion_id,
            action,
            score: +(1 / (1 + out.length)).toFixed(3),
            evidence_ids: [],
            caveats: ["MOCK recommendation (offline fallback): draft engine unreachable; not real analysis"],
            is_heuristic_not_probability: true,
          });
          if (out.length >= k) break;
        }
        setRecs(out);
        return;
      }
      const r = await endpoints.recommendations(sid, action, k);
      setRecs(r);
    },
    [action, champions, fearless, k, datasetKind],
  );

  const [prep, setPrep] = useState<PrepPayload | null>(null);

  useEffect(() => {
    const s = session;
    if (!s) {
      setPrep(null);
      return;
    }
    let alive = true;
    enginePrep({
      sessionId: s.session_id,
      seriesId: s.series_id,
      fearless: s.fearless ?? fearless,
      used: s.used_champions ?? used,
      k: 5,
      kind: datasetKind,
    })
      .then((p) => {
        if (alive) setPrep(p as PrepPayload);
      })
      .catch(() => {
        if (alive) setPrep(null);
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session, datasetKind, used, fearless]);

  useEffect(() => {
    if (!session) return;
    setRecs(null);
    loadRecs(session.session_id, localOnly, session.used_champions ?? used, session.series_id).catch((e) =>
      setError(e instanceof Error ? e.message : String(e)),
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [action, k]);

  // A session belongs to exactly one series. Changing the series selector used to
  // leave the previous session, its used champions and its recommendations on
  // screen under the new series heading - the panel then named one opponent while
  // showing another one's rows. Restart on the new series instead, through the
  // same path the button uses, so the two can never disagree.
  const selectedSeriesId = selectedSeries?.series_id ?? "";
  useEffect(() => {
    if (!session || !selectedSeriesId) return;
    if (session.series_id === selectedSeriesId) return;
    createSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedSeriesId]);

  async function record(decision: "accepted" | "rejected" | "modified", rec?: DraftRecommendation) {
    if (!session || !rationale.trim()) {
      setError("Add a short rationale before recording a decision.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const body = {
        decision,
        rationale: rationale.trim(),
        recommendation_ref: rec ? `${rec.action}:${rec.champion_id}` : null,
      };
      if (!localOnly) {
        await endpoints.recordDecision(session.session_id, body);
        const ds = await endpoints.decisions(session.session_id);
        setDecisions(ds);
      } else {
        setDecisions((d) => [
          ...d,
          {
            decision_id: `local-${d.length + 1}`,
            session_id: session.session_id,
            ...body,
          },
        ]);
      }
      setRationale("");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  const filteredChampions = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return champions;
    return champions.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.champion_id.toLowerCase().includes(q) ||
        c.roles.some((r) => r.includes(q)) ||
        c.tags.some((t) => t.includes(q)),
    );
  }, [champions, search]);

  const champName = (id: string) => champions.find((c) => c.champion_id === id)?.name ?? id;

  const filteredSeries = useMemo(() => {
    const q = seriesQuery.trim().toLowerCase();
    const base = q ? series.filter((s) => seriesLabel(s).toLowerCase().includes(q)) : series;
    const current = series.find((s) => s.series_id === (seriesId || series[0]?.series_id));
    if (current && !base.some((s) => s.series_id === current.series_id)) return [current, ...base];
    return base;
  }, [series, seriesQuery, seriesId]);

  if (!bundle) {
    return (
      <Panel title="Loading the draft engine" subtitle="First visit only: the bundle and the 2014-2026 data slice download once.">
        <p className="text-sm text-ink-mute" role="status" aria-live="polite">
          Fetching the engine bundle and the Oracle&apos;s Elixir slice. Panels below fill in when the data is
          ready; nothing shows a placeholder value that could be mistaken for a result.
        </p>
        <div className="mt-4 space-y-2" aria-hidden="true">
          <div className="h-3 w-2/3 animate-pulse rounded bg-edge/60" />
          <div className="h-3 w-1/2 animate-pulse rounded bg-edge/60" />
          <div className="h-3 w-3/5 animate-pulse rounded bg-edge/60" />
        </div>
      </Panel>
    );
  }

  return (
    <div className="space-y-6">
      {datasetKind === "real" && (
        <Notice kind="info">
          Draft Lab on the REAL Oracle&apos;s Elixir 2014-2026 slice. Honest limits of this data:
          Oracle&apos;s Elixir records each team&apos;s own ban and pick order but not the interleaved
          global order, so the standard competitive sequence is assumed here and on the Evidence page;
          real champions carry role data but no style tags, so the tag-synergy
          component stays neutral. Recommendations also score the opponent&apos;s own recorded record
          against each champion; this slice is a Cloud9 game log, so an opponent&apos;s counter-pick
          record is their recorded games against C9, and every row prints the exact count it used.
          Scores remain evidence-linked heuristics on recorded history,
          never win probabilities.
        </Notice>
      )}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Draft Lab</h1>
          <p className="mt-1 text-sm text-ink-mute">
            Fearless draft planning with evidence-linked recommendations. Heuristics, not
            probabilities.
          </p>
        </div>
        <DataTag label={label} extra={live ? "live API" : "static demo"} />
      </div>

      {!live && (
        <Notice kind={engineState === "precomputed" || engineState === "mock" || engineState === "precomputed-real" ? "warn" : "info"}>
          {engineState === "in-browser"
            ? `Static demo build: recommendations come from the real Python draft engine running in your browser (Pyodide) on ${datasetKind === "real" ? "the REAL Oracle's Elixir 2014-2026 slice" : "SYNTHETIC data"}. Sessions are local.`
            : engineState === "precomputed-real"
              ? `Static demo build: showing a PRECOMPUTED SNAPSHOT of the REAL Oracle's Elixir slice - the repo's own engine output for this series and ruleset, computed offline. ${
                  engineNote === "failed"
                    ? "The in-browser engine did not start; this snapshot stays on screen."
                    : "The in-browser engine is starting in the background; when it is ready it takes over and this line changes."
                }`
            : engineState === "precomputed"
              ? "Static demo build: the in-browser engine could not load. Showing PRECOMPUTED output of the real engine for recorded game states (not live)."
            : engineState === "loading"
              ? `Static demo build: loading the in-browser draft engine (${datasetKind === "real" ? "about 15 MB on first load" : "about 7 MB"}, a few seconds)...`
              : engineState === "mock"
                ? "Static demo build: the in-browser engine could not load. Recommendations are a labelled MOCK fallback, not draft analysis."
                : "Static demo build: sessions are local; recommendations will use the in-browser draft engine."}
        </Notice>
      )}
      {error && <Notice kind="danger">{error}</Notice>}

      <Panel title="1 · Session" subtitle="Pick a series and ruleset, then create a draft session.">
        <div className="flex flex-wrap items-end gap-4">
          <div className="w-full min-w-0 sm:w-auto">
            <label htmlFor="series-select" className="mb-1 block text-xs font-medium uppercase tracking-wide text-ink-mute">
              Series
            </label>
            <input
              type="search"
              value={seriesQuery}
              onChange={(e) => setSeriesQuery(e.target.value)}
              placeholder="Filter series (team, event, date)"
              aria-label="Filter series"
              className="mb-2 w-full max-w-full rounded-lg border border-edge bg-bg px-3 py-1.5 text-sm sm:w-64"
            />
            <p className="mb-1 text-xs text-ink-faint">
              {filteredSeries.length} of {series.length} series
            </p>
            <select
              id="series-select"
              value={seriesId || series[0]?.series_id || ""}
              onChange={(e) => setSeriesId(e.target.value)}
              title={selectedSeries ? seriesLabel(selectedSeries) : undefined}
              className="w-full max-w-full truncate rounded-lg border border-edge bg-bg px-3 py-1.5 text-sm sm:w-auto"
            >
              {filteredSeries.map((s) => (
                <option key={s.series_id} value={s.series_id}>
                  {seriesLabel(s)}
                </option>
              ))}
            </select>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={fearless}
              onChange={(e) => setFearless(e.target.checked)}
              className="h-4 w-4 rounded border-edge bg-bg accent-cyan"
            />
            Fearless ruleset (used champions locked for the series)
          </label>
          <button onClick={createSession} disabled={busy || !selectedSeries} className={btnPrimary}>
            {session ? "Restart session" : "Create session"}
          </button>
          {session && (
            <p className="text-sm text-ink-mute" role="status">
              Session <span className="font-mono text-cyan-dim">{session.session_id}</span>
              {localOnly && (
                <span className="ml-2 rounded border border-warn/50 bg-warn/10 px-1.5 py-0.5 text-[10px] font-bold uppercase text-warn">
                  {engineState === "in-browser" ? "local session, in-browser engine" : "local mock"}
                </span>
              )}
            </p>
          )}
        </div>
      </Panel>

      <WinprobPanel
        teamAName={teamName(selectedSeries?.team_a_id ?? "")}
        teamBName={teamName(selectedSeries?.team_b_id ?? "")}
        label={label}
      />

      {session && (
        <>
          <Panel
            title="2 · Used champions"
            subtitle={
              session.fearless
                ? "Champions already picked this series - locked out by Fearless rules."
                : "Champions already picked or banned in this draft."
            }
          >
            <div className="mb-3 flex flex-wrap items-center gap-3">
              <label htmlFor="champ-search" className="sr-only">
                Search champions
              </label>
              <input
                id="champ-search"
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by name, role or tag"
                className="w-64 rounded-lg border border-edge bg-bg px-3 py-1.5 text-sm placeholder:text-ink-faint"
              />
              <span className="text-sm text-ink-mute" role="status">
                {used.length} used
              </span>
              <button onClick={() => saveUsed()} disabled={busy} className={btnGhost}>
                Save used champions
              </button>
              <button onClick={() => stepHistory("undo")} disabled={busy || hist.past.length === 0} className={btnGhost}>
                Undo
              </button>
              <button onClick={() => stepHistory("redo")} disabled={busy || hist.future.length === 0} className={btnGhost}>
                Redo
              </button>
            </div>
            <div className="grid max-h-64 grid-cols-2 gap-1.5 overflow-y-auto sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
              {filteredChampions.map((c) => {
                const isUsed = used.includes(c.champion_id);
                return (
                  <button
                    key={c.champion_id}
                    onClick={() => toggleChampion(c.champion_id)}
                    aria-pressed={isUsed}
                    title={`${c.name} · ${c.roles.join(", ")} · ${c.tags.join(", ")}`}
                    className={`rounded-lg border px-2 py-1.5 text-left text-xs transition-colors ${
                      isUsed
                        ? "border-violet/60 bg-violet/15 text-violet-dim"
                        : "border-edge bg-bg/60 text-ink-mute hover:border-cyan/50 hover:text-ink"
                    }`}
                  >
                    <span className="block font-medium">{c.name}</span>
                    <span className="text-[10px] uppercase tracking-wide opacity-90">
                      {c.roles.join("/")}
                    </span>
                  </button>
                );
              })}
            </div>
          </Panel>

          <Panel
            title="Try a pick"
            subtitle="Asks the draft engine whether a pick is legal under the series rules. A blocked pick returns the reason and legal alternatives."
          >
            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="try-champion" className="text-sm font-medium text-ink-mute">Champion</label>
              <select id="try-champion" value={tryId} onChange={(e) => { setTryId(e.target.value); setCheck(null); }}
                className="rounded-lg border border-edge bg-panel px-3 py-1.5 text-sm text-ink">
                <option value="">Select a champion</option>
                {filteredChampions.map((c) => (
                  <option key={c.champion_id} value={c.champion_id}>{c.name}{used.includes(c.champion_id) ? " - used" : ""}</option>
                ))}
              </select>
              <button onClick={tryPick} disabled={!tryId} className={btnGhost}>Check pick</button>
            </div>
            <div role="status" className="mt-3 text-sm">
              {checkErr && <Notice kind="danger">{checkErr}</Notice>}
              {check && (check.allowed ? (
                <p>{champName(check.champion_id)}: legal pick under the current rules.</p>
              ) : (
                <div className="space-y-1">
                  <p className="font-medium text-warn">{champName(check.champion_id)}: pick rejected ({check.reason}).</p>
                  <p className="text-ink-mute">{check.rule}</p>
                  <p className="text-ink-mute">
                    Legal alternatives (heuristic scores, not probabilities):{" "}
                    {check.alternatives.map((a) => `${champName(a.champion_id)} ${a.score.toFixed(1)}`).join(", ") || "none"}
                  </p>
                </div>
              ))}
            </div>
          </Panel>

          <Panel
            title="Opponent prep - the headline"
            subtitle="What this opponent actually does: their record, what they pick, what they ban, and how they have fared when each candidate was picked against them. Every rate is printed with the number of recorded games behind it. The champion score appears here only as a tie-break."
          >
            {prep === null ? (
              <p className="text-xs text-ink-faint">
                Reading the opponent&apos;s recorded drafts from the same engine that produces the picks below.
              </p>
            ) : (
              <div className="space-y-3">
                <div className="grid gap-3 md:grid-cols-3">
                  <div className="rounded-lg border border-edge bg-bg/60 px-3 py-2">
                    <p className="text-[10px] uppercase tracking-wide text-ink-faint">Opponent</p>
                    <p className="font-medium">{prep.opponent_name ?? prep.opponent_team_id}</p>
                    <p className="text-xs text-ink-mute">
                      {prep.opponent.games
                        ? `${prep.opponent.wins}-${prep.opponent.games - prep.opponent.wins} in ${prep.opponent.games} recorded games (${(100 * (prep.opponent.win_rate ?? 0)).toFixed(1)}%)`
                        : "no recorded games in this dataset"}
                    </p>
                  </div>
                  <div className="rounded-lg border border-edge bg-bg/60 px-3 py-2">
                    <p className="text-[10px] uppercase tracking-wide text-ink-faint">They pick</p>
                    <p className="text-xs text-ink-mute">
                      {Object.entries(prep.pick_counts).length
                        ? Object.entries(prep.pick_counts)
                            .slice(0, 4)
                            .map(([cid, n]) => `${champName(cid)} x${n}`)
                            .join(" · ")
                        : "nothing recorded"}
                    </p>
                  </div>
                  <div className="rounded-lg border border-edge bg-bg/60 px-3 py-2">
                    <p className="text-[10px] uppercase tracking-wide text-ink-faint">They ban</p>
                    <p className="text-xs text-ink-mute">
                      {Object.entries(prep.ban_counts).length
                        ? Object.entries(prep.ban_counts)
                            .slice(0, 4)
                            .map(([cid, n]) => `${champName(cid)} x${n}`)
                            .join(" · ")
                        : "nothing recorded"}
                    </p>
                  </div>
                </div>
                {prep.signals.length === 0 ? (
                  <Empty>No legal champion carries an opponent record in this state.</Empty>
                ) : (
                  <ol className="space-y-2">
                    {prep.signals.map((sig, i) => (
                      <li key={`${sig.champion_id}-${i}`} className="rounded-lg border border-edge bg-bg/60 px-3 py-2">
                        <div className="flex flex-wrap items-baseline gap-3">
                          <span className="w-6 text-center font-mono text-sm text-ink-faint">{i + 1}</span>
                          <span className="min-w-32 font-medium">{champName(sig.champion_id)}</span>
                          <span className="font-mono text-sm tabular-nums text-cyan-dim">
                            prep {sig.score.toFixed(1)}
                          </span>
                          {sig.tie_break_score !== null && (
                            <span className="rounded border border-edge px-1.5 py-0.5 text-[10px] uppercase tracking-wider text-ink-faint">
                              champion score {sig.tie_break_score.toFixed(1)} · tie-break
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-xs text-ink-mute">{sig.notes[0]}</p>
                      </li>
                    ))}
                  </ol>
                )}
                <p className="text-xs text-ink-faint">{prep.caveats.join(" ")}</p>
              </div>
            )}
          </Panel>

          <Panel
            title="Champion picks - tie-break"
            subtitle={`Every recommendation is a heuristic index with caveats and evidence links - never a win probability. Scores include the opposing team's own recorded record against each champion. Draft for ${
              session ? (series.find((x) => x.series_id === session.series_id) ? seriesLabel(series.find((x) => x.series_id === session.series_id)!) : session.series_id) : "no session yet"
            }.`}
            actions={
              <div className="flex items-center gap-2">
                <div role="group" aria-label="Recommendation action" className="flex rounded-lg border border-edge">
                  {(["pick", "ban"] as const).map((a) => (
                    <button
                      key={a}
                      onClick={() => setAction(a)}
                      aria-pressed={action === a}
                      className={`tap-target px-3 py-1 text-sm capitalize ${
                        action === a ? "bg-cyan/15 text-cyan-dim" : "text-ink-mute hover:text-ink"
                      }`}
                    >
                      {a}
                    </button>
                  ))}
                </div>
                <label className="flex items-center gap-1.5 text-xs text-ink-mute">
                  top
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={k}
                    onChange={(e) => setK(Math.min(20, Math.max(1, +e.target.value || 1)))}
                    className="w-14 rounded-lg border border-edge bg-bg px-2 py-1 text-sm"
                    aria-label="Number of recommendations"
                  />
                </label>
              </div>
            }
          >
            <p className="mb-2 text-xs text-ink-faint">
              Source:{" "}
              {engineState === "in-browser"
                ? "in-browser Python engine (Pyodide), computed just now"
                : engineState === "precomputed-real"
                  ? `precomputed snapshot of the REAL slice${engineNote === "failed" ? " (engine unavailable)" : ", engine still starting"}`
                  : engineState === "precomputed"
                    ? "precomputed output of the real engine (synthetic dataset)"
                    : engineState === "mock"
                      ? "MOCK fallback, not analysis"
                      : "waiting for the engine"}
            </p>
            {recs && recs.length > 0 && historyLine(recs[0].caveats) && (
              <p className="mb-2 rounded-lg border border-edge bg-bg/40 px-3 py-2 text-xs text-ink-mute">
                {historyLine(recs[0].caveats)}
              </p>
            )}
            {recs === null ? (
              <EngineWarming startedAt={recsStartedAt || Date.now()} onRetry={() => void createSession()} />
            ) : recs.length === 0 ? (
              <Empty>No available champions under this ruleset.</Empty>
            ) : (
              <ol className="space-y-2">
                {recs.map((r, i) => {
                  const champ = champions.find((c) => c.champion_id === r.champion_id);
                  return (
                    <li
                      key={`${r.champion_id}-${i}`}
                      className="rounded-lg border border-edge bg-bg/60 px-3 py-2"
                    >
                      <div className="flex flex-wrap items-center gap-3">
                        <span className="w-6 text-center font-mono text-sm text-ink-faint">
                          {i + 1}
                        </span>
                        <div className="min-w-32">
                          <p className="font-medium">{champ?.name ?? r.champion_id}</p>
                          <p className="text-[10px] uppercase tracking-wide text-ink-faint">
                            {champ?.roles.join("/")}
                          </p>
                        </div>
                        <div className="flex-1">
                          {/* Engine scores on a 0-100 scale; the labelled mock uses 0-1. */}
                          <div
                            className="h-2 rounded-full bg-edge"
                            role="meter"
                            aria-valuemin={0}
                            aria-valuemax={100}
                            aria-valuenow={scorePct(r.score)}
                            aria-label={`Heuristic score ${r.score.toFixed(1)}`}
                          >
                            <div
                              className="h-2 rounded-full bg-cyan"
                              style={{ width: `${scorePct(r.score)}%` }}
                            />
                          </div>
                        </div>
                        <span className="font-mono text-sm tabular-nums text-cyan-dim">
                          {r.score.toFixed(1)}
                        </span>
                        {r.is_heuristic_not_probability !== false && (
                          <span className="rounded border border-violet/50 bg-violet/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-violet-dim">
                            heuristic, not probability
                          </span>
                        )}
                        <div className="flex gap-1">
                          {(["accepted", "rejected", "modified"] as const).map((d) => (
                            <button
                              key={d}
                              onClick={() => record(d, r)}
                              disabled={busy}
                              className={`tap-target ${btnGhost} px-2 py-1 text-xs`}
                            >
                              {DECISION_LABELS[d]}
                            </button>
                          ))}
                        </div>
                      </div>
                      {/* The counter-pick component gets its own line, with the count and its
                          denominator, so a reader sees why a pick sits where it does without
                          opening anything. Display only: the weights are unchanged. */}
                      {counterLines(r.caveats).length > 0 && (
                        <p className="ml-9 mt-1 text-xs text-ink-mute">
                          <span className="font-semibold uppercase tracking-wider text-ink-faint">
                            Counter-pick
                          </span>{" "}
                          {counterLines(r.caveats).join(" ")}
                        </p>
                      )}
                      {otherCaveats(r.caveats).length > 0 && (
                        <ul className="ml-9 mt-1.5 list-disc space-y-0.5 pl-4 text-xs text-warn">
                          {otherCaveats(r.caveats).map((c, ci) => (
                            <li key={ci}>{c}</li>
                          ))}
                        </ul>
                      )}
                      {r.evidence_ids.length > 0 && (
                        <p className="ml-9 mt-1 text-xs text-ink-faint">
                          evidence: {r.evidence_ids.slice(0, 3).join(", ")}
                          {r.evidence_ids.length > 3 && ` +${r.evidence_ids.length - 3} more`}
                        </p>
                      )}
                    </li>
                  );
                })}
              </ol>
            )}
            <div className="mt-4">
              <label htmlFor="rationale" className="mb-1 block text-xs font-medium uppercase tracking-wide text-ink-mute">
                Coach rationale (required to record a decision)
              </label>
              <textarea
                id="rationale"
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
                rows={2}
                placeholder="Why this call? Recorded with the decision."
                className="w-full rounded-lg border border-edge bg-bg px-3 py-2 text-sm placeholder:text-ink-faint"
              />
            </div>
          </Panel>

          <Panel title="4 · Decision log" subtitle="Coach decisions recorded against this session.">
            {decisions.length === 0 ? (
              <Empty>No decisions recorded yet.</Empty>
            ) : (
              <ul className="space-y-2">
                {decisions.map((d) => (
                  <li key={d.decision_id} className="rounded-lg border border-edge bg-bg/60 px-3 py-2 text-sm">
                    <span
                      className={`mr-2 inline-block rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                        d.decision === "accepted"
                          ? "bg-ok/15 text-ok"
                          : d.decision === "rejected"
                            ? "bg-danger/15 text-danger"
                            : "bg-warn/15 text-warn"
                      }`}
                    >
                      {d.decision}
                    </span>
                    {d.recommendation_ref && (
                      <span className="mr-2 font-mono text-xs text-cyan-dim">{d.recommendation_ref}</span>
                    )}
                    {d.rationale}
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </>
      )}
    </div>
  );
}
