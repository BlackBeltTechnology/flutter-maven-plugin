# AGENTS.md — `src/main/java/hu/blackbelt/flutter/maven/plugin/flutter`

Flutter SDK handling: installation from archive or git, the executor and task runner, platform detection, and the process runner.

| File | Purpose |
| --- | --- |
| `DefaultFlutterTaskRunner.java` | Runs `flutter` with parsed arguments through `FlutterExecutor`. `buildProxyVariables` puts one proxy (first https, else first non-https) under both `https-proxy` and `http-proxy`, plus `noproxy`. `noproxy` is put per host, so only the last host is kept. |
| `FlutterExecutor.java` | Builds a `ProcessExecutor` for the `flutter` binary, with its directory added to `PATH`. `executeAndGetResult` and `executeAndRedirectOutput` delegate to it. |
| `FlutterExecutorConfig.java` | Interface `FlutterExecutorConfig` and `DefaultFlutterExecutorConfig`: binary path (`\bin\flutter.bat` on Windows, `/bin/flutter` elsewhere), install and working directories, platform. |
| `FlutterInstaller.java` | `install()` runs under a static lock. Skips when the installed version or channel matches; else installs from archive or git. `setupGitProxy` replaces the JVM-wide `ProxySelector`. `addExecPermission` swallows `IOException` only for files found by its directory walk. |
| `FlutterPluginFactory.java` | Wiring: `getFlutterInstaller(ProxyConfig)` and `getFlutterExecutor(ProxyConfig)`. `Platform.guess()` is a static field, evaluated once when the class loads. |
| `FlutterTaskRunner.java` | Interface `FlutterTaskRunner` with `execute(args, environment)`, throwing `TaskRunnerException`. |
| `InstallConfig.java` | Interface `InstallConfig` and package-private `DefaultInstallConfig`: install, temp and working directories, `CacheResolver`, `Platform`. |
| `Platform.java` | Enums `Architecture` (`guess`), `OS` (`guess`; archive extension `zip` or `tar.xz`), `Channel`, and class `Platform`. The download filename ignores the architecture. |
| `ProcessExecutor.java` | Runs a command with `commons-exec`, adding extra `PATH` entries. `executeAndGetResult` returns trimmed UTF-8 stdout on exit 0, else throws `ProcessExecutionException`. The command line is logged at debug level. |
