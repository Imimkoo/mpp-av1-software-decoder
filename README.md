# Morphe Patches — Software AV1 compatibility

A clean, isolated Morphe patch build focused on enabling YouTube's existing Android software AV1 decoder path.

**Target YouTube version:** `21.30.216`

This repository does not reuse the previous custom `Imimkoo/morphe-patches` work. It checks out a pinned official Morphe source revision, applies one guarded change, and builds a Morphe Manager-compatible `.mpp`.

## What the change does

1. Scans Android `MediaCodecList.ALL_CODECS` for a non-encoder that advertises `video/av01`.
2. Classifies a decoder as software using Android's API 29+ flags, with the same codec-name fallback strategy used by the published ExteraGram AV1 software-decoder plugin on older Android versions.
3. Changes Morphe's default codec decision so it does not force VP9 when a software AV1 decoder is actually exposed by Android.
4. Adds an early positive result to the exact YouTube codec-capability check already fingerprinted by Morphe, but only when AV1 is not explicitly disabled and the system software decoder was found.
5. If no software AV1 decoder exists, leaves the existing VP9 fallback intact.

The implementation adapts the decoder-discovery and software/hardware classification approach from [stxlvn/exteragram-av1-sw-decoder](https://github.com/stxlvn/exteragram-av1-sw-decoder). Its Telegram-specific hooks and remote diagnostic upload are **not** copied. This project has no telemetry or outbound diagnostic requests.

## Important limitation

This enables an AV1 decoder that Android already exposes through `MediaCodec`; it does not bundle dav1d or install a new native decoder into YouTube. Firefox playing AV1 does not by itself prove that Android exposes a software AV1 `MediaCodec` decoder, because Firefox may use its own bundled decoder.

If Android exposes no suitable software decoder, this patch deliberately keeps VP9 available rather than forcing a stream that cannot be decoded. Performance also depends on the device and the selected AV1 resolution.

## Build

The GitHub Actions workflow:
- checks out official [MorpheApp/morphe-patches](https://github.com/MorpheApp/morphe-patches) at pinned commit `10b58e236a6ea07632a94eddf7e866a22336f5e2`;
- applies `scripts/apply-av1-patch.py` with exact-anchor checks;
- builds with JDK 21 using `./gradlew :patches:buildAndroid --no-daemon`;
- publishes the resulting `.mpp` as a GitHub Actions artifact and release asset.

The official Morphe Gradle packages may require a GitHub Personal Access Token with `read:packages`. Add it to this repository as the Actions secret `MORPHE_GITHUB_TOKEN` if the workflow reports a package-registry authentication error.

## Installation

After a successful workflow/release, download the `.mpp` asset and import it into Morphe Manager. Patch the original YouTube APK **21.30.216**. In the patched app's video settings, leave **Video codec = Default**; explicitly selecting VP9 or AVC disables this AV1 override.

## Upstream and reference projects

- [Official Morphe patches](https://github.com/MorpheApp/morphe-patches)
- [ExteraGram AV1 software decoder](https://github.com/stxlvn/exteragram-av1-sw-decoder)
- [AndroidX Media3 AV1 decoder](https://github.com/androidx/media/tree/release/libraries/decoder_av1)
- [NextLib](https://github.com/anilbeesetti/nextlib)

Morphe source is GPL-3.0 with the additional terms described in its upstream `NOTICE`.
