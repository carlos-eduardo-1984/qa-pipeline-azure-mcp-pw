# QA pipeline: Jira -> Playwright (TypeScript) -> Allure

## Instalação no Windows (PowerShell)

Requisitos: Python 3.11+ e Node.js 22+. Se precisar instalar, use o winget e **abra um novo PowerShell** depois:

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id OpenJS.NodeJS.LTS
```

Extraia o projeto e entre na pasta (ajuste o caminho do zip):

```powershell
Expand-Archive "$HOME\Downloads\qa-pipeline-mcp-pw.zip" -DestinationPath "C:\projetos"
Set-Location "C:\projetos\qa-pipeline-mcp-pw"
```

Libere scripts somente nesta janela (necessário para o `Activate.ps1` e o `npm`):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Instale as dependências- pre config> preencha arquivo .env com as credenciais a serem utilizadas:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python.exe -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm install
npm install @azure-devops/mcp@2.11.1
npx playwright install chromium
```

* Para desativar ambiente no powershell: deactivate 

## Configuração

```powershell
Copy-Item .env.example .env
notepad .env
```

Variáveis já definidas no Windows têm prioridade sobre o `.env`. Para ver se há alguma antiga:

```powershell
Get-ChildItem Env: | Where-Object Name -match '^(JIRA_|LLM_|GITHUB_TOKEN|GOOGLE_|GEMINI_|ANTHROPIC_|OPENAI_|BASE_URL|MAX_REVIEWS|HEADLESS)' | Select-Object Name
```

Para remover, por exemplo: `Remove-Item Env:GITHUB_TOKEN`.

### Provedor de LLM, revisões e navegador

| `LLM_PROVIDER` | Chave no `.env` | Modelo padrão |
|---|---|---|
| `gemini` | `GOOGLE_API_KEY` | `gemini-helium` |
| `copilot` | `GITHUB_TOKEN` (permissão Copilot Requests) | escolhido pelo Copilot |
| `claude` | `ANTHROPIC_API_KEY` | `claude-sonnet-5-6` |
| `openai` | `OPENAI_API_KEY` | `gpt-6.2-sol` |

- `LLM_MODEL`: troca o modelo padrão. Deixe vazio ao mudar de provedor.
- `MAX_REVIEWS`: revisões após a primeira execução (`5` = até 6 execuções; `0` = não revisa).
- `HEADLESS`: `true` ou `false`; vale para o mapeamento via MCP e para os testes.

Para mudar só na janela atual, sem editar o `.env`:

```powershell
$env:LLM_PROVIDER = "claude"
$env:MAX_REVIEWS = "3"
$env:HEADLESS = "false"
```

## Execução -> LangGraph Studio -> Criar testes com LangGraph flow

Com o `.venv` ativado, na raiz do projeto:

```powershell
(Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; (& c:\work\now\qa-pipeline-mcp-pw\.venv\Scripts\Activate.ps1)
python -m langgraph_cli dev --allow-blocking --no-reload
```
Só clicar em submit.

`python -m` garante o uso do LangGraph do `.venv`, e não de uma instalação global. Com `--no-reload`, o servidor não reinicia enquanto o pipeline grava arquivos; reinicie-o após editar o código.


### Executar testes por versão No browser local (deactivate the .venv):
```powershell
powershell -ExecutionPolicy Bypass -File .\run-version.ps1 v.0001
```

Abrir os relatórios:

```powershell
Invoke-Item .\allure-report\quality\awesome\index.html
Invoke-Item .\allure-report\quality\dashboard\index.html
Invoke-Item .\allure-report\coverage.html
```

Em uma nova janela, repita o `Set-ExecutionPolicy` e o `Activate.ps1` antes de executar.

Saídas
- `allure-report/quality/`: Allure (relatório e dashboard)
- `allure-report/coverage.html`: casos do Jira, tempos, cobertura e tentativas
- `artifacts/`: casos extraídos, resultados, métricas e versões anteriores dos scripts

Teste do próprio pipeline: `python -m pytest tests_pipeline.py` (apaga e recria `tests/generated`, `artifacts` e os relatórios).

Código de saída: 0 = 100% PASS, 1 = reprovado, 2 = nenhum caso.

## Revisão dos scripts (nó review_scripts)
1. Relê a issue pelo Atlassian MCP.
2. Reproduz a falha com o Playwright MCP (até `REVIEW_MCP_STEPS` ações, só na origem de `BASE_URL`). Use um ambiente de teste, pois a revisão clica e envia formulários.
3. Aceita a correção somente se passar por: política sem skip (`tools/check_spec.mjs`), `tsc` e `playwright test --list`. Caso contrário, mantém o arquivo anterior.

As evidências e rejeições ficam em `artifacts/revisions/`.

## Limites conhecidos
- "Cobertura" é cobertura dos casos descritos no Jira, não cobertura de código.
- O mapeamento visita BASE_URL e URLs da mesma origem citadas nas issues; telas atrás de login ou de vários cliques precisam de um passo adicional.
- A política bloqueia skip e a troca do resultado esperado, mas não garante que um seletor novo aponte para o elemento certo: revise `artifacts/revisions`.
- O loop para em MAX_REVIEWS; um defeito real da aplicação deve continuar como FAIL.

