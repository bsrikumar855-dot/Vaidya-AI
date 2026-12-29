# Input validation

Image suitability is in `intelligence/engines/imaging/images.py`; the endpoint checks modality and media type. Modality, view, resolution and corruption checks before inference. Anything outside a manifest's `modalities` is refused with `UNSUPPORTED_MODALITY` (SAFE-02). Owner: Claude Code. Status: PARTIAL.
