# Workflow settings: exact syntax (PR 2, commit a362b51)

- Chat edit: `wfctl.py set <file> <NODE> <key> <json value> --from <json value you saw with show> [--by chat] [--note ...]`
  - No `--from`: refused (exit 2) unless `--force`, which is only for when the person asked to overwrite.
  - Stale `--from`: refused, "conflict: the value changed since this edit was made" (exit 2).
  - Success: stderr prints `replaced NODE.key: old -> new (now vN)`. The JSON output carries `changes_writes`: a `set` of a `changes` doc with `state: applied`, `via: "chat"`, `version`, `from`, `to`. Send it to the board.
- Board changes: `wfctl.py apply <file> <changes.json> > out.json`, then `wfctl.py changes-writes out.json --by <agent>` prints `update` writes per change: `{state: applied, version, applied_at, applied_by}` or `{state: rejected, reason, rejected_at}`. Add `if_version` from the change docs you read. Then `wfctl.py board <file>` (mirror), run, `wfctl.py post-run <summary>`.
- NaN, Infinity and -Infinity are refused; the CLI never parses them as numbers.
- Live rule on the board: Live only if (1) the newest run of that system reports config version >= the change's, (2) no later applied change (board or chat) touched the same node and key, otherwise "Superseded by vN", and (3) the mirrored node config, once at or past that version, still holds the change's value, otherwise "Not in force".
- A system's id on the board must equal the `workflow` field in its file; the Changes sheet warns when a config key matches no system.
