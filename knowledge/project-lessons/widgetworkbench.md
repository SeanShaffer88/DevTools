# WidgetWorkbench lessons

Reusable lessons only. Date: 2026-12-13.
The project record lives in ProjectHandbook: `projects/WidgetWorkbench.md`.
That file covers what changed in the project. This file covers method that applies to other projects.

## Check embedded web logic against the Python source of truth

Problem: a single-file HTML editor holds a second copy of the cost and check rules.
The copies drift. The editor gave different memory numbers from the command line.
It also had no check logic at all.

Method:

1. Keep all pure editor logic in one marked block in the template.
   Use start and end comment markers. Keep DOM code outside the block.
2. In tests, extract the block from the built HTML.
3. Run the block under Node with a small driver.
   The driver reads one JSON definition on stdin. It prints cost and check results as JSON.
4. Run the same definitions through the Python code.
5. Compare the full results. Compare numbers, classes, issue codes, messages, and widget labels.
6. Use hard cases in the fixture set: empty set, static widgets, fast updates, Unicode text, custom options, duplicate ids, bad colors, off-grid widgets, and overlap.

Trap: byte counts must match too.
The Python cost method uses the JSON text length for the definition size.
The JavaScript copy must write JSON the same way: same separators, same key order, and the same `\uXXXX` escapes for non-ASCII text.
A compact `JSON.stringify` gives a shorter text. The memory share then differs.

Trap: pair records by position, not by id.
Ids can repeat in a bad set. A lookup by id gives the first match to every record.
Pair by index when the source list and the result list have the same order.

Trap: mirror type rules exactly.
A value check in one copy must match the other copy.
Examples: a whole-number check must reject booleans. A bad update time must give the same cost in both copies. The checker flags the value in both copies.

## Loader shape errors

A loader that calls `.get` on a field must check the field type first.
A bad shape raised an uncaught `AttributeError` and showed a traceback.
Raise a `ValueError` with a clear message instead. Name the widget or its position in the message.
The command line can then print one clean error line.
