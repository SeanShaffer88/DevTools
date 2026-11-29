# Blender Source And Offline References

Status: **partial**. The Blender 5.2.5 LTS source snapshot is pinned to
`5f2fd03c4701bff02694e06c861d9a4658155710` and saved as artifact
`blender-source-5.2.5`. Its source, attribution and component license files are
retained unchanged. Selected GPL API examples/templates and separately adapted
CC-BY-SA manual prose are indexed in `development/dcc-resources/SOURCES.json`.

This is source and reference coverage. No Blender editor/runtime binary is
mirrored, no complete engine build-dependency graph is supplied, and Python
syntax checks do not establish actual Blender API execution. Building the engine
requires the exact external dependency sources/libraries and target SDKs; a
vendor binary would require its complete corresponding sources and notices.

The selected manual source is from the matching 5.2 release branch, at
`4a3be8f9ed3b66b24913e0a0d491d3429a70ea08`. Its copyright page excludes logos,
icons, source code and Python scripts from the manual's CC-BY-SA grant. Adapted
prose excludes those items, retains attribution and full terms, and records raw
and stored identities plus the modifications. GPL API/code examples have a
separate license scope; they are not relabeled MIT or CC-BY-SA.

Verify the archive with `python development/acquisitions/verify.py verify`.
Source identity and archive integrity are passive checks, not an engine build,
render, addon-installation or UI test.

Primary sources:

- https://github.com/blender/blender/tree/5f2fd03c4701bff02694e06c861d9a4658155710
- https://projects.blender.org/blender/blender-manual/branch/blender-v5.2-release
- https://projects.blender.org/api/v1/repos/blender/blender-manual/raw/manual/copyright.rst?ref=4a3be8f9ed3b66b24913e0a0d491d3429a70ea08
