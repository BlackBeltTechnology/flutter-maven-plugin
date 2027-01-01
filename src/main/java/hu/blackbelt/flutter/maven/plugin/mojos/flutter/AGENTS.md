# AGENTS.md — `src/main/java/hu/blackbelt/flutter/maven/plugin/mojos/flutter`

Maven mojos of the Flutter plugin: the shared base, the `flutter` task mojo, and the `install-flutter` mojo.

| File | Purpose |
| --- | --- |
| `AbstractFlutterMojo.java` | Base mojo: shared parameters (`workingDirectory`, `installDirectory`, `tempDirectory`, `environmentVariables`, `skipTests`). `execute()` builds a `FlutterPluginFactory` with `RepositoryCacheResolver`. `testFailureIgnore` suppresses only `TaskRunnerException`, and only in test phases. |
| `FlutterMojo.java` | `@Mojo` `flutter`: runs `pub get` by default. Skips when `pubspec.yaml` is unchanged in an incremental build. `serverId` is declared but never read. |
| `InstallFlutterMojo.java` | `@Mojo` `install-flutter`: installs from `flutterVersion` or `flutterChannel`. `flutter-download-root` defaults to `flutter_infra_release`, which differs from the Platform default. Credentials come from the `serverId` server in settings.xml. |
