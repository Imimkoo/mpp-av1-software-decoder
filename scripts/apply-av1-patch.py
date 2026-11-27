#!/usr/bin/env python3
"""Apply the software-AV1 compatibility change to a pinned Morphe source checkout.

The script deliberately fails closed when upstream source fingerprints change.
It does not copy or modify any previous user patch repository.
"""
from pathlib import Path
import os
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
EXT = ROOT / "extensions/youtube/src/main/java/app/morphe/extension/youtube/patches/DisableVideoCodecsPatch.java"
PATCH = ROOT / "patches/src/main/kotlin/app/morphe/patches/youtube/video/codecs/DisableVideoCodecsPatch.kt"
GRADLE = ROOT / "patches/build.gradle.kts"
PROPERTIES = ROOT / "gradle.properties"


def replace_once(path: Path, old: str, new: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"Refusing to patch {path}: expected exactly one source anchor, found {count}. "
            "The pinned upstream may have changed; inspect it before updating this patch."
        )
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    EXT,
    """import java.util.List;

import app.morphe.extension.shared.Logger;""",
    """import java.util.List;
import java.util.Locale;

import app.morphe.extension.shared.Logger;""",
)

replace_once(
    EXT,
    """    private static final String MIMETYPE_VIDEO_AV1 = "video/av01";

    /**
     * Resolved on first use""",
    """    private static final String MIMETYPE_VIDEO_AV1 = "video/av01";

    // Cached after the first MediaCodecList scan. Null means not checked yet.
    private static volatile Boolean softwareAv1Decoder;

    /**
     * Resolved on first use""",
)

replace_once(
    EXT,
    """    /**
     * @return The default codec setting, which is VP9 if the device cannot hardware decode AV1.
     */
    public static VideoCodec getDefaultVideoCodec() {
        return hasHardwareAv1Decoder() ? VideoCodec.DEFAULT : VideoCodec.VP9;
    }

    private static boolean hasHardwareAv1Decoder() {""",
    """    /**
     * @return The default codec setting. Keep AV1 enabled when Android exposes either
     * a hardware decoder or a usable software decoder; otherwise safely fall back to VP9.
     */
    public static VideoCodec getDefaultVideoCodec() {
        return hasHardwareAv1Decoder() || hasSoftwareAv1Decoder()
                ? VideoCodec.DEFAULT
                : VideoCodec.VP9;
    }

    /**
     * Mirrors the proven Android MediaCodec detection strategy used by the
     * ExteraGram AV1 software-decoder plugin, without its Telegram hooks or telemetry.
     */
    private static boolean hasSoftwareAv1Decoder() {
        Boolean cached = softwareAv1Decoder;
        if (cached != null) {
            return cached;
        }

        boolean found = false;
        try {
            // ALL_CODECS is intentional: the regular list can omit non-regular software codecs.
            for (MediaCodecInfo info : new MediaCodecList(MediaCodecList.ALL_CODECS).getCodecInfos()) {
                if (info.isEncoder()) {
                    continue;
                }

                boolean supportsAv1 = false;
                for (String type : info.getSupportedTypes()) {
                    if (MIMETYPE_VIDEO_AV1.equalsIgnoreCase(type)) {
                        supportsAv1 = true;
                        break;
                    }
                }
                if (!supportsAv1) {
                    continue;
                }

                boolean software;
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    software = info.isSoftwareOnly() || !info.isHardwareAccelerated();
                } else {
                    // Pre-Android 10 has no reliable public hardware/software flags.
                    String name = info.getName().toLowerCase(Locale.ROOT);
                    software = name.startsWith("omx.google.")
                            || name.startsWith("c2.android.")
                            || name.startsWith("c2.google.")
                            || (!name.startsWith("omx.") && !name.startsWith("c2."));
                }

                if (software) {
                    Logger.printDebug(() -> "Found software AV1 decoder: " + info.getName());
                    found = true;
                    break;
                }
            }
        } catch (Exception ex) {
            Logger.printException(() -> "hasSoftwareAv1Decoder failure", ex);
        }

        softwareAv1Decoder = found;
        if (!found) {
            Logger.printDebug(() -> "No software AV1 decoder found; keeping VP9 fallback");
        }
        return found;
    }

    /**
     * Called from YouTube's codec capability check. Return an early positive result
     * only when Morphe's existing Android VR / visionOS AV1 setting is enabled,
     * Default codec mode is selected, and Android exposes a software AV1 decoder.
     */
    public static boolean overrideSoftwareAv1(String mimeType) {
        if (!MIMETYPE_VIDEO_AV1.equalsIgnoreCase(mimeType)
                || !Settings.SPOOF_VIDEO_STREAMS_AV1.get()
                || getVideoCodec() != VideoCodec.DEFAULT) {
            return false;
        }

        return hasSoftwareAv1Decoder();
    }

    private static boolean hasHardwareAv1Decoder() {""",
)

replace_once(
    PATCH,
    """                invoke-static { p2 }, $EXTENSION_CLASS->allowCodec(Ljava/lang/String;)Z
                move-result v0
                if-nez v0, :default
                return v0
                :default
                nop""",
    """                invoke-static { p2 }, $EXTENSION_CLASS->allowCodec(Ljava/lang/String;)Z
                move-result v0
                if-nez v0, :check_software_av1
                return v0
                :check_software_av1
                invoke-static { p2 }, $EXTENSION_CLASS->overrideSoftwareAv1(Ljava/lang/String;)Z
                move-result v0
                if-eqz v0, :default
                const/4 v0, 0x1
                return v0
                :default
                nop""",
)

# Give this derivative its own bundle identity and release version.
metadata = {
    'name = providers.gradleProperty("patchesName").getOrElse("Morphe Patches")': 'name = "Software AV1 Decoder"',
    'description = "Patches for Morphe"': 'description = "Software AV1 decoder compatibility for YouTube 21.30.216"',
    'source = "git@github.com:MorpheApp/morphe-patches.git"': 'source = "https://github.com/Imimkoo/mpp-av1-software-decoder"',
    'author = "MorpheApp"': 'author = "Imimkoo"',
    'contact = "na"': 'contact = "https://github.com/Imimkoo/mpp-av1-software-decoder/issues"',
    'website = "https://morphe.software"': 'website = "https://github.com/Imimkoo/mpp-av1-software-decoder"',
    'license = "GNU General Public License v3.0, with additional GPL section 7 requirements"': 'license = "GNU General Public License v3.0; upstream Morphe terms apply"',
}
for old, new in metadata.items():
    replace_once(GRADLE, old, new)

version = os.environ.get("MPP_VERSION", "0.1.0")
if not all(part.isdigit() for part in version.split(".")) or len(version.split(".")) != 3:
    raise SystemExit(f"Invalid MPP_VERSION: {version}")
replace_once(PROPERTIES, "version = 2.4.0", f"version = {version}")

print(f"Software AV1 patch applied; custom bundle identity set to {version}.")
