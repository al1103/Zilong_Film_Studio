# Lemo-Opuscar demo code

**“Lemo-Opuscar by Lemomo (LemoLab)”**, https://github.com/lemomo-ai/lemo-opuscar,
revision `439b98af08b04400f8fd8a8dd19cd773c0c96532`. Copyright SecondFirst Pty Ltd, trading as LemoLab.

This folder is a copy of the upstream demo code: `core/`, `tools/`, `package.json`,
`package-lock.json`, `requirements.txt`, and for each style `style.json`, its `.srt` and `demo/`.
Under the upstream [LICENSE](LICENSE) that code is **MIT**. Third-party material inside it (fonts,
data, footage notes) keeps its own licence, listed in [REUSE.toml](REUSE.toml) and [LICENSES/](LICENSES/).
The demo films themselves are **CC BY 4.0** and are fetched from the upstream release for scoring only,
never committed here.

Left out on purpose:

- every `*.md` file and every `demo/prompts/` folder: these are the style guides, CC BY-NC 4.0, already
  kept under `../styles/` with their own notice;
- `living-screencast`: its demo draws Clawd and the Claude app's interface, which the upstream licence
  marks as not licensed (`LicenseRef-Clawd`, `ThirdPartyMarks`);
- stills, films, posters, TTS voice tracks, `out/`, `node_modules/`, `.venv/` and the upstream `test/` folders.

`styles.json` is written by `tools/lemo-reel/import-original.mjs` (not upstream): the 98 imported
styles, their 8 s scoring window around `frame_sec`, and what each demo needs. The Opuscraft repo's own
MIT licence does not replace any of the above.
