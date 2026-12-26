# Сведения о проекте

Назначение: Skills Hub — публичный набор из 16 портируемых навыков (стандарт Agent Skills) для **Google Antigravity** (App, CLI `agy`, IDE) и **OpenCode** (`frontend-design`, 12 model-invoked workflow-навыков: `orchestration`, `specification`, `domain-modeling`, `implementation-planning`, `autonomous-execution`, `systematic-debugging`, `test-driven-development`, `code-review`, `delivery`, `clean-code`, `technical-docs`, `skill-authoring`, и 3 user-invoked навыка с `disable-model-invocation: true`: `architecture-review`, `retro`, `session-handoff`). Пользователи — авторы навыков и разработчики, подключающие их к агентам.

## Команды

- Быстрый узкий сигнал: `python3 scripts/validate.py` (или `make validate`) — frontmatter (Agent Skills / Antigravity / OpenCode V2: `name` равен имени каталога, `compatibility`, `allowed-tools`, `disable-model-invocation`, `metadata`), ссылки и якоря в SKILL/references/docs, reading-set бюджет, установщики (`install/antigravity.sh`, `install/opencode.sh`, `install/lib.sh`), токены и контрастный fixture.
- Тесты поведения: `make test` — pytest: validator/CLI/installers/release/CI-политика/external-links; 64 пары + 35 комбинаций WCAG 2.2 AA (обе темы `light` и `dark`) проверяются в `make validate`.
- Полные локальные проверки: `make check` — validate, Ruff, Markdownlint, pytest, ShellCheck (`-x` для обоих установщиков и `install/lib.sh`), dry-run обоих установщиков, разбор CSS и workflow-политика. `make links` — внешние ссылки по сети отдельно.
- CI-обязательные проверки: `validate`, `Analyze (python)`, `Analyze (actions)`, `dependency-review`, `gitleaks`; CodeQL также обязателен через code-scanning gate; OpenSSF Scorecard — дополнительная.
- Бюджеты: `make validate` ≤ 0.5 s; `pytest` ≤ 12 s локально; `make check` ≤ 30 s на hosted `ubuntu-24.04`; установщик copy ≤ 300 ms.

## Трекер

- **Адрес и политика:** <https://github.com/snaplyze/skills-hub/issues> — единственный реестр задач, планов, аудитов, матриц покрытия, дорожных карт, очередей, гипотез, идей и журналов хода. Локальные файлы планов/аудитов/TODO/дорожных карт/леджеров в репозитории не создавать; в репозитории остаются только вечные структурные документы, команды, инварианты и факты. Завершённая история остаётся в Git (`git show <commit>:<path>`).
- **Возможности:** GitHub Issues и Discussions включены, Wiki и Projects выключены; вехи (01–12 закрыты; 13 «Перенос в трекер и очистка» и 14 «Гипотезы и поддержка» — по состоянию на 2026-12-26), типы `Task`, `Bug`, `Feature`, подзадачи (`--parent` / `addSubIssue`), зависимости `blocked-by`/`blocking`.
- **Метки и типы:** настроены стандартные метки (`bug`, `documentation`, `enhancement`, `question`, `security`, `dependencies`, `accessibility`, `needs-triage`, `skip-changelog` и др.) и области (`skill`, `installer`, `frontend-design`, `antigravity`, `opencode`, `workflow-skills`). Отдельных меток приоритета, `idea`, `hypothesis`, `blocked` нет — не создавать их без владельца; `Type:`/`Priority:`/`Status:` указывать в заголовке/теле задачи (например `[Hypothesis]`, `[Idea]`).
- **Контракт задачи:** ID/номер, веха, тип и метки, источник, доказательства, границы «не трогать», проверяемая приёмка, зависимости (`blocked-by`/`blocking` или в теле), подзадачи/чеклист; состояние (статус, проверка, выводы неудач, `BLOCKED` — чем/кем, PR/SHA) вести в задаче. Перед созданием проверять открытые и закрытые дубли; создавать по одной, без упоминаний людей; крупные матрицы дробить в комментарии/подзадачи. Завершённое (DONE) остаётся историей в Git, если не открыто актуальное.
- **Автотриггеры:** закрытие вех/меток не запускает релиз, деплой или публикацию; release workflow — только `workflow_dispatch` с подписанным тегом (`release.yml`), хуков нет; CI-workflows запускаются push/PR/schedule/workflow_dispatch. Перед закрытием вехи проверять автотриггеры (сейчас нет).

