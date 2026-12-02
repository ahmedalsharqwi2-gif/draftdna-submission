// Run: node --experimental-strip-types src/lib/history.test.mjs
import assert from "node:assert/strict";
import { emptyHistory, commit, undo, redo } from "./history.ts";
let h = emptyHistory();
h = commit(h, ["a"]); h = commit(h, ["a", "b"]); h = commit(h, ["a", "b", "c"]);
assert.deepEqual(h.present, ["a", "b", "c"]);
h = undo(h); assert.deepEqual(h.present, ["a", "b"]);
h = undo(h); assert.deepEqual(h.present, ["a"]);
h = redo(h); assert.deepEqual(h.present, ["a", "b"]);
h = commit(h, ["a", "x"]); assert.equal(h.future.length, 0, "new edit clears redo");
assert.equal(commit(h, ["a", "x"]), h, "no-op commit keeps history");
let e = emptyHistory(); assert.equal(undo(e), e); assert.equal(redo(e), e);
e = commit(e, ["z"]); e = undo(e); assert.deepEqual(e.present, []);
console.log("history: 6 checks ok");
