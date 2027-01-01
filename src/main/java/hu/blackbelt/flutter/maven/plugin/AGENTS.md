# AGENTS.md — `src/main/java/hu/blackbelt/flutter/maven/plugin`

Root package of the Flutter Maven plugin: the `Log` abstraction and its Maven adapter.

| File | Purpose |
| --- | --- |
| `Log.java` | Interface `Log` with `debug`, `info`, `warn`, `error`, each taking a `CharSequence`, a `Throwable`, or both. |
| `MavenLog.java` | `MavenLog implements Log`: delegates every call to the wrapped Maven `log` field. Adds no level filtering. |
