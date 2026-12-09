# Routes by target type

Each route: steps in order, the CLI tools for each step (first available wins), and the REA MCP
tool when that server is connected. Tools marked (runs target) are dynamic: section 3 of
SKILL.md applies before using them.

## Identify first (any target)

| Step | CLI | REA |
|---|---|---|
| Type and hash | `file`, `sha256sum` / `Get-FileHash`, first 64 bytes with `xxd -l 64` / `Format-Hex` | `inspect_artifact` |
| Size and entropy | `binwalk -E`, or a 10-line Python entropy script | `inspect_byte_entropy` |

Then pick the route below by what `file` and the magic bytes say, not by the extension.

Windows without binutils (Git Bash ships `file` and `xxd` but no `strings` or `objdump`): use a short
`python -I` script that reads the bytes and prints the sha256, the magic, matches of a regex with
their offsets, and counts. Pass the real path including `.exe`; Git Bash's `command -v` drops it.
For Go binaries the build info sits after the `\xff Go buildinf:` marker and the module line reads
`mod<TAB><path><TAB><version>`.

## Web app (URL)

1. Bundles: save the page's JS (`curl`, browser devtools Sources); search them for API origins,
   route tables and feature flags with `rg`. REA: `inspect_web_page`, `recover_javascript_sources`.
2. Traffic: the user performs the action with devtools or `mitmdump -w` running (passive), or the
   agent drives it with Playwright (scripted). Say which. REA: `observe_web_session`,
   `capture_browser_scenario`.
3. Read the capture: endpoints, methods, auth shape (header names only, never token values),
   request and response schemas. REA: `inspect_web_network_capture`.
Trap: a single-page app calls its API on origins absent from the first load. Add the origins
found in step 1 to the capture filter, or the API looks empty.

## Network capture (HAR, pcap, mitmproxy flow, SAZ)

1. Inventory hosts and endpoints: `jq` over HAR entries, `tshark -r f.pcap -q -z http,tree`,
   `mitmdump -nr flows`. REA: `inspect_web_network_capture`.
2. Group by endpoint; infer schemas from several samples, mark single-sample fields inferred.
3. Binary bodies: look for protobuf (`protoc --decode_raw`), msgpack, gzip. REA:
   `recover_protobuf_descriptors` when the client binary is available.

## Android (APK, AAB, XAPK)

1. Manifest, permissions, components: `aapt2 dump badging`, `apktool d`. REA:
   `inspect_android_package`.
2. Code: `jadx -d out app.apk`, then `rg` over `out/sources` for the feature's strings, URLs and
   class names. REA: `inspect_android_class`, `inspect_android_method`, `trace_android_references`.
3. Framework check before concluding "no logic": Flutter keeps it in `lib/*/libapp.so`
   (`identify_flutter_build`), React Native in `assets/index.android.bundle`, Unity in
   `libil2cpp.so` with `global-metadata.dat`. Route those to the native or JS steps.
4. Native libs: the native binary route on `lib/<abi>/*.so`; JNI links via `RegisterNatives`
   and `Java_` symbols. REA: `inspect_android_jni_bindings`.
5. Runtime (runs target, on a device or emulator the user controls): `frida -U -f <pkg>`,
   `adb logcat`. Obfuscated names: use the app's `mapping.txt` only if the user has it.

## iOS (IPA, .app)

1. Unzip; read `Info.plist` (`plutil -p`), entitlements (`codesign -d --entitlements :-`),
   frameworks. Execution-free.
2. Binary: the native route on `Payload/*.app/<name>`. App Store binaries are encrypted
   (`otool -l | grep -A4 LC_ENCRYPTION_INFO`, cryptid 1): stop there and say so; decrypting
   them is out of scope.

## Desktop app (Electron, Tauri, .NET, Java)

- Electron: find `resources/app.asar`; `npx @electron/asar extract app.asar out`; then the web
  bundle steps on `out/`. Fuses and preload scripts say what the renderer may do. REA:
  `analyze_javascript_application`, `inspect_electron_fuses`.
- Tauri: Rust binary with assets embedded; native route, plus `strings` for the frontend bundle.
- .NET: `ilspycmd` or `dotnet-ildasm` on the assemblies. REA: `inspect_managed_artifact`.
- Java: `jar tf`, then `jadx` or `cfr` on classes.
- Installers (MSI, MSIX, DMG, pkg): extract first (`msiextract`, `7z x`, `hdiutil attach -readonly`).

## Native binary (exe, dll, ELF, Mach-O, .so, .dylib)

1. Headers, imports, exports, sections: `rabin2 -I -i -E -S`, `objdump -x`, `otool -L`, `nm -D`.
   REA: `binary_overview`.
2. Strings near the question: `strings -n 6 | rg -i <term>`, then cross-references to them
   (`r2 -A`, `axt`). REA: `list_strings`, `build_call_path`.
3. Decompile only the functions on that path: `ghidra` headless with a decompile script, `r2`
   with `pdg`/`pdc`. REA: `analyze_function`, `batch_decompile`.
4. Language fingerprints: Go (`go version -m`, `.gopclntab`), Rust (panic paths, `.rustc`),
   Python (PyInstaller archive, `.pyc`). Use the matching extractor before reading assembly.
5. Runtime (runs target): `frida`, `lldb`, `gdb`, `strace`/`ltrace`, Process Monitor. REA:
   `observe_native_calls`, `start_gdb_session`.

## Firmware

1. Regions and filesystems: `binwalk`, `unblob` (Linux). Entropy map first: encrypted regions
   are recorded, not attacked.
2. Extract, then run the native or package route on what came out.

## Unknown file

1. Magic bytes against known signatures, entropy, `strings`, a hex look at the header.
2. Name every offset and the sha256. Label the format guess inferred until a parser accepts it.
3. Never execute it.
