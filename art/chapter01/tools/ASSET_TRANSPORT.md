# Lossless asset transport
Run python art/chapter01/tools/asset_codec.py encode original.png encoded/apex
Commit encoded/apex including manifest.json and all numbered .b64 parts.
Run python art/chapter01/tools/asset_codec.py decode encoded/apex art/chapter01/concepts/apex.png
Then verify_sources.py checks the original registered SHA-256.
Base64 adds about 33% size; each raw chunk is at most 24 KiB. This is a transport fallback, not encryption or compression. Installer integration should decode into a staging directory, verify the trusted source manifest, then install. Not yet wired into the Windows installer. Encoding does not itself bridge isolated local files into the GitHub connector; the sender still needs access to the encoded text. No original PNGs are claimed uploaded.
