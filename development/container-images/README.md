# Original Minimal OCI Image

A real, small **Linux/amd64** OCI image layout is saved in [layout/](layout/index.json).
It contains one 744-byte original freestanding ELF program and its MIT license,
not a Windows base image, distribution rootfs, shell or third-party runtime.
`hello.S` uses Linux x86-64 `write` and `exit` directly. No libc or compiler-runtime
library is linked. This is a useful image-format/runtime smoke fixture, not a
general application base or a security-certified container.

The image defaults to numeric user/group `65532:65532`, entrypoint `/hello` and
working directory `/`. Network denial, read-only rootfs and capability/resource
limits belong to the **container runtime**, not invented OCI image-config fields.

## Verify Or Rebuild

Python 3.10+ standard library, no downloads, extraction or execution:

```text
python development/container-images/oci_fixture.py verify
python -m unittest discover -s development/tests -p test_oci_fixture.py -v
python development/container-images/oci_fixture.py export-rootfs --output C:/Build/devtools-rootfs.tar
```

Exports require a new absolute local filename whose parent exists. The checker
is intentionally limited to this single-image/single-layer fixture. It verifies
the layout version, descriptor media types, all three blob hashes/sizes,
uncompressed DiffID, expected non-root defaults, bounded tar members/permissions,
license, ELF64 target, file-backed entrypoint and load bounds. It refuses linked,
network/traversing paths, unsafe tar paths, interpreters and dynamic tables.
It never extracts tar members to arbitrary filesystem paths. This is not a full
OCI JSON Schema validator, loader, registry client or hostile-ELF safety proof.

To rebuild with the saved compiler on Windows, use PowerShell 7 and Python 3.10+:

```powershell
pwsh -NoProfile -File development/container-images/Build-OciFixture.ps1 -WorkRoot C:/Build/NewOciFixture
```

Choose a new external directory whose parent exists. The script reuses existing
bounded archive/license preparation, verifies actual Zig **0.17.1**, then compiles
the original assembly in a zero-capability Windows AppContainer. Common native
tool preparation also reconstructs saved Node as data; only Zig is executed.
The actual flags are `cc -target x86_64-linux-musl -nostdlib -static -no-pie
-Wl,-e,_start -Wl,--build-id=none -s`. Result logs, source/compiler/artifact hashes,
the layout and cleanup evidence stay in the chosen root. Tar ordering, ownership,
mode, mtime and JSON serialization are fixed; rebuilding from identical ELF bytes
produces identical OCI bytes. No existing output is overwritten.

The program prints `DevTools offline OCI fixture` followed by a newline and exits
0 only if the complete write succeeds. It is **not executable on native Windows**.
No local Docker daemon, WSL distribution, virtual machine or host feature is
installed or launched by these scripts.

## Runtime Verification Scope

Local Windows verification covers real offline cross-compilation and OCI/ELF
structure. The restricted Linux rootfs runtime check passed in
[workflow run 46296224585](https://github.com/SeanShaffer88/DevTools/actions/runs/46296224585/job/141450706183)
at commit `2fd106ec80b91381354a0b1f0c5241924fb53bff`; the fixture and workflow
source identities are unchanged. The
[resource consumer workflow](../../.github/workflows/resource-consumers.yml)
checks an existing Linux Docker engine, imports
only the verified owned **rootfs tar** under a unique owned tag, verifies runtime
restrictions and runs it without network, mounts, privileges or published ports.
It cleans up only its own container/tag. This proves the rootfs program under
those restrictions; it does **not** prove that Docker imported the OCI layout
directly or that every OCI runtime can load it.

For another machine, review the workflow and use an installed Linux/amd64
OCI-capable runtime with a documented local import path. Do not assume
`docker load` accepts this layout. Record actual output, exit and isolation
settings before calling runtime verification passed.

## Sources And Rights

All original fixture tooling/program/image content uses [MIT](LICENSE).
The saved [OCI image specification](../vendor/oci-image-spec/README.md) is Apache-2.0,
pinned to v1.1.1 commit `147f9c13cedb47a0c4d9a11a222961073d585877`.
Image layout version `1.0.0` is the specification's actual layout-version value.

- [OCI layout, config and layers](https://github.com/opencontainers/image-spec/tree/147f9c13cedb47a0c4d9a11a222961073d585877)
- [Linux v6.12 syscall numbers](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/arch/x86/entry/syscalls/syscall_64.tbl): interface facts only; no kernel code is bundled.
- [Linux syscall ABI/register reference](https://man7.org/linux/man-pages/man2/syscall.2.html)
- [Docker image import](https://docs.docker.com/reference/cli/docker/image/import/)
- [Docker runtime options](https://docs.docker.com/reference/cli/docker/container/run/)

The checked-in layout was built from the original source using the saved compiler;
it does not bundle the compiler, upstream Linux code or third-party base-image bytes.
[BUILD.json](BUILD.json) records the actual source/compiler/archive/ELF identities.
