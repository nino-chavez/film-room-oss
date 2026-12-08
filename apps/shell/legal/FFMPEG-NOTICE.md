# FFmpeg notice

Cutting Board invokes the separately bundled `ffmpeg` and `ffprobe` executables for
video inspection, transcoding, stabilization, grading, and rendering. Cutting Board
does not link those executables into its native process.

The Cutting Board source build enables GPL components, including libx264 and
libvidstab. FFmpeg states that enabling GPL components changes the applicable
FFmpeg license, and lists both among the external libraries that require a GPL
build.

The exact compressed source inputs, applicable license texts, build recipe, hash
manifest, and unsigned-binary receipt travel in
`Resources/legal/dist/ffmpeg-source`. `SOURCE-STATUS.yml` and the release gate
verify those files and the shipped sidecars together. Replacing an exact source
archive or Cutting Board-built executable with a similar one fails the gate.

This is technical distribution evidence, not legal advice. It does not decide
codec-patent obligations or jurisdiction-specific distribution requirements.

Primary references:

- https://ffmpeg.org/legal.html
- https://ffmpeg.org/doxygen/trunk/md_LICENSE.html
- https://www.gnu.org/licenses/gpl-3.0.en.html
