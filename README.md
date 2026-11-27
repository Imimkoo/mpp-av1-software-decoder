# Morphe Patches — Software AV1 compatibility

A clean, isolated Morphe patch build focused on making YouTube 21.30.216 accept Android's existing software AV1 decoder when the built-in Morphe AV1 stream option is enabled.

**Target YouTube version:** `21.30.216`

This repository does not reuse the previous custom `Imimkoo/morphe-patches` work. It checks out a pinned official Morphe source revision, applies one guarded change, and builds a Morphe Manager-compatible `.mpp`.

## What changes

1. Scans Android `MediaCodecList.ALL_CODECS` for a non-encoder that advertises `video/av01`.
2. Classifies a decoder as software using Android's API 29+ flags, with the same codec-name fallback strategy used by the published ExteraGram AV1 software-decoder plugin on older Android versions.
3. Changes Morphe's default codec decision so it does not force VP9 when Android actually exposes a software AV1 decoder.
4. Adds a positive result to Morphe's existing YouTube codec-capability check only when all three conditions are true: AV1 is being checked, **Allow Android VR / visionOS AV1** is enabled in Morphe, and Android exposes a software AV1 decoder.
5. If no software AV1 decoder exists, the existing safe VP9 fallback remains in place.

The patch intentionally reuses Morphe's existing **Allow Android VR / visionOS AV1** setting and stream-client selection. It does not add a second competing AV1 toggle.

## How to enable it in YouTube

When applying this MPP, include the official **Disable video codecs** and **Spoof video streams** patches.

In the patched YouTube app:
1. Set **Video codec** to **Default** (not VP9 or AVC).
2. Open **Morphe settings → Misc → Spoof video streams**.
3. Choose an Android VR or visionOS client variant. This makes the existing **Allow Android VR / visionOS AV1** option available.
4. Enable **Allow Android VR / visionOS AV1**.

Morphe then switches to its AV1-capable Android XR / visionOS stream client when the setting is enabled. The added software-decoder check prevents YouTube's codec capability gate from rejecting AV1 when Android has a software decoder.

## Important limitation

This enables an AV1 decoder that Android already exposes through `MediaCodec`; it does not bundle dav1d or install a new native decoder into YouTube. Firefox playing AV1 does not by itself prove that Android exposes a software AV1 `MediaCodec` decoder, because Firefox may use its own bundled decoder.

If Android exposes no suitable software decoder, this patch deliberately does not force AV1. Actual playback speed and supported resolutions still depend on the device's decoder implementation.

The implementation adapts the decoder-discovery and software/hardware classification approach from [stxlvn/exteragram-av1-sw-decoder](https://github.com/stxlvn/exteragram-av1-sw-decoder). Telegram-specific hooks and remote diagnostic uploads are **not** copied. This project has no telemetry or outbound diagnostic requests.

## Build

The GitHub Actions workflow:
- checks out official [MorpheApp/morphe-patches](https://github.com/MorpheApp/morphe-patches) at pinned commit `10b58e236a6ea07632a94eddf7e866a22336f5e2`;
- verifies that YouTube `21.30.216` is a supported target in that source;
- applies `scripts/apply-av1-patch.py` with exact-anchor checks;
- builds with JDK 21 using `./gradlew :patches:buildAndroid --no-daemon`;
- publishes the resulting `.mpp` as a GitHub Actions artifact and release asset.

The official Morphe Gradle packages may require a GitHub Personal Access Token with `read:packages`. Add it to this repository as the Actions secret `MORPHE_GITHUB_TOKEN` if the workflow reports a package-registry authentication error.

## Upstream and reference projects

- [Official Morphe patches](https://github.com/MorpheApp/morphe-patches)
- [ExteraGram AV1 software decoder](https://github.com/stxlvn/exteragram-av1-sw-decoder)
- [AndroidX Media3 AV1 decoder](https://github.com/androidx/media/tree/release/libraries/decoder_av1)
- [NextLib](https://github.com/anilbeesetti/nextlib)

Morphe source is GPL-3.0 with the additional terms described in its upstream `NOTICE`.
