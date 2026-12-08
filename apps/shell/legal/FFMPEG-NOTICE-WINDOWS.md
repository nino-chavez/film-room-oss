# FFmpeg notice — Windows x64

Cutting Board invokes the separately bundled `ffmpeg.exe` and `ffprobe.exe`
executables for video inspection, transcoding, stabilization, grading, and
rendering. Cutting Board does not link those executables into its native process.

The Cutting Board Windows x64 source build enables GPL components, including
libx264 and libvidstab. FFmpeg states that enabling GPL components changes the
applicable FFmpeg license and lists both among the external libraries that
require a GPL build.

The exact compressed source inputs, applicable license texts, build recipe, and
source hash manifest travel with this installer under
`legal/dist/ffmpeg-source-windows`. The exact hashes and bounded structural
verification record for the separately bundled executables are under
`vendor/ffmpeg-bin/BUILD-RECEIPT.json`; the executables are
`vendor/ffmpeg-bin/ffmpeg.exe` and `vendor/ffmpeg-bin/ffprobe.exe`.
`RELEASE-BUILD-MANIFEST.sha256` binds those generated evidence files to the
clean source revision used for this unsigned installer.

The macOS-only `legal/SOURCE-STATUS.yml` is not part of this Windows package.
The Windows installer verifier checks the packaged source inventory and hashes,
the FFmpeg executable hashes, PE32+ x86-64 format, unsigned certificate-table
state, and system-DLL-only imports. Native Windows execution, codec capability,
render behavior, signing, and distribution approval remain separate gates.

This is technical distribution evidence, not legal advice. It does not decide
codec-patent obligations or jurisdiction-specific distribution requirements.

Primary references:

- https://ffmpeg.org/legal.html
- https://ffmpeg.org/doxygen/trunk/md_LICENSE.html
- https://www.gnu.org/licenses/old-licenses/gpl-2.0.html
