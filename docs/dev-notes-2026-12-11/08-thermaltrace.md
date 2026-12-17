# ThermalTrace — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/ThermalTrace, private.
State: complete project pushed to main at `f13e729`, read back verified.

## What was built

- A temperature record tool in Python, standard library only.
- Commands: `info`, `record`, `summary`, `compare`.
- On Linux it reads `/proc` and `/sys`.

## Traps

- The standard library cannot read Windows or macOS temperatures.
- A value the OS does not expose stays empty.
- Never invent a value to fill a gap.
- An empty field is honest.
- A fake number is a lie that looks like data.

## Next time

- Report only what the OS gives.
- Name the limit in the output, not only in the docs.