## Неочевидные соглашения и ловушки

- Навык — это `skills/<id>/SKILL.md`; `id` и frontmatter `name` должны совпадать и быть в lowercase kebab-case (1–64 символа; в Antigravity навык открывается как `/<name>`). `description` во frontmatter — основной триггер; в теле и frontmatter `skills/` не держать OpenCode-специфичные runtime-описания (`compatibility: agentskills`).
- `SKILL.md` держит рабочий процесс, детали лежат в `references/` и читаются по необходимости. Пути внутри навыка — относительные от каталога навыка.
- Контент навыков и остальные документы репозитория — на английском; этот AGENTS.md — на русском. Чужие тексты не копировать; канонический реестр источников `frontend-design` — `skills/frontend-design/references/sources.md`, сводный реестр репозитория — `THIRD_PARTY_NOTICES.md`. Для источников без проверяемой per-skill лицензии (включая `sickn33/agentic-awesome-skills`) — только идеи (`ideas-only`), без копирования текста/кода; для MIT-источников (`mattpocock/skills`, `humanlayer/skills`) — оригинальный синтез с атрибуцией.
- Доступность — WCAG 2.2 AA: 24×24 CSS px минимум, 44×44 px практический таргет, контраст 4.5:1 для текста и 3:1 для крупного текста/UI. Эталон — 64 пары и 35 комбинаций в обеих темах (`skills/frontend-design/assets/token-contrast-pairs.json`).
- `main` защищён: только PR, обязательные проверки, линейная история, запрещены force push и удаление. Защиты и обязательные проверки не обходить.
- Глобальные установщики пишут в `~/.gemini/config/skills` (`install/antigravity.sh`, общий каталог Antigravity App/CLI/IDE) или `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills` (`install/opencode.sh`); в CI выполняется только dry-run обоих. Не устанавливать навыки в проект и не коммитить результат установки.
- Релизы, теги, production, деплой и расходы — только по отдельному поручению владельца. Теги `v*` защищены. `CHANGELOG.md`, ADR/out-of-scope, лицензии и релизная история задним числом не переписываются (кроме починки битых ссылок на перемещённые документы).
- Секреты и приватные конфиги не попадают в Git, PR, логи, артефакты и удалённые MCP.
- Не добавлять в Git `.ruff_cache/`, `.playwright-cli/`, `node_modules/`, `.env*`; `.env*`, ключи и приватные каталоги агентов (`.gemini/`, `.agents/`, `.opencode/`, `.claude/`) покрыты `.gitignore` (`.env.example` разрешён), а workflow `Secret Scan` ищет утечки. Не удалять чужие untracked и ignored файлы.
- Все загружаемые инструкции держать в бюджете ≤32 КиБ на типовой набор; reading-set manifest и проверка находятся в навыке и `scripts/validate.py`. Общие правила агентов не дублировать.

## CI и платформа

