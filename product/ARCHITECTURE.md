# Processing and trust boundaries

## Local service

start.cmd runs one FastAPI worker on loopback port 8742. It serves only public/ as static data. The service rejects unrecognized Host values, cross-origin browser requests and POST requests without the X-Radar studio header. It disables access logs. A single lock covers uploads, inference and model replacement. This is a single-user local application. It has no user authentication, TLS, isolated decoder process or network deployment controls. Do not expose it on a LAN. Other software on the computer can access loopback.

GET /api/health returns active model metadata, availability and busy state. POST /api/models/{version} verifies a local V1 or FINAL candidate before activation. POST /api/analyze accepts raw raster bytes. It returns a random identifier, UTC time, calibrated and raw scores, confidence, selective decision, display assets and a PDF. GET /api/research/{version} returns stored evidence. GET /api/plot/{version}/{name} serves only pinned figure names. The browser manages cases, exports and structured explanations. The service does not retain a case database.

## Model engine

engine.py verifies the pinned file set before loading. It checks class order and graph I/O. It limits the external initializer location to the expected file. It loads the checkpoint with weights_only enabled and a scoped TorchVersion metadata exception. It checks all parameter names and dimensions. The startup probe uses the demonstration film. The service rejects parity errors of 0.001 or more on every analysis.

The browser uses an object URL for the original bytes. Pillow applies EXIF orientation for inference. The pipeline uses RGB and a black 224 square. It rounds aspect-preserved dimensions, applies bilinear interpolation and centers the resized image. The tensor uses the active mean and deviation. Inference returns ONNX logits. The service computes softmax before and after temperature scaling. The threshold affects the warning only.

Grad-CAM uses the final post-ReLU feature tensor. It differentiates the selected logit through global pooling and the classifier. The service averages gradients over space. It sums weighted channels, applies ReLU and scales the map. It removes letterbox margins before display. The client fits the map to the film. A zero response has no map. The image-space summary divides integrated positive weight by total weight. The central rectangle spans the middle half of each dimension. The regions overlap. There is no automatic 3D mapping, segmentation or severity inference.

## Graphics

public/anatomy.js generates a schematic five-surface mesh and a branching airway tree. public/spatial.js loads Three.js when a viewport opens. One renderer is active at a time. The portal and spatial workspace share the engine. Scan Studio links to the same stack with the active evidence. Geometry remains resident across material and region changes. Vertex masks interpolate in local coordinates. The spatial lens clips the hologram shader only. Evidence uses two independent texture planes. Their spacing is a display parameter.

Quality presets cap pixel ratio. Adaptive downsampling reduces load. The renderer suspends drawing for a static scene or hidden viewport. Reduced motion disables automatic rotation, breathing and gradual transitions. Leaving a viewport releases geometry, materials, textures and context. Without WebGL 2, use the 2D viewer. The model does not require WebGL.

## Boundaries

An image with valid dimensions can still be unsuitable. The application does not detect distribution shift or burned-in identifiers. Use only authorized, de-identified research images. PDF and JSON files can contain visible image content. Local snapshots can contain the film if evidence layers are visible. The display does not provide diagnostic-grade windowing or DICOM precision.
