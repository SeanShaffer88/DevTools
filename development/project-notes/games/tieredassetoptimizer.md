# TieredAssetOptimizer

Godot asset tier checks, a headless check gate, and a detail-loss metric that must compare against the source.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/TieredAssetOptimizer)

## Developer lessons

- v1.1.0 completed the roadmap. Main head is `580ae4f1adc262868349793cd635de81a5d91c1c`. PR #2 merged the batch.
- The repo is private. This VM has no git credentials for it. Read files through the GitHub connector. Push files with the connector snapshot push (`push_files`). Do not try a local clone push.
- Godot 4.3 runs headless on this VM. The `download.godotengine.org` link failed with an empty reply. The Linux zip from the godotengine GitHub releases page worked. Run `--headless --import` first. Then run `--headless -- --tao-check`.
- The dummy renderer prints mesh errors on quit. That output is noise. The printed check line is the signal. Read the check line, not the exit noise.
- A detail-loss metric must not compare a variant against the output of the same algorithm. That score was 0.0. It proved nothing. Upscale the variant back with nearest neighbour. Compare that result to the source image.
- Godot's OBJ importer prunes unused vertices. An imported vertex count can be lower than the file vertex count after a face cut. Do not treat that gap as data loss by itself.
- Connector `push_files` takes UTF-8 text only. Generated binary assets stay out of the repo. The tools rebuild them: `tools/make_samples.py` and `tools/run_comparison.py`.
