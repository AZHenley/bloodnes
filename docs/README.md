# Bloodnes guides

[Back to Bloodnes](../README.md) · [Build and play](../README.md#build-and-play)

Run the commands in these guides from the repository root.

## Play and record

- [WebAssembly and browser player](web.md) covers running locally, controlling a game from JavaScript and [Chrome benchmarks](web.md#speed).
- [Player guide](playing.md) covers the [game library](playing.md#game-library), controls, saves, accessories and headless replay.
- [Recordings](playing.md#recordings) explains how to replay both controllers and export MP4 video with audio.
- [Hardware support](hardware.md) lists cartridge mappers, NTSC and PAL timing, and power-on options.
- [Speedrunning](speedrunning.md) explains race mode, input recording and one-frame timing tests in Super Mario Bros.

## Build an agent

- [Three moves from one frame](../examples/branches.py) is a runnable example with a generated cartridge.
- [Python and JSON](agents.md) covers inputs, snapshots, memory watches and predictions.
- [MCP setup](agents.md#connect-an-mcp-client) includes a client configuration and tool reference.
- [Bot runs](agents.md#explore-a-library-with-bots) explains how to explore a library and replay the same inputs after a change.

## Check the results

| Question | Report |
| --- | --- |
| Which games have reached a known outcome? | [Long playthroughs and open issues](playthroughs.md) · [Ten best-selling games](top-ten.md) · [Reviewed endings](../RESUME.md#reviewed-game-endings) |
| Which cartridges were tested? | [Licensed catalog](compatibility.md) · [Regional gameplay](pal-play.md) |
| What's missing from the catalog run? | [Missing revisions](cartridge-search.md) · [Identify unmatched files](catalog-triage.md) |
| How fast is the emulator? | [Making Bloodnes faster (offline HTML)](performance.html) · [50-game comparisons](speed.md) · [Performance experiments](performance.md) · [Raw measurements](performance.csv) |
| How can I reproduce the checks? | [Diagnostics and benchmarks](testing.md) · [Seeded fuzzing](fuzzing.md) |

For implementation details, see the [project layout and development plan](../PLAN.md)
and [validation log](../RESUME.md).