- `CI (проверено, 2026-11-27): hosted (ubuntu-24.04); self-hosted: 0; org: none; reusable workflows: none; обязательные проверки: validate, Analyze (python), Analyze (actions), dependency-review, gitleaks; CodeQL — обязательный code-scanning gate; Scorecard и Link Audit — отдельно.`
- `CI (владелец): по обнаружению; hosted по умолчанию; self-hosted — для подходящих заданий.`
- Required CI остаётся быстрым и детерминированным на `ubuntu-24.04`: Python 3.12+ floor; Node.js 22 LTS (плановая миграция на Node.js 24 LTS до `2027-01`, EOL Node.js 22 — `2027-04-30`); без платных macOS/Windows/live-browser/live-LLM раннеров. Headless behavioral eval (`agy -p --output-format json` / `opencode run`) — только opt-in локально/вручную вне required CI.
- `install/lib.sh` fail-closed требует `Bash 4.4+` и GNU `realpath`/`find`/`tar`/`mv`/`sort` (на macOS через Homebrew), без BSD-веток. Python 3.12 NAT64 закрывается явной проверкой и unit-тестом в CI.
- Dependabot: `cooldown` включён на `github-actions` (`default-days: 7`), `pip` и `npm` (`default-days: 7`, `semver-major-days: 14`, `semver-minor-days: 7`, `semver-patch-days: 3`); security updates обходят cooldown.

## Оркестрация

- `Оркестрация Antigravity (проверено, 2026-12-14, agy 1.5.30): встроенные подагенты research/browser/self, инструменты invoke_subagent/define_subagent/send_message/manage_subagents (изоляция inherit/branch/share, глубина до 10, EnableWriteTools: false отключает и запись, и shell), Dynamic Workflows (run_workflow), пользовательские оркестраторы /swarm, /boost, /teamwork (не запускать без явного вызова пользователя); глобальные skills/agents/MCP/правила — в пользовательской области (~/.gemini/config/, ~/.gemini/antigravity-cli/settings.json).`
- `Оркестрация OpenCode (проверено, 2026-12-14, opencode v2.5.1): встроенные подагенты general/explore (OpenCode V2, experimental.subagent_depth=2); пользовательская область (~/.config/opencode/).`
- `Общее: кастомных ролей/плагинов/хуков в проекте нет; проектные skills: frontend-design, orchestration, specification, domain-modeling, implementation-planning, autonomous-execution, systematic-debugging, test-driven-development, code-review, delivery, clean-code, technical-docs, skill-authoring (model-invoked), architecture-review, retro, session-handoff (user-invoked, disable-model-invocation: true).`
- Локальное окружение: глобальные skills/MCP существуют только локально у владельца; версии локальных CLI (`agy 1.5.30`, `opencode v2.5.1`) обновлять в AGENTS попутно в PR по навыкам; Claude Code/Codex не установлены.

## Доступ

- `Доступ (политика владельца): настраивается исключительно в пользовательской области (~/.gemini/config/ и ~/.gemini/antigravity-cli/settings.json для Antigravity; ~/.config/opencode/ для OpenCode); проектных разрешений, приватных конфигов и локальных деталей окружения в репозитории нет.`

## Решения владельца

