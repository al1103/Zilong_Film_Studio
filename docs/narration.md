# Narration (voice + captions)

`make-brief.sh` runs `tools/narrate-brief.mjs` before anything is timed:

1. Each beat's `narration` is spoken by a TTS voice.
2. A beat is stretched so the voice fits (0.25 s lead + speech + 0.45 s tail);
   a longer `durationSeconds` in the brief is kept. The measured speech length
   is stored as `narrationSeconds` and drives the on-screen captions.
3. All beats are joined into one track that matches the video frame for frame,
   normalised to -14 LUFS, and muxed by `grade.sh` (`AUDIO=<track>`).

## Choosing a voice

Set `OPUSCRAFT_TTS_CMD` to a JSON array. It runs without a shell.
Placeholders: `{textFile}`, `{out}`, `{lang}`, `{text}`. The command must write
audio (any format ffmpeg reads) to `{out}`.

```bash
# Vietnamese, neural voice (pip install edge-tts; needs internet)
export OPUSCRAFT_TTS_CMD='["edge-tts","--voice","vi-VN-HoaiMyNeural","--file","{textFile}","--write-media","{out}"]'

# Offline (piper + a downloaded voice model)
export OPUSCRAFT_TTS_CMD='["piper","--model","vi_VN-vais1000-medium.onnx","--output_file","{out}"]'
```

Without `OPUSCRAFT_TTS_CMD`, English narration uses ffmpeg's built-in `flite`
voice (robotic, but offline). `OPUSCRAFT_FLITE_VOICE` (`slt`, `rms`, `kal`,
`kal16`, `awb`) and `OPUSCRAFT_FLITE_TEMPO` (0.5–2) pick its voice and speed.
A beat's optional `say` is read instead of `narration` (for numbers and names);
captions keep `narration`. Other languages render with captions and no voice,
and the QA audio check will fail. `OPUSCRAFT_TTS=off` turns narration off.
