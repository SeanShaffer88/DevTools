Adapted from Blender Documentation Team, Blender Manual 5.2.
Source: https://projects.blender.org/api/v1/repos/blender/blender-manual/raw/manual/render/introduction.rst?ref=4a3be8f9ed3b66b24913e0a0d491d3429a70ea08
License: CC BY-SA 4.0 (LICENSE).
Changes: omitted all directives, indented content, images, code and inline markup.

************
Introduction
************

Rendering is the process of turning a 3D scene into a 2D image.
Blender includes three render engines with different strengths:

- [reference omitted] is a physically based realtime renderer.
- [reference omitted] is a physically based path tracer.
- [reference omitted] is designed for layout, modeling and previews.

More renderers from third-party developers are available as
Each renderer has its own render settings to control render quality and performance.

What the render looks like is defined by [reference omitted],
These are shared between EEVEE and Cycles, however some features are only supported in one or the other.

Renders can be split up into [reference omitted], which can then
be [reference omitted] together for creative control, or to combine
with real footage. [reference omitted] can be used to
add non-photorealistic line rendering.

Blender supports interactive 3D viewport rendering for all render engines, for quick iteration
on lighting and shading. Once this is done, the final quality image or animation can
be rendered and [reference omitted].