- **CI и проверки:** hosted `ubuntu-24.04` по умолчанию; self-hosted сейчас нет (при добавлении — только для подходящих заданий, fork approval `all_external_contributors`, без недоверенного кода на self-hosted); обязательные проверки `validate`, `Analyze (python)`, `Analyze (actions)`, `dependency-review`, `gitleaks`; CodeQL — обязательный code-scanning gate; бюджет `make check` ≤30 s; solo-исключения (0 approvals, `prevent_self_review: false`, CODEOWNERS advisory, Scorecard ceiling ~7.0/10, недоступные через API non-provider/validity secret checks) сохраняются до второго мейнтейнера; при втором мейнтейнере — `approvals=1`, code-owner review, `prevent_self_review=true`, signed commits/tags; owner actions — в `docs/repository-settings.md`.
- **Релизы:** только владелец; signed annotated tags (`v*`), ancestry `main`, required checks, protected `release` environment (solo-исключение `prevent_self_review: false`, owner bypass в `tag-protection`), immutable releases, draft + manual promotion, notes только из `CHANGELOG.md`.
- **Доступ:** только в пользовательской области; в проекте не настраивать.
- **Оркестрация:** встроенные подагенты и нативные механизмы без проектных плагинов и хуков; не устанавливать и не менять подагентов в проекте.
- **Планирование:** планы, аудиты, матрицы, дорожные карты, TODO, гипотезы, идеи и журналы хода — только в GitHub Issues; продуктовые изменения — отдельными задачами трекера; найденное вне объёма — в итоговом отчёте.
- **Навыки и расширение хаба:** база 16 навыков (13 model-invoked + 3 user-invoked с `disable-model-invocation: true` и 0 B постоянной нагрузки описаний); `accessibility-engineering` остаётся внутри `skills/frontend-design/references/accessibility.md` и не выделяется отдельно; отложены по YAGNI `design-spike`, `issue-triage`, `discovery-map`, `setup-wizard` (идея в трекере). Единый стандарт Agent Skills (`name == dir`, `compatibility: agentskills`, без OpenCode-специфики в `skills/`), нативная оркестрация без плагинов/хуков, 32 KiB reading budget, 16 KiB aggregate description budget, WCAG 2.2 AA (24×24 px минимум, 44×44 px таргет, контраст 4.5:1 / 3:1, 64 пары + 35 комбинаций).
- **Лицензирование и атрибуция:** строгая политика `ideas-only` (ноль копирования чужого текста/кода) для источников без проверяемой per-skill лицензии; для MIT-источников (`mattpocock/skills`, `humanlayer/skills`) — только оригинальный синтез с атрибуцией в `THIRD_PARTY_NOTICES.md`; `frontend-design` — `skills/frontend-design/references/sources.md`.

## Живые риски и ловушки

- **Release:** custody/rotation подписывающего ключа; environment approval; owner bypass при создании тегов; full history; solo-review; расхождение `RELEASE_TAG_ALLOWED_SIGNERS` и `docs/release-signing/allowed_signers` (см. `docs/release-process.md` и `docs/repository-settings.md`).
- **Installer:** `Bash 4.4+` и GNU `realpath -m`/`mv -T`/`sort -z` на не-GNU/macOS платформах; внутренние симлинки и `.gitignore`d файлы при `--verify`; бэкапы `.skills-hub-backups` и частота обновлений.
- **Validation/tests:** secret-scan false positives; `gitleaks` `v8.30.1` в `secret-scan.yml` скачивается и отслеживается вручную.
- **CI/supply chain:** churn lockfile/actions; ширина allowlist; drift runner/toolchain; Node.js 22 EOL `2027-04-30` (плановая миграция на 24 LTS в трекере); `ossf/scorecard-action` внутри использует Docker-тег `v2.6.0`, а не digest.
- **Skills/budget:** запас `new-page` `31 724 / 32 768 B` (перепроверять `scripts/validate.py`); суммарные описания 13 model-invoked `4 809 / 16 384 B`, все 16 включая 3 user-invoked — `5 423 / 16 384 B`; tokenizer vs UTF-8 bytes/4; upstream licensing (`sickn33` — ideas-only; `mattpocock/skills` и `humanlayer/skills` — MIT).
- **Ruleset & Scorecard:** потолок Scorecard `7.0/10` на 2026-12-14 при solo-maintainer ограничен структурными нулями (`Maintained` < 90 дней, `Code-Review`, `Contributors`, `Fuzzing`, `CII-Best-Practices`); для approvals/code-owner review нужен второй maintainer.
- **Открытые непроверенные ограничения:** 14 гипотез (внешний fork PR, реальные токены/поведенческий eval, getaddrinfo/proxy, Actions allowlist/approvals, альтернативный layout, provenance 64 пар, sandbox `research`, OpenCode V2, краевой YAML frontmatter, macOS/Bash, пагинация check-runs, покрытие `scripts/`) и отложенные кандидаты навыков перенесены в задачи вехи 14; текущие пробелы и зависимости проверять в трекере, а не в локальных файлах.
