# LensText

Native OCR ABI, model packaging, and executable coverage.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/LensText)

## Developer lessons

- **The stub passes by design:** a green MSVC or Linux build does not prove OCR. Check the append-only ABI exports, staging of a checksum-verified model, and a real recognition result using fixture text. Test missing model separately.
- **Packaging:** the v1.1.0 notes document package-config/explicit root paths and optional vcpkg hints; do not add a model binary to Git. When qualifying Snipit, test the bundled DLL/model resolution via its own executable in a clean folder.
