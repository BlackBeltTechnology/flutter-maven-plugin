# AGENTS.md — `src/main/java/hu/blackbelt/flutter/maven/plugin/api`

Building blocks of the Flutter plugin: archive extraction, downloads with proxy support, cache resolution, argument parsing, Maven settings helpers, and the plugin's exception types.

| File | Purpose |
| --- | --- |
| `ArchiveExtractionException.java` | Checked exception for archive extraction. Constructors `(String)` and `(String, Throwable)` are package-private. |
| `ArchiveExtractor.java` | Interface `ArchiveExtractor` with `extract(archive, destinationDirectory)`, throwing `ArchiveExtractionException`. |
| `ArgumentsParser.java` | `parse(String)` splits on whitespace outside single or double quotes and keeps the quotes. `addArgument` drops duplicate arguments, including repeated additional arguments. |
| `CacheDescriptor.java` | Immutable `CacheDescriptor(name, version, extension)` with `getName`, `getVersion`, `getExtension`. Values are not validated. |
| `CacheResolver.java` | Interface `CacheResolver` with `resolve(CacheDescriptor)` returning a `File`. |
| `DefaultArchiveExtractor.java` | `extract` handles `.msi` (runs `msiexec` via `Runtime.exec`), `.zip`, `.xz`, and other files as gzip tar. The zip branch has no path check; tar branches reject paths outside the destination. `startsWithPath` compares prefixes without a separator. |
| `DefaultFileDownloader.java` | `download(downloadUrl, destination, userName, password)`: `file:` copy or HTTP GET, through a matching proxy. Writes straight to the destination and keeps partial files on failure. Responses and clients are not closed. Sets `https.protocols` JVM-wide. |
| `DirectoryCacheResolver.java` | `resolve` returns `<name>-<version>.<extension>` in the cache directory, creating it. The `mkdirs` result is not checked. |
| `DownloadException.java` | Checked exception of a failed download. `(String)` is public, `(String, Throwable)` is package-private. |
| `FileDownloader.java` | Interface `FileDownloader` with `download(downloadUrl, destination, userName, password)`, throwing `DownloadException`. |
| `FlutterException.java` | Base checked exception: `(String)` and `(String, Throwable)`. Extended by `InstallationException` and `TaskRunnerException`. |
| `InstallationException.java` | Final subclass of `FlutterException` for failed installations, with `(String)` and `(String, Throwable)`. |
| `MojoUtils.java` | Maven helpers: `toMojoFailureException`, `getProxyConfig` (active proxies, decrypted), `decryptServer`, `shouldExecute` for incremental builds. `decryptServer` dereferences the session without a null check. |
| `ProcessExecutionException.java` | Checked exception of process execution, with `(String)` and `(Throwable)` constructors. |
| `ProxyConfig.java` | Holds `Proxy` entries: `getProxyForUrl`, `getSecureProxy`, `getInsecureProxy`, `isEmpty`. `isNonProxyHost` builds a regex from raw patterns, escaping only `.` and `*`. `getUri` embeds the password in the URI. |
| `RepositoryCacheResolver.java` | Resolves cache files inside the Maven local repository as artifacts of group `hu.blackbelt.flutter.maven/plugin` (`GROUP_ID`). |
| `TaskRunnerException.java` | Checked exception of a task run, extends `FlutterException`, with `(String)` and `(String, Throwable)`. |
| `Utils.java` | Static helpers: `merge`, `prepend`, `normalize` (`/` to `File.separator`), `implode`, `isRelative`. `implode` ignores its `separator` parameter and always joins with a space. |