# Modelos

# modelo de US Jira for UI test:

# Large Form page: reliable field input, reset and submit

## User story

**As a** user filling in information on the Large Form page,
**I want** the form fields — including inputs with inconsistent identifiers, selections, and actions — to keep what I enter, reset cleanly, and submit reliably,
**so that** I can trust that my information is captured correctly and automated checks catch regressions early.

## Business value

Misread locators, lost or cut-off values, and broken reset/submit actions lead to rework, flaky automation, and loss of trust. Automated checks quickly verify whether form capture and controls still work after a change.

## Scope

**In:** The form sections, fields, and actions on <https://the-internet.herokuapp.com/large_form> (Account, Details, About you, Preferences, Submit, and Reset), including fields with varying locators (IDs/labels, only `name`, or minimal/ambiguous attributes).

**Out:** Other pages, authentication/login flows, backend API contract internals, performance/load testing, and full accessibility audits.

## Acceptance criteria

Each criterion starts on a freshly loaded page.

| # | Rule | Example | Priority | Test |
|---|------|---------|----------|------|
| AC1 | Text inputs keep what is typed | Typing "Ana" into First name and "Silva" into Last name keeps both values | High | TC-1 |
| AC2 | Sensitive/email fields accept expected input | Entering "ana@example.com" and a password keeps the expected values without leaking in plain-text assertions | High | TC-2 |
| AC3 | Existing values can be updated or appended | Updating "Years of experience" (e.g., from "5" to "8") retains "8" | High | TC-3 |
| AC4 | Keyboard navigation moves across fields | Pressing Tab moves focus sequentially through controls without getting trapped | Medium | TC-4 |
| AC6 | Ambiguous/weakly-identified fields remain targetable | Locating fields that only have `name` or weak attributes works reliably in automation | High | TC-6 |
| AC7 | Reset restores initial state | Clicking Reset clears or reverts user edits back to defaults | Medium | TC-7 |
| AC8 | Reloading starts over | Refreshing the page discards unsaved edits and restores initial values | Low | TC-8 |

## Example scenario

```gherkin
Scenario: Resetting modified form fields
  Given the user is on the Large Form page with edited text and selection values
  When the user clicks Reset
  Then the form fields revert to their initial state
```

## Definition of Done

- All 8 criteria have an automated test that has been run.
- Results are shared in plain language: **passed**, **failed**, or **not run**.
- Any difference between this story and the real page (for example, exact Reset vs. Submit behavior or locator availability on <https://the-internet.herokuapp.com/large_form>) is discussed, not silently adjusted.


# Modelo de US Jira for API test:

# Comments service: complete and trustworthy comment list

## User story

**As a** consumer of the comments service,
**I want** to receive the complete list of comments with their authors' e-mails,
**so that** I can trust the data and find a specific person.

## Business value

If the service is down, returns incomplete records or matches the wrong e-mail, whatever depends on it shows wrong information. Automated checks detect this early.

Use the base documentation to guide your tests: <https://jsonplaceholder.typicode.com/>

## Scope

**In:** reading the list of comments (`GET /comments`).

**Out:** creating, changing or deleting comments, login, performance and security.

## Acceptance criteria

| # | Rule | Example | Priority | Test |
|---|------|---------|----------|------|
| AC1 | The service answers correctly | A request succeeds (`200`) and returns JSON | Smoke | TC-01-API Answers check |
| AC2 | Every comment is complete | Each has `postId`, `id`, `name`, `email` and `body` | Smoke | TC-02-API Comment check |
| AC3 | A known person can be found | `Nikita@garfield.biz` is in the list | Smoke | TC-03-API Found person |
| AC4 | The list is complete | Exactly 500 comments | Regression | TC-04-API List creation |
| AC5 | Unknown people are not listed | `naoexiste@teste.com` is absent | Negative | TC-05-API Unknow not listed |
| AC6 | E-mail matching respects capitals | `nikita@garfield.biz` is absent | Negative | TC-06-API Search emails |

## Example scenario

```gherkin
Scenario: Finding a known person
  Given the list of comments is available
  When I look for "Nikita@garfield.biz"
  Then at least one comment has exactly that e-mail
```

## Definition of Done

- All 6 criteria have an automated test that has been run.
- Results are shared as **passed**, **failed** or **not run**.
- Differences between this story and the real service are discussed, not silently adjusted.

## To confirm together

- **AC4:** is "exactly 500" a business rule, or only true of today's test data?
- **AC6:** e-mail addresses are often treated as case-insensitive. Should capitals really matter?

## Technical notes (for test generation)

- Base URL `${API_URL}`, assumed to be `https://jsonplaceholder.typicode.com`. Header `Accept: application/json`.
- Robot Framework with `RequestsLibrary` and `Collections`, in one `comments_api.robot` file.
- One test per criterion, tagged with its ID, `api`, and `smoke`, `regression` or `negative`.
- `Content-Type` must contain `application/json`.
- TC-03, TC-05 and TC-06 compare e-mails exactly. TC-05 and TC-06 must first confirm the list is not empty, otherwise they pass with no data.
- Playwright MCP may be used to look at the response, but the tests call the API directly. Expected values are never changed to make a test pass.